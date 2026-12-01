"""Injected faults. Each fault changes the true plant or an instrument in a known way."""
import math
from dataclasses import dataclass

from .inflow import Slugging


@dataclass
class SensorDrift:
    """Bias plus linear drift on one transmitter (affects the loop that uses it too)."""
    tag: str
    start_s: float
    rate_per_h: float = 0.0
    bias: float = 0.0
    duration_s: float | None = None   # None: lasts until the end of the run

    def offset(self, t: float) -> float:
        if t < self.start_s:
            return 0.0
        if self.duration_s is not None and t >= self.start_s + self.duration_s:
            return 0.0
        return self.bias + self.rate_per_h * (t - self.start_s) / 3600.0


@dataclass
class SensorFreeze:
    """Published values stop updating (RTU or comms outage). Local loops keep running."""
    start_s: float
    duration_s: float
    tags: tuple = ("*",)
    keep_timestamps: bool = False   # True: link repeats old values with fresh stamps

    def active(self, t: float) -> bool:
        return self.start_s <= t < self.start_s + self.duration_s

    def covers(self, tag: str) -> bool:
        return "*" in self.tags or tag in self.tags


@dataclass
class DumpValveStuck:
    """Water dump valve freezes at its position at start_s."""
    start_s: float


@dataclass
class DumpValveSluggish:
    """Water dump valve responds slowly and with stiction from start_s."""
    start_s: float
    tau_s: float = 600.0
    stiction: float = 0.05


@dataclass
class Foaming:
    """Foam layer: lowers the effective carry-over height, carries liquid into the gas
    line, and makes the level transmitter read high and noisy."""
    start_s: float
    severity: float = 1.0
    ramp_s: float = 1200.0
    duration_s: float | None = None

    def level(self, t: float) -> float:
        if t < self.start_s:
            return 0.0
        if self.duration_s is not None and t >= self.start_s + self.duration_s:
            return 0.0
        return self.severity * min(1.0, (t - self.start_s) / self.ramp_s)


def slugging(start_s: float, period_s: float = 1200.0, slug_s: float = 240.0,
             dq_m3h: float = 60.0, end_s: float | None = None) -> Slugging:
    """Slugging is an inflow disturbance; it is added to the InflowProfile events."""
    return Slugging(start_s, period_s, slug_s, dq_m3h, end_s)


@dataclass
class Emulsion:
    """Emulsion (rag, dense-packed zone) band between free oil and free water.

    Thickness L grows first-order towards l_max (bulk coalescence rate proportional to the
    layer volume, Khatri et al. 2011, Colloids Surf. A 384:630) after demulsifier is lost at
    start_s, and decays the same way after end_s. The water fraction phi rises from phi0 to
    phi1 as the band thickens and packs (dense-packed zone, Zlobin et al. 2026 data,
    zenodo.org/records/18781329). sensor_reads: what the local interface sensor feeding the
    dump controller sees: "top" (top of the band, as guided wave radar often does in
    emulsions, Emerson technical note) or "mass" (density weighted, like a displacer).
    All values are assumptions for simulation.
    """
    start_s: float
    l_max_m: float = 0.35
    tau_s: float = 2400.0
    phi0: float = 0.55
    phi1: float = 0.75
    end_s: float | None = None
    sensor_reads: str = "top"

    def thickness(self, t: float) -> float:
        if t < self.start_s:
            return 0.0
        grow = self.l_max_m * (1.0 - math.exp(-(t - self.start_s) / self.tau_s))
        if self.end_s is None or t < self.end_s:
            return grow
        l_end = self.l_max_m * (1.0 - math.exp(-(self.end_s - self.start_s) / self.tau_s))
        return l_end * math.exp(-(t - self.end_s) / self.tau_s)

    def phi(self, t: float) -> float:
        f = self.thickness(t) / max(self.l_max_m, 1e-9)
        return self.phi0 + (self.phi1 - self.phi0) * f


@dataclass
class GorChange:
    """Real change of the well-stream gas-oil ratio (a well switch, a new zone, gas coning).

    frac: relative change (0.15 = +15%), reached linearly over ramp_s from start_s
    (ramp_s 0 is a step). Not a fault of the separator: the twin must NOT call it carry-under."""
    start_s: float
    frac: float = 0.15
    ramp_s: float = 0.0
    announced: bool = False   # True: the DCS shows a well switch (manifold selection tag WELL-SEL)

    def factor(self, t: float) -> float:
        if t < self.start_s:
            return 1.0
        if self.ramp_s <= 0:
            return 1.0 + self.frac
        return 1.0 + self.frac * min(1.0, (t - self.start_s) / self.ramp_s)
