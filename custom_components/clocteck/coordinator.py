"""DataUpdateCoordinator for ClocTeck Nixie Tube Clock."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ClocTeckAPI, ClocTeckApiError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class ClocTeckCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to poll the ClocTeck device."""

    config_entry: ConfigEntry

    def __init__(
        self, hass: HomeAssistant, api: ClocTeckAPI, config_entry: ConfigEntry
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
            config_entry=config_entry,
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from the device."""
        try:
            return await self.api.async_get_config()
        except ClocTeckApiError as err:
            raise UpdateFailed(f"Error communicating with device: {err}") from err
