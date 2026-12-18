"""The ClocTeck Nixie Tube Clock integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ClocTeckAPI
from .const import CONF_HOST
from .coordinator import ClocTeckCoordinator

PLATFORMS: list[Platform] = [Platform.LIGHT, Platform.SELECT]

type ClocTeckConfigEntry = ConfigEntry[ClocTeckCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: ClocTeckConfigEntry) -> bool:
    """Set up ClocTeck from a config entry."""
    api = ClocTeckAPI(entry.data[CONF_HOST], async_get_clientsession(hass))
    coordinator = ClocTeckCoordinator(hass, api, entry)

    # Raises ConfigEntryNotReady if the clock does not answer: HA retries later.
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ClocTeckConfigEntry) -> bool:
    """Unload a ClocTeck config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
