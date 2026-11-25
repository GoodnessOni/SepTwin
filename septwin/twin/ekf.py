"""Extended Kalman filter for the separator.

State x = [h_L (m), h_I (m), Q_in (m3/h), WC (-)]. Inputs: measured oil-line and
water-line flows. Measurements: LT-101 and, in configuration B, DPT-101. In
configuration A the water cut is held at the last well test, so the interface is
open-loop except for an occasional sight-glass reading.
"""
import math

import numpy as np

from .. import physics as ph

LT_R = 0.01 ** 2
DP_R = 30.0 ** 2
SG_R = 0.05 ** 2


class SeparatorEKF:
    def __init__(self, p, dp_fitted: bool = True, wc_prior: float = 0.40,
                 q_rw_m3h: float = 0.25, wc_rw: float = 3e-4):
        self.p, self.dp_fitted = p, dp_fitted
        self.wc_prior = wc_prior
        q_wc = wc_rw ** 2 if dp_fitted else 0.0
        self.Q = np.diag([1e-8, 1e-8, q_rw_m3h ** 2, q_wc])
        self.x = None
        self.P = None
        self.rate_hi = 0.0      # m/s, model rate of interface change at the estimate

    # ---- model ---------------------------------------------------------
    def _f(self, x, qo, qw, dt):
        p = self.p
        hl, hi, qin, wc = x
        al = p.length * max(ph.chord_width(hl, p.radius), 0.3)
        ai = p.length * max(ph.chord_width(hi, p.radius), 0.3)
        c = ph.water_in_oil(hi, p)
        dhl = (qin - qo - qw) / 3600.0 / al
        dhi = (wc * qin - qw - c * qo) / 3600.0 / ai
        return np.array([hl + dt * dhl, hi + dt * dhi, qin, wc]), dhi

    def _clip(self):
        x = self.x
        x[0] = min(max(x[0], 0.05), 2.35)
        x[1] = min(max(x[1], 0.02), x[0] - 0.01)
        x[2] = max(x[2], 0.0)
        x[3] = min(max(x[3], 0.0), 0.98)

    # ---- filter --------------------------------------------------------
    def initialise(self, lt: float, qo: float, qw: float, dp: float | None, hi0: float):
        p = self.p
        hi = hi0
        if dp is not None:
            hi = (dp / 9.81 - p.rho_oil * lt) / (p.rho_water - p.rho_oil)
        self.x = np.array([lt, min(max(hi, 0.05), lt - 0.05), qo + qw, self.wc_prior])
        self.P = np.diag([0.01 ** 2, (0.05 if dp is not None else 0.15) ** 2, 10.0 ** 2,
                          (0.05 if self.dp_fitted else 1e-6) ** 2])

    def predict(self, qo: float, qw: float, dt: float):
        x0 = self.x
        fx, self.rate_hi = self._f(x0, qo, qw, dt)
        F = np.empty((4, 4))
        for j in range(4):
            eps = 1e-6 * max(1.0, abs(x0[j]))
            xp = x0.copy()
            xp[j] += eps
            F[:, j] = (self._f(xp, qo, qw, dt)[0] - fx) / eps
        # levels cannot run away on their own; guard the curvature terms near the clips
        F[0, 0] = min(F[0, 0], 1.0)
        F[1, 1] = min(F[1, 1], 1.0)
        self.x = fx
        self.P = F @ self.P @ F.T + self.Q * dt
        # cap the interface variance at a physically meaningful spread
        cap = 0.5 ** 2
        if self.P[1, 1] > cap:
            k = math.sqrt(cap / self.P[1, 1])
            self.P[1, :] *= k
            self.P[:, 1] *= k
        self._clip()

    def _h(self, which):
        p = self.p
        hl, hi = self.x[0], self.x[1]
        if which == "LT-101":
            return hl, np.array([1.0, 0, 0, 0]), LT_R
        if which == "DPT-101":
            g = 9.81
            return (ph.dp_bottom_to_top(hl, hi, p.rho_oil, p.rho_water),
                    np.array([g * p.rho_oil, g * (p.rho_water - p.rho_oil), 0, 0]), DP_R)
        if which == "LG-101":
            return hi, np.array([0, 1.0, 0, 0]), SG_R
        raise KeyError(which)

    def update(self, which: str, z: float, r_scale: float = 1.0):
        """Sequential scalar update. Returns (innovation, innovation variance)."""
        zhat, H, R = self._h(which)
        nu = z - zhat
        S = float(H @ self.P @ H) + R * r_scale
        K = (self.P @ H) / S
        self.x = self.x + K * nu
        I_KH = np.eye(4) - np.outer(K, H)
        self.P = I_KH @ self.P @ I_KH.T + np.outer(K, K) * R * r_scale   # Joseph form
        self._clip()
        return nu, S

    def sigma(self, i: int) -> float:
        return math.sqrt(max(self.P[i, i], 0.0))
