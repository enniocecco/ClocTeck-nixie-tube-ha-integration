"""Select platform for ClocTeck Nixie Tube Clock."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ClocTeckConfigEntry
from .const import MODE_MAP, MODE_REVERSE_MAP
from .coordinator import ClocTeckCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ClocTeckConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ClocTeck select entities."""
    async_add_entities([ClocTeckModeSelect(entry.runtime_data)])


class ClocTeckModeSelect(CoordinatorEntity[ClocTeckCoordinator], SelectEntity):
    """Select entity for the LED effect mode."""

    _attr_has_entity_name = True
    _attr_name = "Effect Mode"
    _attr_options = list(MODE_MAP.values())

    def __init__(self, coordinator: ClocTeckCoordinator) -> None:
        """Initialize the mode select."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_mode"
        self._attr_device_info = coordinator.device_info

    @property
    def current_option(self) -> str | None:
        """Return the current mode name."""
        return MODE_MAP.get(self.coordinator.data.get("mode"))

    async def async_select_option(self, option: str) -> None:
        """Set the mode. Home Assistant has already checked the option."""
        await self.coordinator.api.async_set_mode(MODE_REVERSE_MAP[option])
        await self.coordinator.async_request_refresh()
