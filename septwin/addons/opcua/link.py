"""Lock-step OPC UA link: the simulated plant publishes each 1 s packet on a real opc.tcp
socket, and the twin's input is only what SepTwinOpcReader reads back.

    Station.step()  ->  PlantOpcServer.publish()  ->  opc.tcp (loopback)  ->  SepTwinOpcReader.read_packet()  ->  SepTwin.step()

Lock-step (plant waits for the reader) keeps the demo controls (Start, Pause, 1x/10x/60x,
step) working exactly as in the plain demo. The free-running server in server.py is for
third-party OPC UA clients.
"""
from __future__ import annotations

import copy
import socket
import time

from .client import SepTwinOpcReader
from .loop import LoopThread
from .security import LinkSecurity
from .server import PlantOpcServer


def free_port(host: str = "127.0.0.1") -> int:
    with socket.socket() as s:
        s.bind((host, 0))
        return s.getsockname()[1]


class OpcUaLink:
    def __init__(self, endpoint: str | None = None, security: LinkSecurity | None = None,
                 host: str = "127.0.0.1", port: int | None = None):
        self.security = security or LinkSecurity()
        if endpoint is None:
            endpoint = f"opc.tcp://{host}:{port or free_port(host)}/septwin/"
        self.endpoint = endpoint
        self._loop = LoopThread()
        self.server = PlantOpcServer(endpoint, self.security)
        self.reader = SepTwinOpcReader(endpoint, self.security)
        self.packets = 0
        self.read_s = 0.0
        self.started = False

    def start(self) -> "OpcUaLink":
        self._loop.run(self.server.start())
        self._loop.run(self.reader.connect())
        self.started = True
        return self

    def transfer(self, m):
        """Plant side publishes m; the twin side reads it back over OPC UA."""
        t0 = time.perf_counter()
        self._loop.run(self.server.publish(m))
        out = self._loop.run(self.reader.read_packet())
        self.read_s += time.perf_counter() - t0
        self.packets += 1
        return out

    def stats(self) -> dict:
        return {"endpoint": self.endpoint, "security": self.security.mode, "packets": self.packets,
                "mean_round_trip_ms": round(1000.0 * self.read_s / self.packets, 3) if self.packets else None}

    def close(self):
        if self.started:
            try:
                self._loop.run(self.reader.disconnect(), timeout=5)
            except Exception:
                pass
            try:
                self._loop.run(self.server.stop(), timeout=10)
            except Exception:
                pass
            self.started = False
        self._loop.stop()


class OpcUaStation:
    """Wraps a simulated Station. step() returns the packet as read over OPC UA, not the
    in-memory one. Everything else (plant fingerprint, what-if forks) uses the simulator, which
    is the plant side; a deep copy (what-if) is a plain Station with no link."""

    def __init__(self, inner, link: OpcUaLink):
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "_link", link)

    def step(self, dt: float | None = None):
        return self._link.transfer(self._inner.step(dt))

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def __setattr__(self, name, value):
        setattr(self._inner, name, value)

    def __deepcopy__(self, memo):
        return copy.deepcopy(self._inner, memo)
