"""Injected faults. Each fault changes the true plant or an instrument in a known way."""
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
