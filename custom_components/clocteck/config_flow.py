"""Config flow for ClocTeck Nixie Tube Clock."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import voluptuous as vol

from .api import ClocTeckAPI, ClocTeckApiError, ClocTeckConnectionError
from .const import CONF_HOST, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
    }
)


def _title(host: str) -> str:
    """Return the default name of an entry."""
    return f"ClocTeck ({host})"


class ClocTeckConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for ClocTeck."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a clock by typing its address."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()

            # Nothing in /config identifies the clock (no serial, no MAC), so the
            # address is all there is to recognise one already added.
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            errors = await self._async_check(host)
            if not errors:
                return self.async_create_entry(
                    title=_title(host), data={CONF_HOST: host}
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address of a clock already added.

        Entity IDs depend on the entry, so removing the clock and adding it again
        would lose names, areas and history.
        """
        entry = self._get_reconfigure_entry()
        old_host = entry.data[CONF_HOST]
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            self._async_abort_entries_match({CONF_HOST: host})

            errors = await self._async_check(host)
            if not errors:
                renamed = entry.title != _title(old_host)
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=host,
                    title=entry.title if renamed else _title(host),
                    data={CONF_HOST: host},
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_DATA_SCHEMA, {CONF_HOST: old_host}
            ),
            errors=errors,
        )

    async def _async_check(self, host: str) -> dict[str, str]:
        """Return the form errors for this address: empty if a clock answers."""
        try:
            await ClocTeckAPI(
                host, async_get_clientsession(self.hass)
            ).async_get_config()
        except ClocTeckConnectionError:
            return {"base": "cannot_connect"}
        except ClocTeckApiError:
            return {"base": "not_a_clock"}
        except Exception:
            _LOGGER.exception("Unexpected error during config flow")
            return {"base": "unknown"}
        return {}
