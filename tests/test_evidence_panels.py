"""Evidence buttons and read-only evidence routes. They must not change the demo session."""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from fastapi.testclient import TestClient

from septwin.demo.app import app


def test_evidence_buttons_are_in_the_page():
    with TestClient(app) as client:
        body = client.get("/").text
        assert 'id="btn-dwsim-evidence"' in body
        assert 'id="btn-opcua-evidence"' in body
        assert "DWSIM evidence" in body
        assert "OPC UA evidence" in body
        assert "Open Platform Communications Unified Architecture (OPC UA)" in body
        assert 'id="dwsim-overlay"' in body
        assert 'id="opcua-overlay"' in body
        assert "\u2014" not in body


def test_evidence_routes_return_200_and_do_not_change_session_state():
    with TestClient(app) as client:
        start = client.post("/api/session", json={"scenario": "surge", "seed": 2})
        assert start.status_code == 200
        stepped = client.post("/api/session/step", json={"seconds": 25})
        assert stepped.status_code == 200
        before = client.get("/api/state").json()
        assert before["t"] >= 25
        assert before["running"] is False
        assert before["scenario"] == "surge"
        assert before["seed"] == 2
        meas = dict(before["meas"])
        twin_hi = before["twin"]["h_i"]

        dw = client.get("/evidence/dwsim")
        assert dw.status_code == 200
        assert "text/html" in dw.headers.get("content-type", "")
        assert "9.0.5" in dw.text
        assert "0.014" in dw.text
        assert "T4" in dw.text
        assert "<table>" in dw.text
        assert "<h2>" in dw.text
        assert "<strong>" in dw.text
        assert "<ul>" in dw.text
        assert "font-size: 18px" in dw.text
        assert "**The interface" not in dw.text
        assert "**Every number" not in dw.text

        opc = client.get("/evidence/opcua")
        assert opc.status_code == 200
        assert "text/html" in opc.headers.get("content-type", "")
        assert "Open Platform Communications Unified Architecture (OPC UA)" in opc.text
        assert "def transfer" in opc.text
        assert "read_packet" in opc.text
        assert "<pre>" in opc.text
        assert "<p>" in opc.text
        assert "white-space: pre-wrap" in opc.text

        addons = client.get("/api/addons")
        assert addons.status_code == 200
        payload = addons.json()
        assert payload["simulated"] is True
        assert "opcua" in payload
        # opcua is null in a fresh plain demo. A prior test may have attached a
        # link to app.state, so we only require a well-formed, read-only payload.
        if payload["opcua"] is not None:
            assert "packets" in payload["opcua"]

        after = client.get("/api/state").json()
        assert after["t"] == before["t"]
        assert after["running"] == before["running"]
        assert after["scenario"] == before["scenario"]
        assert after["seed"] == before["seed"]
        assert after["meas"] == meas
        assert after["twin"]["h_i"] == twin_hi
