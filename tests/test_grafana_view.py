"""Grafana view button: status, non-blocking start, saved picture, optional sink.

These tests do not start a real Grafana or InfluxDB process.
"""
import os
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import pytest
from fastapi.testclient import TestClient

from septwin.demo.app import app
from septwin.demo.session import DemoSession, set_timeseries_sink

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
    set_timeseries_sink(None)


def test_grafana_button_and_saved_label_in_page(client):
    body = client.get("/").text
    assert 'id="btn-grafana"' in body
    assert "Grafana view" in body
    assert "Saved Grafana view (not live)" in body
    assert "Starting Grafana..." in body
    assert "Grafana dashboard is ready" in body


def test_saved_view_is_the_repo_png(client):
    expected = ROOT / "results" / "grafana_dashboard.png"
    assert expected.is_file()
    r = client.get("/api/grafana/saved-view")
    assert r.status_code == 200
    assert "image/png" in r.headers["content-type"]
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert r.content == expected.read_bytes()


def test_grafana_status_and_start_return_quickly(client, monkeypatch):
    import septwin.addons.grafana.control as ctl
    monkeypatch.setattr(ctl, "GRAFANA_BASE", "http://127.0.0.1:1")
    monkeypatch.setattr(ctl, "INFLUX_URL", "http://127.0.0.1:1")
    monkeypatch.setattr(ctl, "find_influxd", lambda: None)
    monkeypatch.setattr(ctl, "find_grafana", lambda: None)
    ctl._phase = "idle"
    ctl._error = None
    ctl._started_mono = None
    t0 = time.monotonic()
    s = client.get("/api/grafana/status").json()
    assert s["simulated"] is True
    assert s["grafana_healthy"] is False
    assert s["saved_view"] == "/api/grafana/saved-view"
    assert "dashboard_url" in s
    r = client.post("/api/grafana/start")
    elapsed = time.monotonic() - t0
    assert r.status_code == 200
    body = r.json()
    assert body["phase"] in ("unavailable", "failed", "starting")
    assert elapsed < 5.0


def test_timeseries_hook_failure_does_not_break_the_demo():
    class Boom:
        def new_run(self, *a, **k):
            raise RuntimeError("sink down")

        def due(self, t):
            raise RuntimeError("sink down")

        def record(self, *a, **k):
            raise RuntimeError("sink down")

    set_timeseries_sink(Boom())
    try:
        s = DemoSession()
        s.reset("surge", 2)
        out = s.step(5)
        assert out["t"] >= 5
        assert "LT-101" in out["meas"]
    finally:
        set_timeseries_sink(None)


def test_plain_demo_sink_writes_once_influx_is_up():
    """The Grafana hook on DemoSession copies points into InfluxDB without changing results."""
    import threading
    import urllib.parse
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from septwin.addons.grafana.influx_sink import InfluxSink

    log = []

    class Fake(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(204 if self.path.startswith("/ping") else 200)
            self.end_headers()

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n).decode()
            u = urllib.parse.urlparse(self.path)
            log.append((u.path, body))
            self.send_response(204 if u.path == "/write" else 200)
            self.end_headers()
            if u.path != "/write":
                self.wfile.write(b'{"results":[{"statement_id":0}]}')

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    sink = InfluxSink(url=url, db="septwin")
    set_timeseries_sink(sink)
    try:
        hooked = DemoSession(scenario="surge", seed=2)
        hooked.step(30)
        sink.flush(5)
        set_timeseries_sink(None)
        plain = DemoSession(scenario="surge", seed=2)
        plain.step(30)
        assert hooked.snapshot()["t"] == plain.snapshot()["t"]
        assert hooked.snapshot()["twin"]["h_i"] == plain.snapshot()["twin"]["h_i"]
        paths = [p for p, _ in log]
        assert "/write" in paths
    finally:
        set_timeseries_sink(None)
        sink.close()
        srv.shutdown()

