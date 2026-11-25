"""Data-driven layer: gradient-boosted regressors trained only on simulated data.

They map twin estimates and residual features to the carry-over index (water in
oil) and the carry-under index (oil in water). Each is used only if it beat the
physics correlation on held-out simulated validation runs.
"""
import json
import math
from pathlib import Path

import numpy as np

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
MODEL_FILE = MODEL_DIR / "carryover_hgb.joblib"
META_FILE = MODEL_DIR / "carryover_meta.json"
FLOOR = 1e-4


class CarryModel:
    def __init__(self, regressors: dict, selected: dict, meta: dict | None = None):
        self.regressors = regressors      # {"water_in_oil": est, "oil_in_water": est}
        self.selected = selected          # {"water_in_oil": True/False, ...}
        self.meta = meta or {}

    def use_for(self, name: str) -> bool:
        return bool(self.selected.get(name))

    def predict(self, features) -> tuple:
        X = np.asarray(features, dtype=float).reshape(1, -1)
        out = []
        for name in ("water_in_oil", "oil_in_water"):
            reg = self.regressors.get(name)
            out.append(None if reg is None else float(min(10 ** reg.predict(X)[0], 0.9)))
        return tuple(out)

    def predict_many(self, X) -> dict:
        X = np.asarray(X, dtype=float)
        return {n: np.minimum(10 ** r.predict(X), 0.9) for n, r in self.regressors.items()}


def fit(X, Y, seed: int = 0) -> dict:
    from sklearn.ensemble import HistGradientBoostingRegressor
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    regs = {}
    for j, name in enumerate(("water_in_oil", "oil_in_water")):
        reg = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.08, max_leaf_nodes=31,
                                            l2_regularization=1e-3, random_state=seed)
        reg.fit(X, np.log10(np.maximum(Y[:, j], FLOOR)))
        regs[name] = reg
    return regs


def save(model: CarryModel):
    import joblib
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump({"regressors": model.regressors, "selected": model.selected}, MODEL_FILE)
    META_FILE.write_text(json.dumps(model.meta, indent=2))


def load() -> CarryModel | None:
    if not MODEL_FILE.exists():
        return None
    import joblib
    from threadpoolctl import threadpool_limits
    threadpool_limits(1)    # single-row predictions: extra threads only add overhead
    d = joblib.load(MODEL_FILE)
    meta = json.loads(META_FILE.read_text()) if META_FILE.exists() else {}
    return CarryModel(d["regressors"], d["selected"], meta)
