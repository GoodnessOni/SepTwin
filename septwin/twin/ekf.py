"""Extended Kalman filter for the separator.

Base state x = [h_L (m), h_I (m), Q_in (m3/h), WC (-)]. Inputs: measured oil-line
and water-line flows. Measurements: LT-101 and, in configuration B, DPT-101. In
configuration A the water cut is held at the last well test, so the interface is
open-loop except for an occasional sight-glass reading.

Optional trust extensions (configuration B, added 1 Dec 2026, simulated tests only):
  * b_LT (m): a bias state on LT-101. Foam on top of the liquid and a drifting
    level transmitter both make LT-101 read high while the liquid itself has not
    moved. Its random walk is opened up when LT-101 becomes jittery (foam sign).
  * b_DP (Pa): a slow bias state on DPT-101 (zero drift of the transmitter).
  * FT-101G as a measurement of GOR * Q_in * (1 - WC). This ties the inflow and
    the water cut to the gas meter, which is what lets the filter tell a real
    level or interface change from a transmitter offset. The GOR is uncertain in
    a real field, so the gas meter is given a wide 1-sigma error (gas_rel_sigma).
  * k_g (-): a slow relative error on the assumed GOR (gas_scale). Without it a
    5% GOR error alone walked the interface 0.4 m off in simulation. It is learned
    only while LT-101 looks clean and is held while foam is suspected.
"""
import math

import numpy as np

from .. import physics as ph

LT_R = 0.01 ** 2
DP_R = 30.0 ** 2
SG_R = 0.05 ** 2


