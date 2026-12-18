"""Light platform for ClocTeck Nixie Tube Clock."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_HS_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ClocTeckConfigEntry
from .const import (
    DEVICE_BRIGHTNESS_MAX,
    DEVICE_COLOR_VALUE_MAX,
    DEVICE_SATURATION_MAX,
    NUM_TUBES,
    TUBE_ALL,
    TUBE_OFFSET,
)
from .coordinator import ClocTeckCoordinator


def _scale(value: float, from_max: float, to_max: float) -> int:
    """Scale a value from one range to another."""
    return round(value * to_max / from_max)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ClocTeckConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ClocTeck light entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ClocTeckLight(coordinator, TUBE_ALL, "All Tubes", "all_tubes"),
            *(
                ClocTeckLight(
                    coordinator, num + TUBE_OFFSET - 1, f"Tube {num}", f"tube_{num}"
                )
                for num in range(1, NUM_TUBES + 1)
            ),
        ]
    )


class ClocTeckLight(CoordinatorEntity[ClocTeckCoordinator], LightEntity):
    """One tube, or all of them: the clock uses the same command for both."""

    _attr_has_entity_name = True
    _attr_supported_color_modes = {ColorMode.HS}
    _attr_color_mode = ColorMode.HS

    def __init__(
        self, coordinator: ClocTeckCoordinator, api_tube: int, name: str, key: str
    ) -> None:
        """Initialize the light.

        Args:
            api_tube: 1 = all tubes, 2-6 = tubes 1-5. It is both the "t" of
                /tubecolor and the number after "h" and "s" in /config.
            key: Last part of the unique ID.
        """
        super().__init__(coordinator)
        self._api_tube = api_tube
        self._attr_name = name
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_device_info = coordinator.device_info

    @property
    def _clock_brightness(self) -> int:
        """Return the brightness of the whole clock (0-255)."""
        return _scale(self.coordinator.data["light"], DEVICE_BRIGHTNESS_MAX, 255)

    @property
    def brightness(self) -> int:
        """Return the brightness sent to this tube, or that of the clock (0-255)."""
        return self.coordinator.tube_brightness.get(
            self._api_tube, self._clock_brightness
        )

    @property
    def is_on(self) -> bool:
        """Return True if brightness > 0."""
        return self.brightness > 0

    @property
    def hs_color(self) -> tuple[float, float]:
        """Return hue (0-360) and saturation (0-100)."""
        hue = self.coordinator.data.get(f"h{self._api_tube}", 0)
        saturation = self.coordinator.data.get(f"s{self._api_tube}", 0)
        return (float(hue), saturation * 100.0 / DEVICE_SATURATION_MAX)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on, keeping the current color and brightness unless given."""
        hue, saturation = kwargs.get(ATTR_HS_COLOR, self.hs_color)
        brightness = (
            kwargs.get(ATTR_BRIGHTNESS)
            or self.brightness
            or self._clock_brightness
            or 255
        )
        await self._async_send(hue, saturation, brightness)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off: the clock has no off command, only brightness zero."""
        hue, saturation = self.hs_color
        await self._async_send(hue, saturation, 0)

    async def _async_send(self, hue: float, saturation: float, brightness: int) -> None:
        """Convert Home Assistant values to the clock's and send them."""
        value = _scale(brightness, 255, DEVICE_COLOR_VALUE_MAX)
        if brightness and not value:
            value = 1  # Rounding down to 0 would turn the light off.
        await self.coordinator.api.async_set_tube_color(
            tube=self._api_tube,
            hue=round(hue),
            saturation=_scale(saturation, 100, DEVICE_SATURATION_MAX),
            value=value,
        )
        if self._api_tube == TUBE_ALL:
            self.coordinator.tube_brightness.clear()
        else:
            self.coordinator.tube_brightness[self._api_tube] = brightness
        self.coordinator.light_after_command = None
        await self.coordinator.async_request_refresh()
