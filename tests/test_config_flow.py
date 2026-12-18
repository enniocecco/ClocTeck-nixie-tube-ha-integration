"""Adding the clock from the UI, and changing its address."""

from homeassistant.config_entries import (
    SOURCE_USER,
    ConfigEntryState,
    ConfigFlowResult,
)
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.clocteck.const import DOMAIN

from . import entity_id
from .fake_clock import FakeClock


async def _add(hass: HomeAssistant, host: str) -> ConfigFlowResult:
    """Open the "add integration" form and submit it."""
    form = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert form["type"] is FlowResultType.FORM
    return await hass.config_entries.flow.async_configure(
        form["flow_id"], {CONF_HOST: host}
    )


async def test_add_clock(hass: HomeAssistant, clock: FakeClock) -> None:
    """A reachable clock is added; spaces around the address are ignored."""
    result = await _add(hass, f" {clock.host} ")

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"ClocTeck ({clock.host})"
    assert result["data"] == {CONF_HOST: clock.host}


async def test_unreachable_clock_can_be_retried(
    hass: HomeAssistant, clock: FakeClock
) -> None:
    """A wrong address shows an error and the form stays usable."""
    result = await _add(hass, "127.0.0.1:1")
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: clock.host}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize("reply", ["<html>Router login</html>", "[]", "{}"])
async def test_address_of_something_else(
    hass: HomeAssistant, clock: FakeClock, reply: str
) -> None:
    """Another device answering on /config is not accepted as a clock."""
    clock.raw_config = reply
    result = await _add(hass, clock.host)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "not_a_clock"}


async def test_same_clock_twice(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """The same address cannot be added twice."""
    result = await _add(hass, clock.host)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_clock_with_a_new_address(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """Changing the address keeps the entities, unlike removing and re-adding."""
    before = entity_id(hass, entry, "tube_1")
    moved = FakeClock()
    await moved.start()

    form = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"], {CONF_HOST: "127.0.0.1:1"}
    )
    assert result["errors"] == {"base": "cannot_connect"}

    result = await hass.config_entries.flow.async_configure(
        form["flow_id"], {CONF_HOST: moved.host}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data == {CONF_HOST: moved.host}
    assert entry.title == f"ClocTeck ({moved.host})"
    assert entry.state is ConfigEntryState.LOADED
    assert entity_id(hass, entry, "tube_1") == before

    await moved.stop()


async def test_new_address_belongs_to_another_clock(
    hass: HomeAssistant, clock: FakeClock, entry: MockConfigEntry
) -> None:
    """Two entries cannot end up on the same clock."""
    other = MockConfigEntry(
        domain=DOMAIN, unique_id="127.0.0.1:1", data={CONF_HOST: "127.0.0.1:1"}
    )
    other.add_to_hass(hass)

    form = await other.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"], {CONF_HOST: clock.host}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
