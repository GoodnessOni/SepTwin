"""Emulsion band monitor (added 1 Dec 2026, simulated tests only).

Idea: the local dump controller holds its own interface sensor at setpoint. If that sensor
reads the top of an emulsion band (guided wave radar and capacitance probes often do), the
DP transmitter, which weighs the liquid column, sees the band as part oil and part water
and puts the mass-equivalent interface BELOW setpoint by (1 - phi) * L, where L is the band
thickness and phi its water fraction. So a persistent drop of the DP-based interface below
its normal position, while the dump loop is in control, is the emulsion signature:

    L_hat = delta / (1 - phi_assumed)

phi is not measured; the band is reported for phi between 0.5 and 0.8 (assumption).
Limits, stated plainly:
  * if the interface sensor is density weighted (displacer) the band is invisible to
    this method; SepTwin then cannot see it from LT, DP and flows;
  * a negative DP zero shift or a rise in produced-water density gives the same signature,
    so the advisory names those as alternative causes.
"""
import math


class EmulsionMonitor:
    def __init__(self, setpoint: float, dump_cap_m3h: float, phi_assumed: float = 0.65,
                 tau_short_s: float = 600.0, tau_base_s: float = 4 * 3600.0, warmup_s: float = 1800.0,
                 freeze_delta_m: float = 0.02):
        self.sp, self.cap = setpoint, dump_cap_m3h
        self.phi = phi_assumed
        self.tau_short_s, self.tau_base_s = tau_short_s, tau_base_s
        self.warmup_s, self.freeze = warmup_s, freeze_delta_m
        self.short = None
        self.base = None
        self.t = 0.0
        self.delta = 0.0
        self.in_control = False
        self._out_s = 0.0
        self._warm_t0 = 0.0

    def update(self, h_i: float, rate_m_per_min: float, q_water_m3h: float, ok: bool, dt: float):
        self.t += dt
        x = self.sp - h_i
        self.in_control = (ok and 0.05 * self.cap < q_water_m3h < 0.90 * self.cap
                           and abs(rate_m_per_min) < 0.005)
        if not self.in_control:
            self._out_s += dt
            if self._out_s > 300.0:
                # a real upset (surge, stuck valve, transmitter trouble): the reference is no
                # longer trusted; re-learn it once the loop is back in control
                self.delta = 0.0
                self.base = None
            return
        if self._out_s > 300.0 or self.base is None and self.short is not None and self._warm_t0 == 0.0:
            self._warm_t0 = self.t
        self._out_s = 0.0
        a = min(1.0, dt / self.tau_short_s)
        self.short = x if (self.short is None or self.base is None and self.t - self._warm_t0 < dt * 1.5) \
            else self.short + a * (x - self.short)
        if self.base is None or self.t - self._warm_t0 <= self.warmup_s:
            self.base = self.short
            self.delta = 0.0
            return
        self.delta = self.short - self.base
        if self.delta < self.freeze:
            b = min(1.0, dt / self.tau_base_s)
            self.base += b * (self.short - self.base)

    @property
    def thickness_m(self) -> float:
        return max(self.delta, 0.0) / (1.0 - self.phi)

    def thickness_range_m(self):
        d = max(self.delta, 0.0)
        return d / (1.0 - 0.5), d / (1.0 - 0.8)
