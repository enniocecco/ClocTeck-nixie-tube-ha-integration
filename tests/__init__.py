"""Tests for the ClocTeck integration."""

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)


def entity_id(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str:
    """Find an entity from the last part of its unique ID, e.g. "tube_1"."""
    for entity in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id):
        if entity.unique_id == f"{entry.entry_id}_{key}":
            return entity.entity_id
    raise AssertionError(f"No entity with key {key}")


async def advance(hass: HomeAssistant, seconds: float) -> None:
    """Fire the timers due in the next seconds and wait for what they start."""
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done(wait_background_tasks=True)
