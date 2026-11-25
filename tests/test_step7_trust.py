"""Step 7: trust-drift, stale-data outage, and ML fallback to physics. All results simulated."""
import math
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
import pytest
from fastapi.testclient import TestClient

from septwin import scenarios as sc
from septwin.demo.app import app
from septwin.demo.session import DemoSession, SCENARIOS
from septwin.field.faults import SensorDrift
from septwin.runner import first_time, run
from septwin.twin import ml

H = 3600.0
MODEL = ml.load()


def raises(log, aid=None):
    return [e for e in log.events if e["event"] == "raise" and (aid is None or e["id"] == aid)]


def test_sensor_drift_can_end():
    d = SensorDrift("DPT-101", 10.0, bias=700.0, duration_s=20.0)
    assert d.offset(9.0) == 0.0
    assert d.offset(15.0) == 700.0
    assert d.offset(30.0) == 0.0


@pytest.fixture(scope="module")
def trust_log():
    return run(sc.trust_drift(), seed=2, ml=MODEL, log_every=10)


def test_trust_drift_false_advisories_then_a_real_upset(trust_log):
    log = trust_log
    t2 = first_time(log.t, log.truth["water_in_oil"] > 0.02)
    assert not math.isnan(t2)
    # the three short spikes must not drive water in oil through 2%
    pre = log.t < 2.5 * H
    assert np.max(log.truth["water_in_oil"][pre]) < 0.02
    false_105 = [e for e in raises(log, "ADV-105") if e["t"] < 2.5 * H]
    assert len(false_105) >= 2, [e["t"] / H for e in false_105]
    # after the spikes, confidence is honest (normal) before the real surge
    window = (log.t > 2.2 * H) & (log.t < 2.5 * H)
    assert window.any() and not log.confidence_low[window].any()
    # the real surge is still explained: ADV-102 before the 2% limit
    r102 = [e for e in raises(log, "ADV-102") if e["t"] >= 2.5 * H]
    assert len(r102) == 1
    lead = (t2 - r102[0]["t"]) / 60.0
    assert lead >= 10.0, lead
    assert "dump valve at full capacity" in r102[0]["text"] or "inlet water cut" in r102[0]["text"]


def test_operator_can_dismiss_a_false_advisory_and_the_real_one_still_fires():
    sess = DemoSession()
    sess.reset("trust_drift", seed=2)
    dismissed = None
    real = None
    # step in 30 s chunks; dismiss the first ADV-105
    while sess.meas.t < 6.5 * H:
        snap = sess.step(30)
        if dismissed is None:
            for a in snap["alarms"]:
                if a["id"] == "ADV-105" and a["state"] == "UNACK" and snap["t"] < 2.5 * H:
                    after = sess.dismiss("ADV-105")
                    assert after["t"] == snap["t"]
                    assert all(x["id"] != "ADV-105" for x in after["alarms"])
                    dismissed = snap["t"]
                    break
        if snap["t"] >= 2.5 * H and any(a["id"] == "ADV-102" for a in snap["alarms"]):
            real = next(a for a in snap["alarms"] if a["id"] == "ADV-102")
            break
    assert dismissed is not None, "expected a false ADV-105 to dismiss"
    assert real is not None, "ADV-102 should still fire on the later surge"
    assert real["priority"] == "high"
    assert real["cause"] and real["action"]
    sess.stop_clock()


def test_outage_marks_stale_data_and_withholds_firm_alarms():
    log = run(sc.outage(), seed=1, ml=MODEL, log_every=1)
    t0 = 1.0 * H
    during = (log.t >= t0 + 15) & (log.t < t0 + 1200 - 5)
    after = log.t > t0 + 1200 + 60
    assert during.any() and log.confidence_low[during].all()
    assert after.any() and not log.confidence_low[after].any()
    # only the low-confidence advisory is raised; no confident interface/carry-over alarm
    ids = {e["id"] for e in raises(log)}
    assert ids == {"ADV-106"}
    r = raises(log, "ADV-106")[0]
    assert "not updating" in r["text"]
    # during the freeze, published tags are old relative to plant time (stale, not live)
    sess = DemoSession()
    sess.reset("outage", seed=1)
    sess.step(int(t0 + 30))
    snap = sess.snapshot()
    assert snap["twin"]["confidence"] == "low"
    assert snap["twin"]["ml_status"] == "degraded"
    assert snap["twin"]["soft_sensor_source"] == "physics"
    stale = [tag for tag, st in snap["tag_status"].items() if st == "stale"]
    assert "LT-101" in stale and "FT-101O" in stale
    assert snap["ages"]["LT-101"] >= 20
    # ADV-101 / ADV-102 are not shown as confident live alarms
    shown = {a["id"] for a in snap["alarms"]}
    assert "ADV-101" not in shown and "ADV-102" not in shown
    assert "ADV-106" in shown
    sess.stop_clock()


def test_outage_is_visible_on_the_existing_demo_api():
    with TestClient(app) as client:
        r = client.post("/api/session", json={"scenario": "outage", "seed": 1})
        assert r.status_code == 200
        s = client.post("/api/session/step", json={"seconds": int(1.0 * H + 20)}).json()
        assert s["scenario"] == "outage"
        assert s["twin"]["confidence"] == "low"
        assert s["ages"]["LT-101"] >= 10
        assert s["tag_status"]["LT-101"] == "stale"
        assert any(a["id"] == "ADV-106" for a in s["alarms"])


def test_ml_falls_back_to_physics_when_confidence_is_low():
    # foaming marks low confidence; the selected index must be the physics correlation
    log = run(sc.foaming(), seed=0, ml=MODEL, log_every=10)
    low = log.confidence_low
    assert low.any()
    # once low, water_in_oil equals the physics value (ML is still logged)
    m = low & np.isfinite(log.twin["water_in_oil_phys"])
    assert m.any()
    np.testing.assert_allclose(log.twin["water_in_oil"][m], log.twin["water_in_oil_phys"][m], atol=1e-12)
    # before low confidence, ML is used when selected
    if MODEL.use_for("water_in_oil"):
        early = (log.t > 600) & (~low) & np.isfinite(log.twin["water_in_oil_ml"])
        if early.any():
            np.testing.assert_allclose(log.twin["water_in_oil"][early],
                                       log.twin["water_in_oil_ml"][early], atol=1e-12)


def test_demo_catalogue_includes_trust_and_outage_cases():
    for name in ("outage", "trust_drift", "dp_drift", "level_drift"):
        assert name in SCENARIOS
    sess = DemoSession()
    sess.reset("trust_drift", 2)
    assert sess.scenario == "trust_drift"
    assert sess.snapshot()["scenario_title"] == SCENARIOS["trust_drift"]
    sess.reset("dp_drift", 2)
    assert sess.snapshot()["scenario"] == "dp_drift"
    sess.stop_clock()


def test_dp_drift_detection_gap_is_still_present():
    """DP drift moves residuals but stays below the health limit (planned: slow-loop check)."""
    quiet = run(sc.quiet(2), seed=2, ml=MODEL, log_every=10, alarms=False)
    qmax = max(np.abs(quiet.residuals["LT-101"]).max(), np.abs(quiet.residuals["DPT-101"]).max())
    dp = run(sc.dp_drift(), seed=2, ml=MODEL, log_every=10)
    post = dp.t > 2.0 * H
    moved = max(np.abs(dp.residuals["LT-101"][post]).max(), np.abs(dp.residuals["DPT-101"][post]).max())
    assert moved > 3 * qmax
    # the known gap: model health does not trip, so this stays planned
    assert not dp.confidence_low[post].any()
