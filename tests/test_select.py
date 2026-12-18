"""The effect selector."""

from homeassistant.components.select import (
    ATTR_OPTION,
    DOMAIN as SELECT_DOMAIN,
    SERVICE_SELECT_OPTION,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.clocteck.const import DEFAULT_SCAN_INTERVAL

from . import advance, entity_id
from .fake_clock import FakeClock


async def _select(hass: HomeAssistant, entry: MockConfigEntry, option: str) -> None:
    """Pick an effect."""
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: entity_id(hass, entry, "mode"), ATTR_OPTION: option},
        blocking=True,
    )


async def test_select_effect(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """Picking an effect sends its number, and the new state is read back."""
    effect = entity_id(hass, entry, "mode")
    assert hass.states.get(effect).state == "Rainbow Gradient"

    await _select(hass, entry, "Breathing Gradient")

    assert clock.commands == [("mode", {"m": 3, "s": 1})]
    assert hass.states.get(effect).state == "Breathing Gradient"


async def test_unknown_effects(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """An option outside the list is refused; an unlisted mode is "unknown"."""
    with pytest.raises(ServiceValidationError):
        await _select(hass, entry, "Disco")
    assert clock.commands == []

    clock.config["mode"] = 9
    await advance(hass, DEFAULT_SCAN_INTERVAL + 1)
    assert hass.states.get(entity_id(hass, entry, "mode")).state == STATE_UNKNOWN


async def test_two_changes_in_a_row(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """The second of two quick changes shows up within a second or so."""
    await _select(hass, entry, "Breathing Gradient")
    await _select(hass, entry, "Custom")
    await advance(hass, 1.5)
    assert hass.states.get(entity_id(hass, entry, "mode")).state == "Custom"
