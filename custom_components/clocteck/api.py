"""API client for ClocTeck Nixie Tube Clock."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)


class ClocTeckApiError(Exception):
    """Base exception for ClocTeck API errors."""


class ClocTeckConnectionError(ClocTeckApiError):
    """Exception for connection errors."""


class ClocTeckAPI:
    """HTTP client for ClocTeck Nixie Tube Clock REST API."""

    def __init__(self, host: str, session: aiohttp.ClientSession) -> None:
        """Initialize the API client."""
        self._host = host
        self._session = session
        self._base_url = f"http://{host}"

    @property
    def host(self) -> str:
        """Return the device host."""
        return self._host

    async def _request(self, path: str, params: dict[str, Any] | None = None) -> str:
        """Make a GET request to the device."""
        url = f"{self._base_url}{path}"
        try:
            async with asyncio.timeout(10):
                async with self._session.get(url, params=params) as resp:
                    resp.raise_for_status()
                    return await resp.text()
        except asyncio.TimeoutError as err:
            raise ClocTeckConnectionError(
                f"Timeout connecting to {self._host}"
            ) from err
        except aiohttp.ClientError as err:
            raise ClocTeckConnectionError(
                f"Error connecting to {self._host}: {err}"
            ) from err

    async def async_get_config(self) -> dict[str, Any]:
        """Get the current device configuration.

        Returns a dict like:
        {
            "h1": 0, "h2": 360, ..., "h6": 360,
            "s1": 254, "s2": 255, ..., "s6": 255,
            "mode": 2, "is24h": 1, "outcarry": 0,
            "light": 254, "tz": 1, "dst": 1,
            "alarmh": 0, "alarmm": 0, "mypassword": ""
        }
        """
        text = await self._request("/config")
        try:
            import json

            return json.loads(text)
        except (ValueError, KeyError) as err:
            raise ClocTeckApiError(
                f"Invalid response from {self._host}: {text}"
            ) from err

    async def async_set_tube_color(
        self, tube: int, hue: int, saturation: int, value: int
    ) -> None:
        """Set the color of a tube or all tubes.

        Args:
            tube: 1 = all tubes, 2-6 = individual tubes 1-5.
            hue: Hue value (0-360).
            saturation: Saturation value (0-255).
            value: Brightness/value (0-100).
        """
        params = {"t": tube, "h": hue, "s": saturation, "v": value}
        _LOGGER.debug("Setting tube color: %s", params)
        await self._request("/tubecolor", params)

    async def async_set_mode(self, mode: int) -> None:
        """Set the display mode.

        Args:
            mode: 1=Custom, 2=Rainbow Gradient, 3=Breathing Gradient,
                  4=Flowing Gradient, 5=Test.
        """
        params = {"m": mode, "s": 1}
        _LOGGER.debug("Setting mode: %s", params)
        await self._request("/mode", params)
