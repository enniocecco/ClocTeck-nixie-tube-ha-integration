"""Light state, and the commands the clock receives."""

from typing import Any

from homeassistant.components.light import (
    DOMAIN as LIGHT_DOMAIN,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from . import entity_id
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
