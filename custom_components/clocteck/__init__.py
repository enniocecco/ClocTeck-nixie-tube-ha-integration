"""The ClocTeck Nixie Tube Clock integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ClocTeckAPI, ClocTeckConnectionError
from .const import CONF_HOST, DOMAIN
from .coordinator import ClocTeckCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.LIGHT, Platform.SELECT]

type ClocTeckConfigEntry = ConfigEntry[ClocTeckCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: ClocTeckConfigEntry) -> bool:
    """Set up ClocTeck from a config entry."""
    host = entry.data[CONF_HOST]
    session = async_get_clientsession(hass)
    api = ClocTeckAPI(host, session)

    coordinator = ClocTeckCoordinator(hass, api, entry)

    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        raise
    except ClocTeckConnectionError as err:
        raise ConfigEntryNotReady(f"Cannot connect to {host}") from err

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ClocTeckConfigEntry) -> bool:
    """Unload a ClocTeck config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
