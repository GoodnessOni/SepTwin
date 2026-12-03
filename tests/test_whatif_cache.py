"""What-if cache and precompute: same numbers, pause starts the run in the background."""
import os
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from fastapi.testclient import TestClient

from septwin.demo.app import app
from septwin.demo.session import DemoSession, WHATIF_DEFAULTS


def test_cached_and_uncached_whatif_results_are_equal():
    first = DemoSession(scenario="surge", seed=2)
    first.step(120)
    assert first.whatif_precompute_state()["cached"] is False
    uncached = first.whatif(horizon_s=60, choke_frac=0.20, interface_sp=0.45, dt=5)
    assert first.whatif_precompute_state()["cached"] is True
    t0 = time.perf_counter()
    cached = first.whatif(horizon_s=60, choke_frac=0.20, interface_sp=0.45, dt=5)
    elapsed = time.perf_counter() - t0
    assert cached["columns"] == uncached["columns"]
    assert cached["from_t"] == uncached["from_t"]
    assert cached["horizon_s"] == uncached["horizon_s"]
    assert elapsed < 0.25

    other = DemoSession(scenario="surge", seed=2)
    other.step(120)
    again = other.whatif(horizon_s=60, choke_frac=0.20, interface_sp=0.45, dt=5)
    assert again["columns"] == uncached["columns"]

    before = first._plant_fingerprint()
    first.whatif(horizon_s=60, choke_frac=0.20, interface_sp=0.45, dt=5)
    assert first._plant_fingerprint() == before


def test_pause_triggers_whatif_precompute():
    session = DemoSession(scenario="surge", seed=2)
    session.step(120)
    st = session.whatif_precompute_state()
    assert st["cached"] is False
    assert st["inflight"] is False
    session.pause()
    st = session.whatif_precompute_state()
    assert st["inflight"] or st["cached"]
    assert st["key"][0] == session.station.t
    assert st["key"][2] == WHATIF_DEFAULTS["choke_frac"]
    assert session.wait_whatif_precompute(timeout=60)
    assert session.whatif_precompute_state()["cached"] is True
    t0 = time.perf_counter()
    result = session.whatif(
        horizon_s=WHATIF_DEFAULTS["horizon_s"],
        choke_frac=WHATIF_DEFAULTS["choke_frac"],
        interface_sp=WHATIF_DEFAULTS["interface_sp"],
        dt=WHATIF_DEFAULTS["dt"],
    )
    assert time.perf_counter() - t0 < 0.25
    assert result["from_t"] == session.station.t
    assert "do_nothing" in result["columns"]
    assert "choke" in result["columns"]


def test_pause_api_prefetches_and_live_plant_is_unchanged():
    with TestClient(app) as client:
        client.post("/api/session", json={"scenario": "surge", "seed": 2})
        client.post("/api/session/step", json={"seconds": 120})
        before = client.get("/api/state").json()
        pause = client.post("/api/session/pause")
        assert pause.status_code == 200
        pref = client.post("/api/what-if/prefetch", json=WHATIF_DEFAULTS)
        assert pref.status_code == 200
        body = pref.json()
        assert body["ok"] is True
        assert body["cached"] or body["inflight"]
        # Wait until the cache is ready, then the UI request must return the same plant time.
        deadline = time.time() + 60
        cached = False
        while time.time() < deadline:
            st = client.post("/api/what-if/prefetch", json=WHATIF_DEFAULTS).json()
            if st["cached"]:
                cached = True
                break
            time.sleep(0.2)
        assert cached
        t0 = time.perf_counter()
        w = client.post("/api/what-if", json=WHATIF_DEFAULTS)
        assert w.status_code == 200
        assert time.perf_counter() - t0 < 0.5
        after = client.get("/api/state").json()
        assert after["t"] == before["t"]
        assert after["twin"]["h_i"] == before["twin"]["h_i"]
        assert after["meas"]["LT-101"] == before["meas"]["LT-101"]
        assert w.json()["from_t"] == before["t"]


def test_whatif_demo_numbers_at_adv102_time():
    """The spoken demo figures at 01:34:55 must stay unchanged."""
    session = DemoSession(scenario="surge", seed=2)
    need = int(round(5695.0 - session.snapshot()["t"]))
    session.step(need)
    assert session.snapshot()["t_label"] == "01:34:55"
    w = session.whatif(**WHATIF_DEFAULTS)
    dn = w["columns"]["do_nothing"]
    ch = w["columns"]["choke"]
    assert dn["peak_interface_m"] == 1.08
    assert dn["minutes_above_2pct"] == 67.7
    assert ch["peak_interface_m"] == 0.749
    assert ch["minutes_above_2pct"] == 0.0
    assert ch["peak_water_in_oil_pct"] == 0.2
