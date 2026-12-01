"""Test harness: runs a scenario through the station and the twin and logs both.

This is the only place that sees plant truth and twin output together, for scoring.
"""
from dataclasses import dataclass, field
import math

import numpy as np

from .scenarios import Scenario
from .twin.engine import SepTwin
from .twin.model import TwinConfig

TRUTH_KEYS = ("h_l", "h_i", "q_in_m3h", "wc", "water_in_oil", "oil_in_water", "blowby",
              "u_water", "foam", "q_water_m3h", "h_w", "h_e", "emul_l")
TWIN_KEYS = ("h_l", "h_i", "h_i_band", "q_in_m3h", "wc", "time_to_limit_min",
             "water_in_oil", "water_in_oil_phys", "water_in_oil_ml", "oil_in_water", "blowby",
             "lt_bias_m", "dp_bias_pa", "foam_suspected", "emulsion_m",
             "carryunder_m3h", "oiw_carryunder", "carryunder_ready")


@dataclass
class RunLog:
    t: np.ndarray
    truth: dict
    twin: dict
    residuals: dict
    confidence_low: np.ndarray
    events: list = field(default_factory=list)      # alarm events (dicts)
    features: list = field(default_factory=list)
    targets: list = field(default_factory=list)


def run(scenario: Scenario, dp_fitted: bool = True, seed: int = 0, ml=None,
        alarms: bool = True, log_every: int = 1, collect_features_every: int = 0,
        sight_glass_period_s: float | None = None, on_step=None) -> RunLog:
    st = scenario.station(dp_fitted=dp_fitted, seed=seed,
                          sight_glass_period_s=sight_glass_period_s if not dp_fitted else None)
    twin = SepTwin(TwinConfig(dp_fitted=dp_fitted), ml=ml)
    if alarms:
        from .twin.alarms import AlarmEngine
        twin.alarms = AlarmEngine(twin)
    n = int(scenario.duration_s)
    tl, tr_log, tw_log, rs_log, low = [], {k: [] for k in TRUTH_KEYS}, {k: [] for k in TWIN_KEYS}, \
        {k: [] for k in ("LT-101", "DPT-101", "gas_consistency", "lt_noise_ratio")}, []
    events, feats, targs = [], [], []
    for k in range(n):
        m = st.step()
        out = twin.step(m)
        tr = st.truth
        if alarms:
            events.extend(twin.alarms.drain_events())
            a110 = twin.alarms.alarms.get("ADV-110")
            if a110 is not None and a110.active and a110.cond:
                st.inst.request_sight_glass(m.t + 900.0)     # operator reads it within 15 min
        if on_step is not None:
            on_step(m, out, tr)
        if collect_features_every and k % collect_features_every == 0 and k > 600:
            feats.append(twin.features(out.h_l, out.h_i, out.q_in_m3h, out.wc,
                                       out.q_oil_m3h, out.q_water_m3h, out.rate_hi_m_per_min / 60))
            targs.append((tr.water_in_oil, tr.oil_in_water))
        if k % log_every == 0:
            tl.append(m.t)
            for key in TRUTH_KEYS:
                tr_log[key].append(getattr(tr, key))
            for key in TWIN_KEYS:
                tw_log[key].append(getattr(out, key))
            for key in rs_log:
                rs_log[key].append(out.residuals[key])
            low.append(out.confidence == "low")
    arr = lambda d: {k: np.asarray(v, dtype=float) for k, v in d.items()}
    return RunLog(np.asarray(tl), arr(tr_log), arr(tw_log), arr(rs_log), np.asarray(low),
                  events, feats, targs)


def interface_errors(log: RunLog, after_s: float = 1800.0) -> tuple[float, float]:
    m = log.t > after_s
    e = log.twin["h_i"][m] - log.truth["h_i"][m]
    return float(np.sqrt(np.mean(e ** 2))), float(np.max(np.abs(e)))


def first_time(t: np.ndarray, cond: np.ndarray) -> float:
    idx = np.flatnonzero(cond)
    return float(t[idx[0]]) if idx.size else math.nan
