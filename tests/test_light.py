"""Light state, and the commands the clock receives."""

from typing import Any

from homeassistant.components.light import (
    DOMAIN as LIGHT_DOMAIN,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.clocteck.const import DEFAULT_SCAN_INTERVAL

from . import advance, entity_id
from .fake_clock import FakeClock


async def _light(
    hass: HomeAssistant, entry: MockConfigEntry, key: str, service: str, **data: Any
) -> None:
    """Call a light service on one of the clock's lights."""
    await hass.services.async_call(
        LIGHT_DOMAIN,
        service,
        {ATTR_ENTITY_ID: entity_id(hass, entry, key), **data},
        blocking=True,
    )


async def test_state_is_converted_to_home_assistant_scales(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """The clock uses 0-254 for brightness and 0-255 for saturation."""
    state = hass.states.get(entity_id(hass, entry, "all_tubes"))
    assert state.state == "on"
    assert state.attributes["brightness"] == 255
    assert state.attributes["hs_color"] == (360.0, 100.0)


@pytest.mark.parametrize(("key", "api_tube"), [("all_tubes", 1), ("tube_1", 2)])
async def test_turn_on_with_color_and_brightness(
    hass: HomeAssistant,
    clock: FakeClock,
    entry: MockConfigEntry,
    key: str,
    api_tube: int,
) -> None:
    """Commands take brightness on a 0-100 scale, unlike /config."""
    await _light(hass, entry, key, SERVICE_TURN_ON, hs_color=[120, 50], brightness=128)
    assert clock.commands == [
        ("tubecolor", {"t": api_tube, "h": 120, "s": 128, "v": 50})
    ]


async def test_color_of_one_tube_leaves_the_others_alone(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """Tube 5 is t=6, and its color is read back from h6/s6."""
    await _light(hass, entry, "tube_5", SERVICE_TURN_ON, hs_color=[200, 100])

    assert clock.commands == [("tubecolor", {"t": 6, "h": 200, "s": 255, "v": 100})]
    tube_5 = hass.states.get(entity_id(hass, entry, "tube_5"))
    tube_4 = hass.states.get(entity_id(hass, entry, "tube_4"))
    assert tube_5.attributes["hs_color"] == (200.0, 100.0)
    assert tube_4.attributes["hs_color"] == (360.0, 100.0)


async def test_turn_all_tubes_off_and_on(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """Off is brightness zero, keeping the color."""
    await _light(hass, entry, "all_tubes", SERVICE_TURN_OFF)
    assert clock.commands == [("tubecolor", {"t": 1, "h": 360, "s": 255, "v": 0})]
    assert hass.states.get(entity_id(hass, entry, "all_tubes")).state == "off"

    await _light(hass, entry, "all_tubes", SERVICE_TURN_ON)
    assert clock.commands[-1] == ("tubecolor", {"t": 1, "h": 360, "s": 255, "v": 100})


async def test_one_tube_off_is_shown_as_off(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """/config has no brightness per tube, so the one we sent has to be kept."""
    tube_1 = entity_id(hass, entry, "tube_1")

    await _light(hass, entry, "tube_1", SERVICE_TURN_OFF)
    assert clock.commands == [("tubecolor", {"t": 2, "h": 360, "s": 255, "v": 0})]
    assert hass.states.get(tube_1).state == "off"
    assert hass.states.get(entity_id(hass, entry, "tube_2")).state == "on"
    assert hass.states.get(entity_id(hass, entry, "all_tubes")).state == "on"

    await advance(hass, DEFAULT_SCAN_INTERVAL + 1)
    assert hass.states.get(tube_1).state == "off"


async def test_one_tube_off_at_the_end_of_a_quick_script(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Our own change of the overall brightness does not make the tube stale."""
    await _light(hass, entry, "all_tubes", SERVICE_TURN_ON, hs_color=[10, 100])
    await _light(hass, entry, "all_tubes", SERVICE_TURN_ON, brightness=128)
    await _light(hass, entry, "tube_1", SERVICE_TURN_OFF)
    await advance(hass, 1.5)
    assert hass.states.get(entity_id(hass, entry, "tube_1")).state == "off"


async def test_one_tube_comes_back_at_the_brightness_of_the_clock(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """A tube turned on again matches the others instead of going to 100%."""
    clock.config["light"] = 127
    await advance(hass, DEFAULT_SCAN_INTERVAL + 1)

    await _light(hass, entry, "tube_1", SERVICE_TURN_OFF)
    await _light(hass, entry, "tube_1", SERVICE_TURN_ON)
    assert clock.commands[-1] == ("tubecolor", {"t": 2, "h": 360, "s": 255, "v": 50})


async def test_all_tubes_command_resets_single_tubes(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """A command for all tubes lights the one that was off too."""
    await _light(hass, entry, "tube_1", SERVICE_TURN_OFF)
    await _light(hass, entry, "all_tubes", SERVICE_TURN_ON)
    await advance(hass, 1.5)
    assert hass.states.get(entity_id(hass, entry, "tube_1")).state == "on"


async def test_brightness_changed_on_the_clock_resets_single_tubes(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """What the clock reports wins over what we remember having sent."""
    await _light(hass, entry, "tube_1", SERVICE_TURN_ON, brightness=51)
    tube_1 = entity_id(hass, entry, "tube_1")
    assert hass.states.get(tube_1).attributes["brightness"] == 51

    clock.config["light"] = 127
    await advance(hass, DEFAULT_SCAN_INTERVAL + 1)
    assert hass.states.get(tube_1).attributes["brightness"] == 128


async def test_lowest_brightness_does_not_turn_the_clock_off(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """1 out of 255 rounds to 0 out of 100, and 0 means off."""
    await _light(hass, entry, "all_tubes", SERVICE_TURN_ON, brightness=1)
    assert clock.commands[-1][1]["v"] == 1


async def test_command_to_an_unplugged_clock(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """The user gets a readable error, not "unknown error"."""
    await clock.stop()
    with pytest.raises(HomeAssistantError, match="Error connecting to"):
        await _light(hass, entry, "all_tubes", SERVICE_TURN_ON)
