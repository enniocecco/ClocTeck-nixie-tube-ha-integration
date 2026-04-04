"""Light platform for ClocTeck Nixie Tube Clock."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_HS_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ClocTeckConfigEntry
from .const import (
    DEVICE_BRIGHTNESS_MAX,
    DEVICE_COLOR_VALUE_MAX,
    DEVICE_SATURATION_MAX,
    DOMAIN,
    NUM_TUBES,
    TUBE_ALL,
    TUBE_OFFSET,
)
from .coordinator import ClocTeckCoordinator

_LOGGER = logging.getLogger(__name__)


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

    entities: list[LightEntity] = [ClocTeckAllTubesLight(coordinator, entry)]
    for tube_num in range(1, NUM_TUBES + 1):
        entities.append(ClocTeckTubeLight(coordinator, entry, tube_num))

    async_add_entities(entities)


class ClocTeckAllTubesLight(CoordinatorEntity[ClocTeckCoordinator], LightEntity):
    """Light entity controlling all tubes simultaneously (t=1)."""

    _attr_has_entity_name = True
    _attr_name = "All Tubes"
    _attr_supported_color_modes = {ColorMode.HS}
    _attr_color_mode = ColorMode.HS

    def __init__(
        self, coordinator: ClocTeckCoordinator, entry: ClocTeckConfigEntry
    ) -> None:
        """Initialize the all-tubes light."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_all_tubes"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"ClocTeck ({entry.data['host']})",
            manufacturer="ClocTeck",
            model="CT-001",
        )

    @property
    def brightness(self) -> int | None:
        """Return HA brightness (0-255) from device brightness (0-254)."""
        if self.coordinator.data is None:
            return None
        device_brightness = self.coordinator.data.get("light", 0)
        return _scale(device_brightness, DEVICE_BRIGHTNESS_MAX, 255)

    @property
    def hs_color(self) -> tuple[float, float] | None:
        """Return HS color from h1/s1 in config."""
        if self.coordinator.data is None:
            return None
        hue = self.coordinator.data.get("h1", 0)
        sat = self.coordinator.data.get("s1", 0)
        # Device sat is 0-255, HA expects 0-100
        return (float(hue), sat * 100.0 / DEVICE_SATURATION_MAX)

    @property
    def is_on(self) -> bool:
        """Return True if brightness > 0."""
        if self.coordinator.data is None:
            return False
        return self.coordinator.data.get("light", 0) > 0

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on all tubes with optional brightness/color."""
        data = self.coordinator.data or {}

        # Resolve HS color
        if ATTR_HS_COLOR in kwargs:
            hue, sat = kwargs[ATTR_HS_COLOR]
        else:
            hue = float(data.get("h1", 0))
            sat = data.get("s1", 0) * 100.0 / DEVICE_SATURATION_MAX

        # Resolve brightness → device value (0-100)
        if ATTR_BRIGHTNESS in kwargs:
            ha_brightness = kwargs[ATTR_BRIGHTNESS]
        elif self.brightness and self.brightness > 0:
            ha_brightness = self.brightness
        else:
            ha_brightness = 255

        device_value = _scale(ha_brightness, 255, DEVICE_COLOR_VALUE_MAX)
        device_sat = _scale(sat, 100, DEVICE_SATURATION_MAX)

        await self.coordinator.api.async_set_tube_color(
            tube=TUBE_ALL,
            hue=round(hue),
            saturation=device_sat,
            value=device_value,
        )
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off all tubes (brightness to 0)."""
        data = self.coordinator.data or {}
        hue = data.get("h1", 0)
        sat = data.get("s1", 0)

        await self.coordinator.api.async_set_tube_color(
            tube=TUBE_ALL, hue=hue, saturation=sat, value=0
        )
        await self.coordinator.async_request_refresh()


class ClocTeckTubeLight(CoordinatorEntity[ClocTeckCoordinator], LightEntity):
    """Light entity for an individual tube (t=2..6)."""

    _attr_has_entity_name = True
    _attr_supported_color_modes = {ColorMode.HS}
    _attr_color_mode = ColorMode.HS

    def __init__(
        self,
        coordinator: ClocTeckCoordinator,
        entry: ClocTeckConfigEntry,
        tube_num: int,
    ) -> None:
        """Initialize an individual tube light.

        Args:
            tube_num: Logical tube number (1-5).
        """
        super().__init__(coordinator)
        self._tube_num = tube_num
        # API tube index: tube 1 → t=2, tube 2 → t=3, etc.
        self._api_tube = tube_num + TUBE_OFFSET - 1
        self._attr_name = f"Tube {tube_num}"
        self._attr_unique_id = f"{entry.entry_id}_tube_{tube_num}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
        )

    def _config_key(self, prefix: str) -> str:
        """Return the config key for this tube (e.g. 'h2' for tube 1)."""
        return f"{prefix}{self._api_tube}"

    @property
    def hs_color(self) -> tuple[float, float] | None:
        """Return HS color for this tube."""
        if self.coordinator.data is None:
            return None
        hue = self.coordinator.data.get(self._config_key("h"), 0)
        sat = self.coordinator.data.get(self._config_key("s"), 0)
        return (float(hue), sat * 100.0 / DEVICE_SATURATION_MAX)

    @property
    def brightness(self) -> int | None:
        """Return HA brightness (0-255) from global device brightness."""
        if self.coordinator.data is None:
            return None
        device_brightness = self.coordinator.data.get("light", 0)
        return _scale(device_brightness, DEVICE_BRIGHTNESS_MAX, 255)

    @property
    def is_on(self) -> bool:
        """Return True if the global brightness > 0."""
        if self.coordinator.data is None:
            return False
        return self.coordinator.data.get("light", 0) > 0

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on this tube with optional color."""
        data = self.coordinator.data or {}

        if ATTR_HS_COLOR in kwargs:
            hue, sat = kwargs[ATTR_HS_COLOR]
        else:
            hue = float(data.get(self._config_key("h"), 0))
            sat = data.get(self._config_key("s"), 0) * 100.0 / DEVICE_SATURATION_MAX

        if ATTR_BRIGHTNESS in kwargs:
            ha_brightness = kwargs[ATTR_BRIGHTNESS]
        elif self.brightness and self.brightness > 0:
            ha_brightness = self.brightness
        else:
            ha_brightness = 255

        device_value = _scale(ha_brightness, 255, DEVICE_COLOR_VALUE_MAX)
        device_sat = _scale(sat, 100, DEVICE_SATURATION_MAX)

        await self.coordinator.api.async_set_tube_color(
            tube=self._api_tube,
            hue=round(hue),
            saturation=device_sat,
            value=device_value,
        )
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off this tube (value to 0)."""
        data = self.coordinator.data or {}
        hue = data.get(self._config_key("h"), 0)
        sat = data.get(self._config_key("s"), 0)

        await self.coordinator.api.async_set_tube_color(
            tube=self._api_tube, hue=hue, saturation=sat, value=0
        )
        await self.coordinator.async_request_refresh()
