"""Foam detector for LT-101 (version 2, 1 Dec 2026).

Foam (or a failing level transmitter) shows as extra sample-to-sample scatter on the
level reading. Version 1 compared that scatter with a fixed design noise (0.01 m) and
fired above 1.8 times it. On real separator level data with no foam (Cranfield PRONTO,
LI502) it fired 13 to 42 % of the time, so it could not be trusted.

Version 2 changes, all unit free so the same code runs on real data in % or mm:
  * the baseline scatter is learned from the signal itself (slow average, only updated
    while the signal looks normal), instead of a fixed design value;
  * the short-term scatter must stay above the threshold for `persist_on_s` before foam
    is suspected, and below the clear threshold for `persist_off_s` before it clears;
  * a scatter rise that follows a change in an inlet flow is excused, and the baseline is
    re-learned quickly. Real level data shows why: on the Cranfield PRONTO rig the
    level scatter rose 10 to 50 times when the water and air inlet rates were raised,
    with no foam. In SepTwin the inlet proxy is the gas meter FT-101G (not the oil
    outlet, because the level controller moves the oil valve when foam lifts LT-101).
The threshold was chosen on real no-foam data (see scripts/real_data_check.py).
"""
import math


class FoamDetector:
    def __init__(self, thr_on: float = 3.0, thr_off: float = 2.0, tau_short_s: float = 120.0,
                 tau_base_s: float = 7200.0, warmup_s: float = 600.0,
                 persist_on_s: float = 600.0, persist_off_s: float = 600.0,
                 floor: float = 0.0, max_step: float | None = None,
                 flow_change_frac: float = 0.10, excuse_s: float = 1800.0,
                 tau_flow_s: float = 1200.0, tau_base_excused_s: float = 300.0):
        self.thr_on, self.thr_off = thr_on, thr_off
        self.tau_short_s, self.tau_base_s = tau_short_s, tau_base_s
        self.warmup_s = warmup_s
        self.persist_on_s, self.persist_off_s = persist_on_s, persist_off_s
        self.floor2 = floor * floor
        self.max_step = max_step
        self.short = None      # EWMA of d^2 / 2
        self.base = None       # learned normal value of d^2 / 2
        self.t = 0.0
        self._prev = None
        self._above = 0.0
        self._below = 0.0
        self.suspected = False
        self.ratio = 1.0
        self.flow_change_frac, self.excuse_s = flow_change_frac, excuse_s
        self.tau_flow_s, self.tau_base_excused_s = tau_flow_s, tau_base_excused_s
        self._flow_slow = None
        self._excuse_left = 0.0
        self.excused = False

    def _flows(self, flows, dt):
        """Excuse window after an inlet flow change: 2-minute average vs 20-minute average."""
        if flows is None:
            return
        flows = [float(f) for f in flows]
        if self._flow_slow is None:
            self._flow_slow = list(flows)
            self._flow_fast = list(flows)
            return
        a_s = min(1.0, dt / self.tau_flow_s)
        a_f = min(1.0, dt / 120.0)
        for i, f in enumerate(flows):
            if not math.isfinite(f):
                continue
            if not math.isfinite(self._flow_slow[i]):
                self._flow_slow[i] = self._flow_fast[i] = f
                continue
            self._flow_fast[i] += a_f * (f - self._flow_fast[i])
            self._flow_slow[i] += a_s * (f - self._flow_slow[i])
            ref = self._flow_slow[i]
            scale = max(abs(ref), self.flow_floor[i] if self.flow_floor else 1e-9)
            if abs(self._flow_fast[i] - ref) / scale > self.flow_change_frac:
                self._excuse_left = self.excuse_s

    flow_floor = None

    def update(self, x: float, dt: float, flows=None) -> bool:
        self._flows(flows, dt)
        self._excuse_left = max(0.0, self._excuse_left - dt)
        self.excused = self._excuse_left > 0.0
        if x is None or not math.isfinite(x):
            return self.suspected
        if self._prev is None:
            self._prev = x
            return self.suspected
        d = x - self._prev
        self._prev = x
        if self.max_step is not None:
            d = max(-self.max_step, min(self.max_step, d))
        v = 0.5 * d * d
        self.t += dt
        a = min(1.0, dt / self.tau_short_s)
        self.short = v if self.short is None else self.short + a * (v - self.short)
        if self.t <= self.warmup_s:
            # warm-up: plain running mean of the scatter
            n = self.t / max(dt, 1e-9)
            self.base = v if self.base is None else self.base + (v - self.base) / max(n, 1.0)
            self.ratio = 1.0
            return self.suspected
        base = max(self.base, self.floor2, 1e-30)
        self.ratio = math.sqrt(self.short / base)
        if self.excused and not self.suspected:
            b = min(1.0, dt / self.tau_base_excused_s)
            self.base += b * (self.short - self.base)
            self._above = 0.0
            return self.suspected
        if not self.suspected and self.ratio < self.thr_on:
            b = min(1.0, dt / self.tau_base_s)
            self.base += b * (self.short - self.base)
        if self.ratio > self.thr_on:
            self._above += dt
            self._below = 0.0
        elif self.ratio < self.thr_off:
            self._below += dt
            self._above = 0.0
        if not self.suspected and self._above >= self.persist_on_s:
            self.suspected = True
        elif self.suspected and self._below >= self.persist_off_s:
            self.suspected = False
        return self.suspected
