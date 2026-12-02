"""Step 5: local demo API (screens, advisory actions, what-if fork). All results simulated."""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import pytest
from fastapi.testclient import TestClient

from septwin.demo.app import app
from septwin.demo.session import SCENARIOS


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_index_is_offline_html(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.text
    assert "SepTwin" in body
    assert "cdn." not in body.lower()
    assert "unpkg" not in body.lower()
    assert "jsdelivr" not in body.lower()
    assert "\u2014" not in body
    assert "Acknowledge" in body


def test_scenario_catalogue(client):
    r = client.get("/api/scenarios")
    assert r.status_code == 200
    ids = [s["id"] for s in r.json()["scenarios"]]
    for name in ("quiet", "surge", "stuck_dump_valve", "foaming", "level_drift",
                 "dp_drift", "slugging", "outage", "trust_drift"):
        assert name in ids
    assert r.json()["speeds"] == [1, 10, 60]


def test_scenario_start(client):
    r = client.post("/api/session", json={"scenario": "surge", "seed": 2})
    assert r.status_code == 200
    s = r.json()
    assert s["ready"] and s["simulated"]
    assert s["scenario"] == "surge"
    assert s["scenario_title"] == SCENARIOS["surge"]
    assert s["seed"] == 2
    assert s["config"] == "B"
    assert s["running"] is False
    assert s["t"] < 5
    assert "DPT-101" in s["meas"]
    assert "LT-101" in s["meas"]
    assert s["twin"]["interface_available"] is True
    bad = client.post("/api/session", json={"scenario": "not-a-scenario", "seed": 0})
    assert bad.status_code == 400


def test_alarm_ack_does_not_write_to_the_plant(client):
    client.post("/api/session", json={"scenario": "surge", "seed": 2})
    found = None
    for _ in range(90):
        s = client.post("/api/session/step", json={"seconds": 100}).json()
        if any(a["id"] == "ADV-102" for a in s["alarms"]):
            found = s
            break
    assert found is not None, "ADV-102 should fire on the inflow surge"
    a = next(a for a in found["alarms"] if a["id"] == "ADV-102")
    assert a["state"] == "UNACK"
    assert a["priority"] == "high"
    t, lic, pic = found["t"], found["meas"]["LIC-101.OP"], found["meas"]["PIC-101.OP"]
    fto, ftw = found["meas"]["FT-101O"], found["meas"]["FT-101W"]
    r = client.post("/api/alarms/ADV-102/acknowledge")
    assert r.status_code == 200
    s2 = r.json()
    a2 = next(a for a in s2["alarms"] if a["id"] == "ADV-102")
    assert a2["state"] == "ACKED"
    # the plant did not move and the loops were not written
    assert s2["t"] == t
    assert s2["meas"]["LIC-101.OP"] == lic
    assert s2["meas"]["PIC-101.OP"] == pic
    assert s2["meas"]["FT-101O"] == fto
    assert s2["meas"]["FT-101W"] == ftw


def test_whatif_fork_is_read_only(client):
    client.post("/api/session", json={"scenario": "surge", "seed": 2})
    client.post("/api/session/step", json={"seconds": 120})
    before = client.get("/api/state").json()
    r = client.post("/api/what-if", json={
        "horizon_s": 60, "choke_frac": 0.20, "interface_sp": 0.45, "dt": 5
    })
    assert r.status_code == 200
    w = r.json()
    assert w["simulated"] is True
    for key in ("do_nothing", "choke", "lower_sp"):
        col = w["columns"][key]
        assert "peak_interface_m" in col
        assert "minutes_above_2pct" in col
        assert "minutes_dump_at_limit" in col
    after = client.get("/api/state").json()
    assert after["t"] == before["t"]
    assert after["meas"]["LIC-101.OP"] == before["meas"]["LIC-101.OP"]
    assert after["meas"]["PIC-101.OP"] == before["meas"]["PIC-101.OP"]
    assert after["meas"]["LT-101"] == before["meas"]["LT-101"]
    assert after["twin"]["h_i"] == before["twin"]["h_i"]
    assert "do not write" in w["note"]


def test_hold_and_speed(client):
    client.post("/api/session", json={"scenario": "quiet", "seed": 0})
    r = client.post("/api/session/speed", json={"speed": 10})
    assert r.status_code == 200 and r.json()["speed"] == 10
    assert client.post("/api/session/speed", json={"speed": 7}).status_code == 400
    client.post("/api/session", json={"scenario": "surge", "seed": 2})
    s = None
    for _ in range(90):
        s = client.post("/api/session/step", json={"seconds": 100}).json()
        if any(a["id"] == "ADV-103" for a in s["alarms"]):
            break
    assert s and any(a["id"] == "ADV-103" for a in s["alarms"])
    t = s["t"]
    r = client.post("/api/alarms/ADV-103/hold", json={"minutes": 30})
    assert r.status_code == 200
    assert r.json()["t"] == t
    assert all(a["id"] != "ADV-103" for a in r.json()["alarms"])


def test_diagnostics_page_lists_all_ten_advisories(client):
    """Diagnostics must name the current advisory set, not the old six."""
    from septwin.twin.alarms import RATIONALISATION

    ids = list(RATIONALISATION)
    assert ids == [f"ADV-{n}" for n in range(101, 111)]
    model_based = [k for k, d in RATIONALISATION.items() if d.model_based]
    assert model_based == ["ADV-101", "ADV-102", "ADV-108", "ADV-109"]

    body = client.get("/").text
    assert 'id="screen-diagnostics"' in body
    assert "ADV-101 to ADV-110" in body
    assert "ADV-101 to ADV-106" not in body
    assert "ADV-101, ADV-102, ADV-108, ADV-109" in body
    assert "raises ADV-106" in body
    assert "LIC-102.OP" in body
    assert "Interface-loop output" in body

