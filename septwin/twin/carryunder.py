"""Oil carry-under monitor: oil leaving with the produced water.

Why: when an emulsion band sits on the water outlet, oil leaves through the water line.
A displacer interface sensor and the DP cell both read the mass-equivalent interface, so
the band itself is invisible to them. Its consequence is not: oil that leaves through the
water line no longer leaves through the oil line, while the gas released (FT-101G) still
follows the oil coming in. So, at steady level,

    oil in  = FT-101G / GOR
    oil out = FT-101O * (1 - water in oil) + FT-101W * (oil in water)

GOR is not measured, so the ratio r = oil out (oil line) / gas is learned while all is
normal and frozen while carry-under is suspected. Then

    carry-under [m3/h] = r0 * gas - FT-101O * (1 - water in oil)
    oil in water        = carry-under / FT-101W

Limits (stated, not hidden): a real change of gas-oil ratio looks the same (GOR changes
over days to weeks, an emulsion over hours, so r0 learns slowly and is frozen when
suspected); liquid carried into the gas line by foam or a high level also removes oil
from the oil line, so the monitor is held during foam and upsets; it needs steady flow.
"""
import math


class CarryUnderMonitor:
    def __init__(self, tau_s: float = 600.0, tau_r0_s: float = 6 * 3600.0,
                 warmup_s: float = 3600.0, steady_frac: float = 0.08):
        self.tau_s, self.tau_r0_s, self.warmup_s, self.steady_frac = tau_s, tau_r0_s, warmup_s, steady_frac
        self.g = self.o = self.w = None
        self.q_fast = self.q_slow = None
        self.w_fast = self.w_slow = None
        self.r0 = None
        self.s0 = None            # learned water-line share FT-101W / (FT-101O + FT-101W)
        self.c_water_m3h = 0.0    # carry-under implied by the water line (excess water-line flow)
        self.consistent = False
        self.age = 0.0
        self.ok_s = 0.0
        self.carry_m3h = 0.0
        self.oiw = 0.0
        self.valid = False

    @staticmethod
    def _ew(x, v, dt, tau):
        return v if x is None else x + min(1.0, dt / tau) * (v - x)

    def update(self, gas, qo, qw, wio, dt, gate_ok: bool, freeze: bool) -> float:
        if any(not math.isfinite(a) for a in (gas, qo, qw, wio)):
            self.valid = False
            return self.oiw
        oil_line = qo * (1.0 - wio)
        self.g = self._ew(self.g, gas, dt, self.tau_s)
        self.o = self._ew(self.o, oil_line, dt, self.tau_s)
        self.w = self._ew(self.w, qw, dt, self.tau_s)
        self.q_fast = self._ew(self.q_fast, qo + qw, dt, 120.0)
        self.q_slow = self._ew(self.q_slow, qo + qw, dt, 1200.0)
        self.w_fast = self._ew(self.w_fast, qw, dt, 120.0)
        self.w_slow = self._ew(self.w_slow, qw, dt, 1200.0)
        # steady inlet and steady dump flow (a dump loop catching up after a surge changes
        # the oil inventory and would look like carry-under)
        steady = (abs(self.q_fast - self.q_slow) < self.steady_frac * max(self.q_slow, 1e-6)
                  and abs(self.w_fast - self.w_slow) < 0.10 * max(self.w_slow, 1e-6))
        ok = gate_ok and steady and self.g > 1e-6
        self.ok_s = self.ok_s + dt if ok else 0.0
        self.valid = self.ok_s >= self.tau_s          # smoothing has settled since the last upset
        if not self.valid:
            return self.oiw
        r = self.o / self.g
        tot = self.o + self.w
        share = self.w / max(tot, 1e-6)
        if self.r0 is None:
            self.r0 = r
        if self.s0 is None:
            self.s0 = share
        if not freeze:
            self.age += dt
            tau = 600.0 if self.age < self.warmup_s else self.tau_r0_s
            # learn only from samples that do not look like carry-under
            if self.age < self.warmup_s or self.oiw < 0.02:
                self.r0 += min(1.0, dt / tau) * (r - self.r0)
                self.s0 += min(1.0, dt / tau) * (share - self.s0)
        self.carry_m3h = self.r0 * self.g - self.o
        # Second, independent view: oil that leaves through the water line moves flow from the
        # oil line to the water line. A gas-oil ratio change moves the gas flow only.
        self.c_water_m3h = (share - self.s0) * tot
        self.consistent = self.c_water_m3h > 0.5 * self.carry_m3h
        self.oiw = max(self.carry_m3h, 0.0) / max(self.w, 1e-3)
        return self.oiw

    def rebase(self):
        """A gas-oil ratio change was detected: learn the ratio again (fast warm-up)."""
        self.age = 0.0

    @property
    def ready(self) -> bool:
        return self.valid and self.age >= self.warmup_s
