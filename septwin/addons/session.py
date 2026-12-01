"""Demo session and registry with optional additions, built on the unchanged base demo.

AddonSession is a DemoSession whose station reads through the OPC UA link (when one is given)
and whose every 1 s step is copied to a time-series sink (when one is given). With neither,
it behaves exactly like DemoSession. The base demo never imports this module.
"""
from __future__ import annotations

import secrets

from septwin.demo.session import DemoSession, SessionRegistry


class AddonSession(DemoSession):
    # set on the class by make_registry(); kept off the dataclass fields on purpose
    opc_link = None
    sink = None

    @property
    def station(self):
        return self.__dict__.get("_addon_station")

    @station.setter
    def station(self, value):
        link = type(self).opc_link
        if link is not None:
            from septwin.addons.opcua.link import OpcUaStation
            if not isinstance(value, OpcUaStation):
                value = OpcUaStation(value, link)
        self.__dict__["_addon_station"] = value

    def reset(self, scenario=None, seed=None):
        with self.lock:
            sink = type(self).sink
            if sink is not None:
                sink.new_run(scenario or self.scenario, self.seed if seed is None else int(seed))
            super().reset(scenario, seed)

    def _step_n(self, n: int):
        sink = type(self).sink
        if sink is None:
            return super()._step_n(n)
        for _ in range(max(0, int(n))):
            before = self.meas.t if self.meas is not None else None
            super()._step_n(1)
            if self.meas is None or self.meas.t == before:
                break
            if sink.due(self.meas.t):
                alarms = self.twin.alarms.visible() if self.twin.alarms is not None else []
                sink.record(self.meas, self.out, self.station.truth, alarms)

    def snapshot(self) -> dict:
        snap = super().snapshot()
        link, sink = type(self).opc_link, type(self).sink
        snap["data_path"] = "opcua" if link is not None else "direct"
        if link is not None:
            snap["opcua"] = link.stats()
        if sink is not None:
            snap["timeseries"] = sink.stats()
        return snap


class AddonRegistry(SessionRegistry):
    session_cls = AddonSession

    def _create_locked(self):
        sid = secrets.token_urlsafe(16)
        while sid in self._sessions:
            sid = secrets.token_urlsafe(16)
        sess = self.session_cls(ml_model=self._ml_model())
        sess.sid = sid
        sess.touch()
        sess.start_clock()
        self._sessions[sid] = sess
        return sess


def make_registry(opc_link=None, sink=None, idle_s: float = 24 * 3600.0):
    """A registry factory for septwin.demo.app's lifespan. One live session only: the OPC UA
    server and the time-series store each hold one plant."""
    cls = type("ConfiguredAddonSession", (AddonSession,), {"opc_link": opc_link, "sink": sink})
    reg_cls = type("ConfiguredAddonRegistry", (AddonRegistry,), {"session_cls": cls})

    def factory(*args, **kwargs):
        kwargs.setdefault("cap", 1)
        kwargs.setdefault("idle_s", idle_s)
        kwargs.setdefault("fallback", True)
        return reg_cls(*args, **kwargs)
    return factory
