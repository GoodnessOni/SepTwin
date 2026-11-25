"""Residual layer: model health and data quality.

Normalised innovations (measurement minus model prediction, divided by their
expected spread) are smoothed over 15 minutes. White, well-modelled noise keeps
them near zero; a drifting transmitter or foam pulls them away and keeps them away.
A gas-consistency residual checks the estimated water cut against the gas meter,
because inlet gas follows the oil fraction of the inflow.

A slow DPT-101 drift can look like a real water-cut rise with these instruments,
so the DP residual may move without crossing HEALTH_LIMIT. A slow-loop sample
check to close that gap is planned and is not used in this build.
"""
import math

from ..params import SM3_PER_KMOL

NOISY_TAGS = ("LT-101", "DPT-101", "FT-101O", "FT-101W", "FT-101G", "PT-101")


class Ewma:
    def __init__(self, tau_s: float, x0: float = 0.0):
        self.tau_s, self.x = tau_s, x0

    def update(self, v: float, dt: float) -> float:
        a = min(1.0, dt / self.tau_s)
        self.x += a * (v - self.x)
        return self.x


class Residuals:
    """Keeps smoothed residuals and noise statistics for the reason panel and the ML layer."""

    HEALTH_LIMIT = 1.0     # |smoothed normalised innovation| above this means low confidence

    def __init__(self, tau_s: float = 900.0):
        self.innov = {"LT-101": Ewma(tau_s), "DPT-101": Ewma(tau_s)}
        self.lt_var = Ewma(300.0, 1.0)     # running mean of squared normalised LT innovation
        self.gas = Ewma(1800.0)
        self.latest = {}

    def add_innovation(self, tag: str, nu: float, s: float, dt: float):
        z = nu / math.sqrt(s)
        self.latest[tag] = self.innov[tag].update(z, dt)
        if tag == "LT-101":
            self.lt_var.update(min(z * z, 100.0), dt)

    def add_gas(self, measured_sm3h: float, q_in_m3h: float, wc: float, gor: float, dt: float):
        pred = gor * q_in_m3h * (1.0 - wc)
        if pred > 1.0:
            self.gas.update((measured_sm3h - pred) / pred, dt)

    @property
    def lt_noise_ratio(self) -> float:
        return math.sqrt(max(self.lt_var.x, 0.0))

    def values(self) -> dict:
        return {"LT-101": self.innov["LT-101"].x, "DPT-101": self.innov["DPT-101"].x,
                "gas_consistency": self.gas.x, "lt_noise_ratio": self.lt_noise_ratio}

    def unhealthy(self) -> list:
        return [k for k in ("LT-101", "DPT-101") if abs(self.innov[k].x) > self.HEALTH_LIMIT]


class DataQuality:
    """Flags tags that are bad, old (timestamp age) or flat-lined (frozen noisy value)."""

    def __init__(self, max_age_s: float = 5.0, flatline_samples: int = 15):
        self.max_age_s, self.flat_n = max_age_s, flatline_samples
        self._last, self._count = {}, {}

    def check(self, m) -> dict:
        status = {}
        for tag, v in m.values.items():
            if m.quality.get(tag) != "good" or v is None or (isinstance(v, float) and math.isnan(v)):
                status[tag] = "bad"
                continue
            if tag == "LG-101":
                status[tag] = "manual"
                continue
            age = m.t - m.stamps.get(tag, m.t)
            if tag in NOISY_TAGS:
                same = self._last.get(tag) == v
                self._count[tag] = self._count.get(tag, 0) + 1 if same else 0
                self._last[tag] = v
            if age > self.max_age_s:
                status[tag] = "stale"
            elif self._count.get(tag, 0) >= self.flat_n:
                status[tag] = "flatline"
            else:
                status[tag] = "good"
        return status
