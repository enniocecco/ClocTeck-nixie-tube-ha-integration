"""Shared fixtures."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.clocteck.const import DOMAIN

from .fake_clock import FakeClock


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load custom_components/."""


@pytest.fixture
async def clock(socket_enabled: None) -> AsyncGenerator[FakeClock]:
    """Run a fake clock for the duration of a test."""
    fake_clock = FakeClock()
    await fake_clock.start()
    yield fake_clock
    await fake_clock.stop()


@pytest.fixture
async def entry(hass: HomeAssistant, clock: FakeClock) -> MockConfigEntry:
    """Set up the integration against the fake clock."""
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"ClocTeck ({clock.host})",
        unique_id=clock.host,
        data={CONF_HOST: clock.host},
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry
