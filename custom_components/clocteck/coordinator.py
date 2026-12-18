"""DataUpdateCoordinator for ClocTeck Nixie Tube Clock."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ClocTeckAPI, ClocTeckApiError
from .const import CONF_HOST, DEFAULT_SCAN_INTERVAL, DOMAIN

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
            # Read the clock back soon after a command. With the default cooldown
            # of 10 seconds, the second of two quick commands would leave the old
            # state on screen until it expires.
            request_refresh_debouncer=Debouncer(
                hass, _LOGGER, cooldown=1.0, immediate=True
            ),
        )
        self.api = api
        self.device_info = DeviceInfo(
            identifiers={(DOMAIN, config_entry.entry_id)},
            name=f"ClocTeck ({config_entry.data[CONF_HOST]})",
            manufacturer="ClocTeck",
            model="CT-001",
        )
        # Brightness (0-255) last sent to single tubes, by API tube number.
        # /config only has one brightness for the whole clock.
        self.tube_brightness: dict[int, int] = {}
        # "light" in the first reply after our last command, None until it comes.
        self.light_after_command: int | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from the device."""
        try:
            config = await self.api.async_get_config()
        except ClocTeckApiError as err:
            raise UpdateFailed(f"Error communicating with device: {err}") from err

        if self.light_after_command is None:
            self.light_after_command = config["light"]
        elif self.light_after_command != config["light"]:
            # Not our doing: what we sent to single tubes is no longer true.
            self.light_after_command = config["light"]
            self.tube_brightness.clear()
        return config
