from __future__ import annotations

import select
import socket
import time

IAC = 0xFF
DONT = 254
DO = 253
WONT = 252
WILL = 251
SB = 250
SE = 240

_TWO_BYTE_CMDS = {DONT, DO, WONT, WILL}


class TelnetClient:
    """A minimal, dependency-free telnet client.

    Strips every option negotiation the server offers (DO/WILL/SB...SE)
    out of the stream and otherwise ignores it - no WONT/DONT replies are
    sent back. Dead Souls' FluffOS driver doesn't cleanly separate
    telnet protocol bytes from raw line input while it's reading the
    "what name do you wish?" prompt, so a reply sent around then gets
    appended into the name buffer instead of being consumed as protocol
    - garbling the login. Silently ignoring negotiation avoids that
    while still working fine for a plain-text-only session.
    """

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self.sock: socket.socket | None = None
        self._raw_buffer = b""

    def connect(self, timeout: float = 10.0) -> None:
        self.sock = socket.create_connection((self.host, self.port), timeout=timeout)
        self.sock.setblocking(False)

    def close(self) -> None:
        if self.sock is not None:
            self.sock.close()
            self.sock = None

    def send_line(self, line: str) -> None:
        self._send(line.encode("utf-8", errors="replace") + b"\r\n")

    def _send(self, data: bytes) -> None:
        assert self.sock is not None
        self.sock.sendall(data.replace(b"\xff", b"\xff\xff"))

    def _drain_socket(self, timeout: float) -> bytes:
        assert self.sock is not None
        readable, _, _ = select.select([self.sock], [], [], timeout)
        if not readable:
            return b""
        try:
            chunk = self.sock.recv(4096)
        except BlockingIOError:
            return b""
        if chunk == b"":
            raise ConnectionError("MUD closed the connection")
        return chunk

    def _strip_negotiation(self, data: bytes) -> str:
        self._raw_buffer += data
        clean = bytearray()
        buf = self._raw_buffer
        i = 0
        while i < len(buf):
            byte = buf[i]
            if byte != IAC:
                clean.append(byte)
                i += 1
                continue

            if i + 1 >= len(buf):
                break

            cmd = buf[i + 1]
            if cmd == IAC:
                clean.append(IAC)
                i += 2
            elif cmd in _TWO_BYTE_CMDS:
                if i + 2 >= len(buf):
                    break
                i += 3
            elif cmd == SB:
                end = buf.find(bytes([IAC, SE]), i + 2)
                if end == -1:
                    break
                i = end + 2
            else:
                i += 2

        self._raw_buffer = buf[i:]
        return clean.decode("utf-8", errors="replace")

    def read_until_quiet(self, quiet_seconds: float = 0.5, overall_timeout: float = 30.0) -> str:
        deadline = time.monotonic() + overall_timeout
        collected = ""
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            chunk = self._drain_socket(min(quiet_seconds, remaining))
            if not chunk:
                if collected:
                    break
                continue
            collected += self._strip_negotiation(chunk)
        return collected
