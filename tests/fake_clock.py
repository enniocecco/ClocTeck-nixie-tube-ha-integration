"""A fake ClocTeck clock: a small HTTP server on 127.0.0.1.

It implements only what the integration relies on, as described in the
docstrings of api.py. Two behaviours of the real clock are not documented
there, so these are assumptions. Trying version 1.1.0 by hand on a real CT-001
showed nothing against them:

- a command for all tubes (t=1) also sets the overall brightness, "light";
- a command for a single tube leaves "light" alone.
"""

from __future__ import annotations

from typing import Any

from aiohttp import web
from aiohttp.test_utils import TestServer

PASSWORD = "do-not-log-me"


class FakeClock:
    """State of the clock, plus a record of the commands it received."""

    def __init__(self) -> None:
        """Start as a clock showing the Rainbow effect at full brightness."""
        self.config: dict[str, Any] = {
            **{f"h{i}": 360 for i in range(1, 7)},
            **{f"s{i}": 255 for i in range(1, 7)},
            "mode": 2,
            "is24h": 1,
            "outcarry": 0,
            "light": 254,
            "tz": 1,
            "dst": 1,
            "alarmh": 0,
            "alarmm": 0,
            "mypassword": PASSWORD,
        }
        self.commands: list[tuple[str, dict[str, int]]] = []
        # Set these to make /config misbehave.
        self.raw_config: str | None = None
        self.status = 200

        app = web.Application()
        app.router.add_get("/config", self._get_config)
        app.router.add_get("/tubecolor", self._set_tube_color)
        app.router.add_get("/mode", self._set_mode)
        self._server = TestServer(app, host="127.0.0.1")

    @property
    def host(self) -> str:
        """Return the address to type in the config flow."""
        return f"127.0.0.1:{self._server.port}"

    async def start(self) -> None:
        """Start listening on a free port."""
        await self._server.start_server()

    async def stop(self) -> None:
        """Stop the server, as if the clock had been unplugged."""
        await self._server.close()

    async def _get_config(self, request: web.Request) -> web.Response:
        if self.raw_config is not None:
            return web.Response(status=self.status, text=self.raw_config)
        return web.json_response(self.config, status=self.status)

    async def _set_tube_color(self, request: web.Request) -> web.Response:
        params = {key: int(value) for key, value in request.query.items()}
        self.commands.append(("tubecolor", params))
        tubes = range(1, 7) if params["t"] == 1 else [params["t"]]
        for tube in tubes:
            self.config[f"h{tube}"] = params["h"]
            self.config[f"s{tube}"] = params["s"]
        if params["t"] == 1:
            self.config["light"] = round(params["v"] * 254 / 100)
        return web.Response(text="OK")

    async def _set_mode(self, request: web.Request) -> web.Response:
        params = {key: int(value) for key, value in request.query.items()}
        self.commands.append(("mode", params))
        self.config["mode"] = params["m"]
        return web.Response(text="OK")
