"""Step 3: EKF, residual detection and the ML layer (all results simulated)."""
import ast
import copy
from pathlib import Path

import numpy as np
import pytest

from septwin import scenarios as sc
from septwin.runner import run, interface_errors
from septwin.twin import ml
from septwin.twin.engine import SepTwin
from septwin.twin.model import TwinConfig

H = 3600.0
TWIN_DIR = Path(__file__).resolve().parents[1] / "septwin" / "twin"
FORBIDDEN = ("field", "scenarios", "runner", "training")


def test_twin_never_imports_plant_truth():
    for f in TWIN_DIR.glob("*.py"):
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
                if node.level > 0 and not node.module:        # from .. import x
                    names += [a.name for a in node.names]
                if node.level == 0 and not (node.module or "").startswith("septwin"):
                    continue
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names if a.name.startswith("septwin")]
            for n in names:
                assert not any(part in FORBIDDEN for part in n.split(".")), f"{f.name} imports {n}"


def test_twin_is_read_only_on_measurements():
    st = sc.quiet(1).station(seed=1)
    twin = SepTwin()
    for _ in range(120):
        m = st.step()
        before = copy.deepcopy((m.values, m.stamps, m.quality))
        twin.step(m)
        assert (m.values, m.stamps, m.quality) == before
    assert not hasattr(twin, "station") and not hasattr(twin, "plant")


@pytest.fixture(scope="module")
def surge_logs():
    return [run(sc.surge(), seed=s, alarms=False) for s in (0, 1, 2)]


def test_config_b_tracks_the_surge_interface(surge_logs):
    for log in surge_logs:
        rms, mx = interface_errors(log)
        assert rms <= 0.08          # proposal target T1
        assert mx <= 0.15


def test_config_b_tracks_surge_inflow_and_water_cut(surge_logs):
    log = surge_logs[0]
    i = np.searchsorted(log.t, 1.5 * H + 900)          # 15 min into the surge
    assert abs(log.twin["q_in_m3h"][i] - log.truth["q_in_m3h"][i]) < 10.0
    assert log.twin["wc"][i] > 0.52
    j = np.searchsorted(log.t, 5.5 * H)                # recovered
    assert abs(log.twin["q_in_m3h"][j] - log.truth["q_in_m3h"][j]) < 8.0
    # uncertainty band covers the truth most of the time
    m = log.t > 1800
    inside = np.abs(log.twin["h_i"][m] - log.truth["h_i"][m]) <= log.twin["h_i_band"][m]
    assert inside.mean() > 0.9


def test_surge_does_not_make_the_twin_doubt_itself(surge_logs):
    assert not any(log.confidence_low.any() for log in surge_logs)


def test_config_a_cannot_track_interface_and_says_so():
    log = run(sc.surge(), dp_fitted=False, seed=0, alarms=False, sight_glass_period_s=4 * H)
    rms, _ = interface_errors(log)
    assert rms > 0.2                                    # documented finding, as in the proposal
    st = sc.surge().station(dp_fitted=False)
    out = SepTwin(TwinConfig(dp_fitted=False)).step(st.step())
    assert out.interface_available is False


def _quiet_residual_max(seconds=4 * H):
    log = run(sc.quiet(seconds / H), seed=2, alarms=False, log_every=10)
    m = log.t > 1800
    return {k: np.abs(log.residuals[k][m]).max() for k in ("LT-101", "DPT-101")}, log


def test_sensor_drift_is_flagged_and_dp_drift_partly_absorbed():
    """Since 1 Dec 2026 the EKF carries LT-101 and DPT-101 bias states. The LT-101 bias
    only learns around foam changes (a free LT bias was not robust to a GOR error),
    so a slow LT-101 drift is caught by the residual check and marked low confidence."""
    q, qlog = _quiet_residual_max()
    assert not qlog.confidence_low.any()
    assert np.abs(qlog.twin["lt_bias_m"][qlog.t > 1800]).max() < 0.05
    lt = run(sc.level_drift(), seed=2, alarms=False, log_every=10)
    assert lt.confidence_low[lt.t > 3.0 * H].any()
    dp = run(sc.dp_drift(), seed=2, alarms=False, log_every=10)
    post = dp.t > 1.0 * H
    err = np.sqrt(np.mean((dp.twin["h_i"][post] - dp.truth["h_i"][post]) ** 2))
    assert err < 0.33            # about 0.33 m before the bias states; still not solved


def test_foaming_keeps_interface_estimate_and_outage_marks_low_confidence():
    fo = run(sc.foaming(), seed=3, alarms=False, log_every=10)
    post = fo.t > 1.5 * H
    assert np.sqrt(np.mean((fo.twin["h_i"][post] - fo.truth["h_i"][post]) ** 2)) < 0.15   # about 0.52 m before
    assert fo.twin["lt_bias_m"][post].mean() > 0.10        # LT-101 reads high in foam
    out = run(sc.outage(), seed=3, alarms=False)
    t_low = out.t[out.confidence_low]
    assert t_low[0] - 1.0 * H <= 10
    assert not out.confidence_low[out.t > 1.0 * H + 1200 + 60].any()   # recovers after data return


def test_ml_layer_trained_on_simulated_data_and_selected_honestly():
    model = ml.load()
    if model is None:
        pytest.skip("run scripts/train_ml.py first")
    meta = model.meta
    assert meta["trained_on"] == "simulated data only"
    for name, v in meta["validation"].items():
        assert model.use_for(name) == (v["mae_ml_pct_points"] < v["mae_physics_pct_points"])
    log = run(sc.surge(), seed=4, ml=model, alarms=False, log_every=10)
    m = (log.t > 1.6 * H) & (log.t < 3.2 * H)
    err = np.abs(log.twin["water_in_oil"][m] - log.truth["water_in_oil"][m]).mean()
    err_phys = np.abs(log.twin["water_in_oil_phys"][m] - log.truth["water_in_oil"][m]).mean()
    assert err < 0.03
    if model.use_for("water_in_oil"):
        assert err <= err_phys * 1.1
