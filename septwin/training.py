"""Simulated training and validation sets for the ML layer (no field data)."""
import random

import numpy as np

from . import physics as ph
from .field.faults import DumpValveStuck, DumpValveSluggish, Foaming, slugging
from .field.inflow import InflowStep
from .runner import run
from .scenarios import Scenario
from .twin import ml
from .twin.engine import FEATURE_NAMES
from .twin.model import TwinConfig, twin_vessel

H = 3600.0


def random_scenario(rng: random.Random, i: int) -> Scenario:
    kind = rng.choice(["surge", "surge", "stuck", "sluggish", "foam", "foam_surge", "slug", "quiet"])
    ev, faults = [], []
    t0 = rng.uniform(0.5, 1.5) * H
    if kind in ("surge", "foam_surge", "sluggish"):
        ev.append(InflowStep(t0, rng.uniform(0.5, 1.5) * H, dq_m3h=rng.uniform(15, 70),
                             wc_to=rng.uniform(0.42, 0.68)))
    if kind == "stuck":
        faults.append(DumpValveStuck(t0 - 0.3 * H))
        ev.append(InflowStep(t0, None, wc_to=rng.uniform(0.45, 0.58), ramp_s=rng.uniform(600, 2400)))
    if kind == "sluggish":
        faults.append(DumpValveSluggish(t0 - 0.3 * H, tau_s=rng.uniform(300, 900)))
    if kind in ("foam", "foam_surge"):
        faults.append(Foaming(t0 + rng.uniform(-0.3, 0.3) * H, severity=rng.uniform(0.3, 1.0)))
    if kind == "slug":
        ev.append(slugging(t0, period_s=rng.uniform(600, 1800), dq_m3h=rng.uniform(30, 80)))
    return Scenario(f"train_{i}_{kind}", kind, 3.5 * H, events=ev, faults=faults,
                    base_q_m3h=rng.uniform(85, 110), base_wc=rng.uniform(0.32, 0.45))


def dataset(n: int, seed: int, every: int = 10):
    rng = random.Random(seed)
    X, Y = [], []
    for i in range(n):
        log = run(random_scenario(rng, i), seed=seed * 1000 + i, alarms=False,
                  log_every=3600, collect_features_every=every)
        X.extend(log.features)
        Y.extend(log.targets)
    return np.asarray(X, float), np.asarray(Y, float)


def train_and_validate(n_train: int = 40, n_val: int = 12, seed: int = 1) -> ml.CarryModel:
    Xtr, Ytr = dataset(n_train, seed)
    Xva, Yva = dataset(n_val, seed + 100)
    regs = ml.fit(Xtr, Ytr, seed)
    model = ml.CarryModel(regs, {})
    pred = model.predict_many(Xva)
    p = twin_vessel(TwinConfig())
    hi = Xva[:, FEATURE_NAMES.index("h_i_est")]
    phys = {"water_in_oil": np.array([ph.water_in_oil(h, p) for h in hi]),
            "oil_in_water": np.array([ph.oil_in_water(h, p) for h in hi])}
    meta = {"trained_on": "simulated data only", "n_train_runs": n_train, "n_val_runs": n_val,
            "n_train_samples": int(len(Xtr)), "n_val_samples": int(len(Xva)),
            "features": FEATURE_NAMES, "validation": {}}
    selected = {}
    for j, name in enumerate(("water_in_oil", "oil_in_water")):
        y = Yva[:, j]
        mae_ml = float(np.mean(np.abs(pred[name] - y)))
        mae_ph = float(np.mean(np.abs(phys[name] - y)))
        lim = y > 0.02
        cls = lambda e: float(np.mean((e > 0.02) == lim))
        meta["validation"][name] = {
            "mae_ml_pct_points": 100 * mae_ml, "mae_physics_pct_points": 100 * mae_ph,
            "above_2pct_agreement_ml": cls(pred[name]), "above_2pct_agreement_physics": cls(phys[name]),
            "val_samples_above_2pct": int(lim.sum())}
        selected[name] = mae_ml < mae_ph
    meta["selected"] = selected
    model.selected, model.meta = selected, meta
    return model
