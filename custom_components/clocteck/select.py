"""Select platform for ClocTeck Nixie Tube Clock."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ClocTeckConfigEntry
from .const import DOMAIN, MODE_MAP, MODE_REVERSE_MAP
from .coordinator import ClocTeckCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ClocTeckConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ClocTeck select entities."""
    coordinator = entry.runtime_data
    async_add_entities([ClocTeckModeSelect(coordinator, entry)])


class ClocTeckModeSelect(CoordinatorEntity[ClocTeckCoordinator], SelectEntity):
    """Select entity for the LED effect mode."""

    _attr_has_entity_name = True
    _attr_name = "Effect Mode"
    _attr_options = list(MODE_MAP.values())

    def __init__(
        self, coordinator: ClocTeckCoordinator, entry: ClocTeckConfigEntry
    ) -> None:
        """Initialize the mode select."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_mode"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
        )

    @property
    def current_option(self) -> str | None:
        """Return the current mode name."""
        if self.coordinator.data is None:
            return None
        mode_id = self.coordinator.data.get("mode")
        return MODE_MAP.get(mode_id)

    async def async_select_option(self, option: str) -> None:
        """Set the mode."""
        mode_id = MODE_REVERSE_MAP.get(option)
        if mode_id is None:
            _LOGGER.error("Unknown mode option: %s", option)
            return
        await self.coordinator.api.async_set_mode(mode_id)
        await self.coordinator.async_request_refresh()