class SeparatorEKF:
    def __init__(self, p, dp_fitted: bool = True, wc_prior: float = 0.40,
                 q_rw_m3h: float = 0.25, wc_rw: float = 3e-4,
                 lt_bias: bool = False, dp_bias: bool = False, gas_meas: bool = False,
                 gas_rel_sigma: float = 0.05, lt_bias_rw: float = 2e-5,
                 lt_bias_rw_foam: float = 2e-3, dp_bias_rw: float = 0.02,
                 gas_scale: bool = False, gas_scale_rw: float = 2e-5,
                 gas_scale_sigma0: float = 0.10):
        self.p, self.dp_fitted = p, dp_fitted
        self.wc_prior = wc_prior
        self.lt_bias = lt_bias and dp_fitted
        self.dp_bias = dp_bias and dp_fitted
        self.gas_meas = gas_meas and dp_fitted
        self.gas_rel_sigma = gas_rel_sigma
        self.lt_bias_rw, self.lt_bias_rw_foam = lt_bias_rw, lt_bias_rw_foam
        q_wc = wc_rw ** 2 if dp_fitted else 0.0
        self.gas_scale = gas_scale and self.gas_meas
        self.gas_scale_sigma0 = gas_scale_sigma0
        self.n = 7
        self.Q = np.diag([1e-8, 1e-8, q_rw_m3h ** 2, q_wc,
                          lt_bias_rw ** 2 if self.lt_bias else 0.0,
                          dp_bias_rw ** 2 if self.dp_bias else 0.0,
                          gas_scale_rw ** 2 if self.gas_scale else 0.0])
        self.x = None
        self.P = None
        self.rate_hi = 0.0      # m/s, model rate of interface change at the estimate
        self.foam_suspected = False   # True during a bias learning window
        self.hold_lt_bias = False     # True while foam persists after the window

    # ---- model ---------------------------------------------------------
    def _f(self, x, qo, qw, dt):
        p = self.p
        hl, hi, qin, wc = x[:4]
        al = p.length * max(ph.chord_width(hl, p.radius), 0.3)
        ai = p.length * max(ph.chord_width(hi, p.radius), 0.3)
        c = ph.water_in_oil(hi, p)
        dhl = (qin - qo - qw) / 3600.0 / al
        dhi = (wc * qin - qw - c * qo) / 3600.0 / ai
        out = x.copy()
        out[0] = hl + dt * dhl
        out[1] = hi + dt * dhi
        return out, dhi

    def _clip(self):
        x = self.x
        x[0] = min(max(x[0], 0.05), 2.35)
        x[1] = min(max(x[1], 0.02), x[0] - 0.01)
        x[2] = max(x[2], 0.0)
        x[3] = min(max(x[3], 0.0), 0.98)
        x[4] = min(max(x[4], -0.6), 0.6)
        x[6] = min(max(x[6], -0.5), 0.5)

    # ---- filter --------------------------------------------------------
    def initialise(self, lt: float, qo: float, qw: float, dp: float | None, hi0: float):
        p = self.p
        hi = hi0
        if dp is not None:
            hi = (dp / 9.81 - p.rho_oil * lt) / (p.rho_water - p.rho_oil)
        self.x = np.array([lt, min(max(hi, 0.05), lt - 0.05), qo + qw, self.wc_prior, 0.0, 0.0, 0.0])
        self.P = np.diag([0.01 ** 2, (0.05 if dp is not None else 0.15) ** 2, 10.0 ** 2,
                          (0.05 if self.dp_fitted else 1e-6) ** 2,
                          (0.01 if self.lt_bias else 0.0) ** 2,
                          (20.0 if self.dp_bias else 0.0) ** 2,
                          (self.gas_scale_sigma0 if self.gas_scale else 0.0) ** 2])

    def predict(self, qo: float, qw: float, dt: float):
        x0 = self.x
        fx, self.rate_hi = self._f(x0, qo, qw, dt)
        F = np.eye(self.n)
        for j in range(4):
            eps = 1e-6 * max(1.0, abs(x0[j]))
            xp = x0.copy()
            xp[j] += eps
            F[:, j] = (self._f(xp, qo, qw, dt)[0] - fx) / eps
        # levels cannot run away on their own; guard the curvature terms near the clips
        F[0, 0] = min(F[0, 0], 1.0)
        F[1, 1] = min(F[1, 1], 1.0)
        Q = self.Q.copy()
        if self.lt_bias and self.foam_suspected:
            Q[4, 4] = self.lt_bias_rw_foam ** 2
        elif self.lt_bias and self.hold_lt_bias:
            Q[4, 4] = 0.0
        if self.gas_scale and (self.foam_suspected or self.hold_lt_bias):
            Q[6, 6] = 0.0
        self.x = fx
        self.P = F @ self.P @ F.T + Q * dt
        # cap the interface variance at a physically meaningful spread
        cap = 0.5 ** 2
        if self.P[1, 1] > cap:
            k = math.sqrt(cap / self.P[1, 1])
            self.P[1, :] *= k
            self.P[:, 1] *= k
        self._clip()

    def _h(self, which, aux=None):
        p = self.p
        hl, hi, qin, wc = self.x[:4]
        H = np.zeros(self.n)
        if which == "LT-101":
            H[0] = 1.0
            if self.lt_bias:
                H[4] = 1.0
            return hl + self.x[4], H, LT_R
        if which == "DPT-101":
            g = 9.81
            H[0], H[1] = g * p.rho_oil, g * (p.rho_water - p.rho_oil)
            if self.dp_bias:
                H[5] = 1.0
            return ph.dp_bottom_to_top(hl, hi, p.rho_oil, p.rho_water) + self.x[5], H, DP_R
        if which == "FT-101G":
            k = 1.0 + self.x[6]
            gor = p.gor_sm3_per_m3
            zhat = k * gor * qin * (1.0 - wc)
            H[2], H[3] = k * gor * (1.0 - wc), -k * gor * qin
            if self.gas_scale:
                H[6] = gor * qin * (1.0 - wc)
            return zhat, H, (self.gas_rel_sigma * max(zhat, 1.0)) ** 2
        if which == "LG-101":
            H[1] = 1.0
            return hi, H, SG_R
        raise KeyError(which)

    def update(self, which: str, z: float, r_scale: float = 1.0):
        """Sequential scalar update. Returns (innovation, innovation variance)."""
        zhat, H, R = self._h(which)
        nu = z - zhat
        S = float(H @ self.P @ H) + R * r_scale
        K = (self.P @ H) / S
        self.x = self.x + K * nu
        I_KH = np.eye(self.n) - np.outer(K, H)
        self.P = I_KH @ self.P @ I_KH.T + np.outer(K, K) * R * r_scale   # Joseph form
        self._clip()
        return nu, S

    def freeze_lt_bias(self, sigma_m: float = 0.002):
        """End of a learning window: keep the learned LT-101 bias, drop its spread.

        While the bias is held, LT-101 and DPT-101 pin the level and the interface
        again; without this the unobservable split between level and bias lets small
        model errors walk the interface away over hours.
        """
        if not self.lt_bias:
            return
        self.P[4, :] = 0.0
        self.P[:, 4] = 0.0
        self.P[4, 4] = sigma_m ** 2

    def freeze_gas_scale(self):
        """Foam starts: keep the learned GOR correction and cut its links to the
        other states so the foam transient cannot be explained as a GOR change."""
        if not self.gas_scale:
            return
        v = self.P[6, 6]
        self.P[6, :] = 0.0
        self.P[:, 6] = 0.0
        self.P[6, 6] = v

    def reopen_gas_scale(self, sigma: float = 0.2):
        """A real gas-oil ratio change was detected (gas moved, liquid flows did not): let the
        GOR correction absorb it instead of the inflow or water-cut states."""
        if not self.gas_scale or self.P is None:
            return
        self.P[6, :] = 0.0
        self.P[:, 6] = 0.0
        self.P[6, 6] = sigma ** 2

    def sigma(self, i: int) -> float:
        return math.sqrt(max(self.P[i, i], 0.0))
