"""Adding the clock from the UI."""

from homeassistant.config_entries import SOURCE_USER, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.clocteck.const import DOMAIN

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
