"""Well-stream inflow to the separator: normal variation, surges, water-cut changes, slugs."""
from dataclasses import dataclass, field
import math
import random


def _ramp(t: float, start: float, end, ramp_s: float) -> float:
    """0 to 1 window shape with linear ramps at both ends. end=None means permanent."""
    if t < start:
        return 0.0
    up = min(1.0, (t - start) / ramp_s) if ramp_s > 0 else 1.0
    if end is None or t < end:
        return up
    down = 1.0 - min(1.0, (t - end) / ramp_s) if ramp_s > 0 else 0.0
    return max(0.0, min(up, down))


@dataclass
class InflowStep:
    """Change inflow by dq_m3h and/or move water cut to wc_to, for a window."""
    start_s: float
    duration_s: float | None = None
    dq_m3h: float = 0.0
    wc_to: float | None = None
    ramp_s: float = 60.0


@dataclass
class Slugging:
    """Periodic liquid slugs at the inlet water cut."""
    start_s: float
    period_s: float = 1200.0
    slug_s: float = 240.0
    dq_m3h: float = 60.0
    end_s: float | None = None


@dataclass
class InflowProfile:
    base_q_m3h: float = 100.0
    base_wc: float = 0.40
    variation: bool = False          # Ornstein-Uhlenbeck wander of normal operation
    q_sigma_m3h: float = 3.0
    q_tau_s: float = 600.0
    wc_sigma: float = 0.01
    wc_tau_s: float = 7200.0
    events: list = field(default_factory=list)
    seed: int = 0

    def __post_init__(self):
        self._rng = random.Random(self.seed + 1009)
        self._q_dev = 0.0
        self._wc_dev = 0.0

    def step(self, t: float, dt: float) -> tuple[float, float]:
        if self.variation:
            for name, sigma, tau in (("_q_dev", self.q_sigma_m3h, self.q_tau_s),
                                     ("_wc_dev", self.wc_sigma, self.wc_tau_s)):
                a = math.exp(-dt / tau)
                x = getattr(self, name) * a + sigma * math.sqrt(1 - a * a) * self._rng.gauss(0, 1)
                setattr(self, name, x)
        q = self.base_q_m3h + self._q_dev
        wc = self.base_wc + self._wc_dev
        for ev in self.events:
            if isinstance(ev, InflowStep):
                end = None if ev.duration_s is None else ev.start_s + ev.duration_s
                k = _ramp(t, ev.start_s, end, ev.ramp_s)
                q += k * ev.dq_m3h
                if ev.wc_to is not None:
                    wc += k * (ev.wc_to - self.base_wc)
            elif isinstance(ev, Slugging):
                if t >= ev.start_s and (ev.end_s is None or t < ev.end_s):
                    phase = (t - ev.start_s) % ev.period_s
                    if phase < ev.slug_s:
                        # smooth half-sine slug shape
                        q += ev.dq_m3h * math.sin(math.pi * phase / ev.slug_s)
        return max(q, 0.0), min(max(wc, 0.0), 0.98)
