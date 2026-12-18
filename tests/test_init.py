"""Setup, polling and an unreachable clock."""

import json

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.clocteck.const import DEFAULT_SCAN_INTERVAL

from . import advance, entity_id
from .fake_clock import PASSWORD, FakeClock


async def test_setup_creates_one_device_with_stable_ids(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Unique IDs are what keeps names and history: they must not change."""
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert {entity.unique_id for entity in entities} == {
        f"{entry.entry_id}_{key}"
        for key in (
            "all_tubes",
            "tube_1",
            "tube_2",
            "tube_3",
            "tube_4",
            "tube_5",
            "mode",
        )
    }

    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1
    assert devices[0].manufacturer == "ClocTeck"
    assert {entity.device_id for entity in entities} == {devices[0].id}


async def test_unload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The entry unloads cleanly."""
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_polling_picks_up_changes_made_on_the_clock(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """A change made elsewhere shows up at the next poll."""
    clock.config.update(light=127, mode=4)
    await advance(hass, DEFAULT_SCAN_INTERVAL + 1)

    light = hass.states.get(entity_id(hass, entry, "all_tubes"))
    assert light.attributes["brightness"] == 128
    assert hass.states.get(entity_id(hass, entry, "mode")).state == "Flowing Gradient"


async def test_setup_is_retried_when_the_clock_is_off(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """A clock that is off at startup is tried again later."""
    await clock.stop()
    await hass.config_entries.async_reload(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_entities_become_unavailable_when_the_clock_goes_away(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """An unplugged clock must not keep showing its last state."""
    await clock.stop()
    await advance(hass, DEFAULT_SCAN_INTERVAL + 1)

    for key in ("all_tubes", "tube_3", "mode"):
        assert hass.states.get(entity_id(hass, entry, key)).state == STATE_UNAVAILABLE


async def test_clock_password_stays_out_of_home_assistant(
    hass: HomeAssistant,
    clock: FakeClock,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """/config includes the clock's password: neither state nor logs may have it."""
    assert "mypassword" not in entry.runtime_data.data

    # A reply cut short is not valid JSON; its text must not end up in the error.
    clock.raw_config = json.dumps(clock.config)[:-1]
    await advance(hass, DEFAULT_SCAN_INTERVAL + 1)

    assert "did not return valid JSON" in caplog.text
    assert PASSWORD not in caplog.text
