"""A scripted fake AWOL Link projector for tests.

It speaks just enough of the protocol to exercise the client: greeting with
or without a security code, scripted replies per command header, ERRx
answers, the "silent" standby behaviour and the single-session rule.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import hashlib

#: Replies of a VisionMaster Pro2 that is on, used by default in tests.
DEFAULT_VALUES = {
    "%1POWR": "1",
    "%2INPT": "31",
    "%1AVMT": "20",
    "%3VOLM": "35",
    "%1INF1": "AWOL VISION",
    "%1INF2": "VisionMaster Pro2",
    "%1INFO": "Elgant Grey",
    "%1NAME": "Living room",
    "%2SVER": "V02.01.00E.Q0718 83 OEM01.0.0.0",
    "%3PICT": "HDR Theater",
    "%3PICL": "HDR Standard,HDR Vivid,HDR Theater",
    "%3LASL": "7",
}


@dataclass
class FakeProjector:
    """Scripted projector listening on 127.0.0.1."""

    security_code: str | None = None
    random_token: str = "498e4a67"
    #: Sign-in form the projector accepts: ``"awol"`` (md5(code + random) on
    #: its own line, then ``PJLINK 1 OK``, like the Pro2) or ``"pjlink"``
    #: (standard PJLink: md5(random + code) in front of the first command, as
    #: AWOL's Aetherion sheet shows).
    auth_form: str = "awol"
    #: Reply value per command header, e.g. {"%1POWR": "1"}.
    values: dict[str, str] = field(default_factory=dict)
    #: Headers that answer ERR3 on query or set.
    unavailable: set[str] = field(default_factory=set)
    #: Error per header for set commands, e.g. {"%3MOTN": "ERR2"}.
    refused: dict[str, str] = field(default_factory=dict)
    #: If True the projector accepts connections but never greets (standby).
    silent: bool = False
    #: Delay before every reply, to simulate the real half-second latency.
    reply_delay: float = 0.0
    #: Reply lines injected before the next real answer (unsolicited).
    unsolicited: list[str] = field(default_factory=list)
    #: Seconds after a ``%1POWR 1`` during which ``%1POWR 0`` answers ERR2
    #: (a projector that is still starting up). 0 turns the mode off.
    starting_for: float = 0.0
    received: list[str] = field(default_factory=list)
    connections: int = 0
    greeted: int = 0
    _server: asyncio.Server | None = None
    _busy: asyncio.Lock = field(default_factory=asyncio.Lock)
    _starting_until: float = 0.0

    async def start(self) -> None:
        """Start listening on an ephemeral port."""
        self._server = await asyncio.start_server(self._handle, "127.0.0.1", 0)

    @property
    def port(self) -> int:
        """Return the listening port."""
        assert self._server is not None
        return int(self._server.sockets[0].getsockname()[1])

    async def stop(self) -> None:
        """Stop the server."""
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.connections += 1
        try:
            if self.silent:
                # Real projectors keep the socket open and never answer.
                await reader.read()
                return
            async with self._busy:  # one session at a time, like the hardware
                first = await self._greet(reader, writer)
                if first is None:
                    return
                await self._serve(reader, writer, first)
        except ConnectionError, asyncio.IncompleteReadError:
            pass
        finally:
            writer.close()

    async def _greet(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> str | None:
        """Greet and check the code; return a command sent with the digest, or None if refused."""
        if self.security_code is None:
            # A VisionMaster Pro2 sends a trailing space (observed 2026-10-29).
            writer.write(b"PJLINK 0 \r")
            await writer.drain()
            self.greeted += 1
            return ""
        writer.write(f"PJLINK 1 {self.random_token}\r".encode())
        await writer.drain()
        line = (await reader.readuntil(b"\r")).decode().strip()
        if self.auth_form == "pjlink":
            expected = hashlib.md5(  # noqa: S324
                f"{self.random_token}{self.security_code}".encode()
            ).hexdigest()
            if line[:32] != expected or not line[32:]:
                writer.write(b"PJLINK ERRA\r")
                await writer.drain()
                return None
            self.greeted += 1
            return line[32:]
        expected = hashlib.md5(  # noqa: S324
            f"{self.security_code}{self.random_token}".encode()
        ).hexdigest()
        if line != expected:
            writer.write(b"PJLINK ERRA\r")
            await writer.drain()
            return None
        writer.write(b"PJLINK 1 OK\r")
        await writer.drain()
        self.greeted += 1
        return ""

    async def _serve(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, first: str = ""
    ) -> None:
        while True:
            if first:
                line, first = first, ""
            else:
                line = (await reader.readuntil(b"\r")).decode().strip("\r\n")
            self.received.append(line)
            header, _, argument = line.partition(" ")
            if self.reply_delay:
                await asyncio.sleep(self.reply_delay)
            while self.unsolicited:
                writer.write(f"{self.unsolicited.pop(0)}\r".encode())
            writer.write(f"{self._reply(header, argument)}\r".encode())
            await writer.drain()

    def _starting_error(self, argument: str) -> str | None:
        """Refuse standby with ERR2 while the projector is "starting up"."""
        now = asyncio.get_running_loop().time()
        if argument == "1" and self.starting_for:
            self._starting_until = now + self.starting_for
        return "ERR2" if argument == "0" and now < self._starting_until else None

    def _reply(self, header: str, argument: str) -> str:
        error = "ERR3" if header in self.unavailable else None
        if header == "%1POWR":
            error = error or self._starting_error(argument)
        if argument != "?":
            error = error or self.refused.get(header)
        if error:
            return f"{header}={error}"
        if argument == "?":
            if header.endswith(("LSMN", "ZMMN", "FCMN")):
                return f"{header}=OK"  # lens menus: actions written as queries
            if header in self.values:
                return f"{header}={self.values[header]}"
            # The Pro2 keeps the ? in the header for unknown class 3 codes.
            return f"{header}?=ERR1" if header.startswith("%3") else f"{header}=ERR1"
        if header in self.values or header.endswith(("RCNC", "SVOL")):
            if header in self.values:
                self.values[header] = argument
            return f"{header}=OK"
        return f"{header}=ERR1"
