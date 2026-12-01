"""Additions: InfluxDB sink and the provisioned Grafana dashboard (all values simulated).

Uses a fake InfluxDB HTTP endpoint, so no InfluxDB or Grafana is needed to run these tests."""
import json
import re
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from septwin.addons.grafana.influx_sink import PLANT_EPOCH_S, InfluxSink, line
from septwin.addons.opcua.tags import PLANT_EPOCH
from septwin.addons.session import AddonSession
from septwin.demo.session import DemoSession

ROOT = Path(__file__).resolve().parents[1]
GRAFANA = ROOT / "addons" / "grafana"


class _Fake(BaseHTTPRequestHandler):
    log = []

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n).decode()
        u = urllib.parse.urlparse(self.path)
        _Fake.log.append((u.path, dict(urllib.parse.parse_qsl(u.query)), body))
        self.send_response(204 if u.path == "/write" else 200)
        self.end_headers()
        if u.path != "/write":
            self.wfile.write(b'{"results":[{"statement_id":0}]}')

    def log_message(self, *a):
        pass


@pytest.fixture()
def fake_influx():
    _Fake.log = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Fake)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", _Fake.log
    srv.shutdown()


def _session(sink):
    cls = type("S", (AddonSession,), {"opc_link": None, "sink": sink})
    return cls(scenario="surge", seed=2)


def test_line_protocol_escaping():
    ln = line("event", {"id": "ADV 102,x"}, {"text": 'say "hi"', "n": 3, "v": 1.5, "nan": float("nan"),
                                              "ok": True}, 123)
    assert ln == 'event,id=ADV\\ 102\\,x text="say \\"hi\\"",n=3i,v=1.5,ok=true 123'
    assert line("x", {}, {"only_nan": float("nan")}, 1) is None


def test_epoch_matches_opcua_timestamps():
    assert PLANT_EPOCH_S == int(PLANT_EPOCH.timestamp())


def test_sink_writes_and_results_unchanged(fake_influx):
    url, log = fake_influx
    sink = InfluxSink(url=url, db="septwin")
    s = _session(sink)
    snap = s.step(1800)
    sink.flush(10)
    sink.close()
    plain = DemoSession(scenario="surge", seed=2).step(1800)
    for k in ("t", "meas", "twin", "alarms", "history"):
        assert snap[k] == plain[k], k
    paths = [p for p, _, _ in log]
    assert "/query" in paths and "/write" in paths
    assert any("CREATE DATABASE" in urllib.parse.unquote_plus(b) for p, _, b in log if p == "/query")
    assert any("DROP SERIES" in urllib.parse.unquote_plus(b) for p, _, b in log if p == "/query")
    lines = "\n".join(b for p, _, b in log if p == "/write").splitlines()
    meas = {ln.split(",")[0].split(" ")[0] for ln in lines}
    assert {"tags", "twin", "truth", "advisory", "run"} <= meas
    ts = sorted(int(ln.rsplit(" ", 1)[1]) for ln in lines if ln.startswith("twin "))
    assert ts[0] == PLANT_EPOCH_S + 1 and ts[-1] <= PLANT_EPOCH_S + 1801
    assert len(ts) == 181            # one point every 10 s of plant time
    assert snap["timeseries"]["errors"] == 0


def test_sink_down_never_breaks_the_demo():
    sink = InfluxSink(url="http://127.0.0.1:9", timeout_s=0.2)   # nothing listens on port 9
    s = _session(sink)
    snap = s.step(600)
    sink.flush(5)
    assert snap["ready"] and snap["t"] >= 600
    assert sink.stats()["errors"] >= 1 and sink.stats()["points_written"] == 0
    sink.close()


def _sink_fields():
    """Measurement -> field names, from a short run through a capturing sink."""
    sink = InfluxSink(url="http://127.0.0.1:9", timeout_s=0.1)
    got = []
    sink._put = lambda item: got.append(item)
    s = _session(sink)
    s.step(6000)
    fields = {}
    for kind, ln in got:
        if kind != "line" or not ln:
            continue
        head, f, _ = re.match(r"^(\S+) (.*) (\d+)$", ln).groups()
        m, *tags = head.split(",")
        for tg in tags:
            fields.setdefault(m, set()).add(tg.split("=")[0])
        for kv in re.findall(r'(?:^|,)((?:[^=,\\]|\\.)+)=', f):
            fields.setdefault(m, set()).add(kv.replace("\\ ", " "))
    sink.close()
    return fields


def test_dashboard_queries_match_what_the_sink_writes():
    dash = json.loads((GRAFANA / "dashboards" / "septwin.json").read_text())
    ds = (GRAFANA / "provisioning" / "datasources" / "septwin.yaml").read_text()
    assert "uid: septwin-influx" in ds and dash["uid"] == "septwin-v101"
    fields = _sink_fields()
    queries = [t["query"] for p in dash["panels"] for t in p.get("targets", [])]
    queries += [a["query"] for a in dash["annotations"]["list"] if "query" in a]
    assert len(queries) >= 15
    for qy in queries:
        m = re.search(r'FROM "([^"]+)"', qy).group(1)
        assert m in fields, (m, qy)
        sel = qy.split(" FROM ")[0]
        for f in re.findall(r'"([^"]+)"', sel):
            assert f in fields[m], (f, m)
    for p in dash["panels"]:
        if p.get("datasource"):
            assert p["datasource"]["uid"] == "septwin-influx"
    assert "simulated" in dash["title"].lower()


def test_addition_files_have_no_em_dash():
    files = list((ROOT / "septwin" / "addons").rglob("*.py")) + [p for p in (ROOT / "addons").rglob("*")
                                                                 if p.is_file() and p.suffix in (".py", ".md", ".json", ".yaml", ".yml", ".ini", ".ps1", ".bat", ".sh")]
    docs = [ROOT / "docs" / "ADDITIONS_RUNBOOK.md", ROOT / "results" / "dwsim_crosscheck.md"]
    for p in files + [d for d in docs if d.exists()]:
        assert "\u2014" not in p.read_text(encoding="utf-8"), p
