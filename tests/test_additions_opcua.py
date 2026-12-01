"""Additions: read-only OPC UA link (simulated plant server plus SepTwin reader).

Skipped when asyncua is not installed (the additions are optional)."""
import ast
import asyncio
import math
import subprocess
import sys
from pathlib import Path

import pytest

asyncua = pytest.importorskip("asyncua")
from asyncua import Client, ua  # noqa: E402

from septwin.addons.opcua.link import OpcUaLink, OpcUaStation  # noqa: E402
from septwin.addons.opcua.security import LinkSecurity  # noqa: E402
from septwin.addons.opcua.tags import NAMESPACE_URI, node_id_string  # noqa: E402
from septwin.demo.session import _make_scenario, shared_ml  # noqa: E402
from septwin.twin.alarms import AlarmEngine  # noqa: E402
from septwin.twin.engine import SepTwin  # noqa: E402
from septwin.twin.model import TwinConfig  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def link():
    lk = OpcUaLink().start()
    yield lk
    lk.close()


def _same_packet(a, b):
    assert a.t == b.t
    assert a.values == b.values
    assert a.stamps == b.stamps
    assert a.quality == b.quality


@pytest.mark.parametrize("scenario,steps", [("surge", 1200), ("outage", 4900)])
def test_packets_over_opcua_equal_direct(link, scenario, steps):
    """Every value, source timestamp and quality arrives bit-for-bit (frozen tags keep old stamps)."""
    spec = _make_scenario(scenario)
    direct = spec.station(dp_fitted=True, seed=2)
    via = OpcUaStation(spec.station(dp_fitted=True, seed=2), link)
    stale = 0
    for _ in range(steps):
        a, b = direct.step(), via.step()
        _same_packet(a, b)
        stale += any(b.t - s > 5 for s in b.stamps.values())
    if scenario == "outage":
        assert stale > 600      # the 20 min freeze is visible through OPC UA as old source timestamps


def test_optional_tags_appear_only_when_published(link):
    from septwin import scenarios as sc
    spec = sc.well_switch()
    direct = spec.station(dp_fitted=True, seed=1)
    via = OpcUaStation(spec.station(dp_fitted=True, seed=1), link)
    seen = False
    for _ in range(3700):
        a, b = direct.step(), via.step()
        _same_packet(a, b)
        seen |= "WELL-SEL" in b.values
    assert seen
    assert "LG-101" not in b.values


def _twin():
    tw = SepTwin(TwinConfig(dp_fitted=True), ml=shared_ml())
    tw.alarms = AlarmEngine(tw)
    return tw


def test_twin_results_identical_via_opcua(link):
    """Surge run to past the ADV-102 raise: the twin gives the same numbers and advisories."""
    spec = _make_scenario("surge")
    s1, s2 = spec.station(dp_fitted=True, seed=2), OpcUaStation(spec.station(dp_fitted=True, seed=2), link)
    t1, t2 = _twin(), _twin()
    raised = set()
    for _ in range(6300):
        o1, o2 = t1.step(s1.step()), t2.step(s2.step())
        for k in ("h_l", "h_i", "h_i_band", "q_in_m3h", "wc", "water_in_oil", "oil_in_water",
                  "time_to_limit_min", "confidence"):
            v1, v2 = getattr(o1, k), getattr(o2, k)
            assert v1 == v2 or (isinstance(v1, float) and math.isnan(v1) and math.isnan(v2)), k
        a1 = [(a["id"], a["state"]) for a in t1.alarms.visible()]
        assert a1 == [(a["id"], a["state"]) for a in t2.alarms.visible()]
        raised |= {a for a, _ in a1}
    assert "ADV-102" in raised


# ---- read-only enforcement -------------------------------------------------------------

async def _attack(endpoint):
    c = Client(endpoint)
    await c.connect()
    try:
        ns = await c.get_namespace_index(NAMESPACE_URI)
        node = c.get_node(ua.NodeId(node_id_string("LIC-102.OP"), ns))
        results = {}
        al = await node.read_attribute(ua.AttributeIds.AccessLevel)
        results["access_level"] = al.Value.Value
        before = await node.read_value()
        for name, coro in (
            ("write", lambda: node.write_value(ua.DataValue(ua.Variant(0.99, ua.VariantType.Double)))),
            ("add", lambda: c.nodes.objects.add_variable(ua.NodeId("evil", ns), "evil", 1.0)),
            ("delete", lambda: c.delete_nodes([node])),
            ("call", lambda: c.nodes.server.call_method(
                ua.NodeId(ua.ObjectIds.Server_GetMonitoredItems), ua.Variant(1, ua.VariantType.UInt32))),
        ):
            try:
                await coro()
                results[name] = "allowed"
            except Exception as exc:  # asyncua raises a UaStatusCodeError subclass
                results[name] = type(exc).__name__
        results["unchanged"] = (await node.read_value()) == before
        return results
    finally:
        await c.disconnect()


def test_server_refuses_every_write_path(link):
    res = asyncio.run(_attack(link.endpoint))
    assert res["access_level"] == ua.AccessLevel.CurrentRead.mask
    for k in ("write", "add", "delete", "call"):
        assert res[k] != "allowed", res
        assert "BadUserAccessDenied" in res[k] or "BadNotWritable" in res[k], res
    assert res["unchanged"]


def test_twin_client_sends_no_write_requests(link, monkeypatch):
    """Run the twin through OPC UA with every mutating client service booby-trapped."""
    from asyncua.client.ua_client import UaClient
    calls = []
    for name in ("write", "call", "add_nodes", "delete_nodes", "add_references", "delete_references",
                 "history_update"):
        if hasattr(UaClient, name):
            async def trap(self, *a, _n=name, **k):
                calls.append(_n)
                raise AssertionError("SepTwin must not call " + _n)
            monkeypatch.setattr(UaClient, name, trap)
    spec = _make_scenario("surge")
    st, tw = OpcUaStation(spec.station(dp_fitted=True, seed=2), link), _twin()
    for _ in range(300):
        tw.step(st.step())
    assert calls == []


def test_reader_source_has_no_write_calls():
    banned = {"call_method", "call", "add_nodes", "delete_nodes", "add_variable", "add_object",
              "add_folder", "add_method", "delete", "history_update", "set_value", "set_attribute"}
    for rel in ("septwin/addons/opcua/client.py", "septwin/addons/opcua/link.py", "septwin/addons/session.py"):
        tree = ast.parse((ROOT / rel).read_text())
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute):
                assert not n.attr.startswith("write") and n.attr not in banned, (rel, n.attr)


# ---- security modes --------------------------------------------------------------------

def test_sign_encrypt_mode_needs_the_password(tmp_path):
    sec = LinkSecurity(mode="sign-encrypt", username="septwin", password="test-only-pw", pki_dir=tmp_path)
    lk = OpcUaLink(security=sec).start()
    try:
        spec = _make_scenario("surge")
        a, b = spec.station(dp_fitted=True, seed=2), OpcUaStation(spec.station(dp_fitted=True, seed=2), lk)
        for _ in range(50):
            _same_packet(a.step(), b.step())
        from septwin.addons.opcua.client import SepTwinOpcReader
        from septwin.addons.opcua.loop import LoopThread
        loop = LoopThread("t")
        try:
            bad = SepTwinOpcReader(lk.endpoint, LinkSecurity(mode="sign-encrypt", username="septwin",
                                                             password="wrong", pki_dir=tmp_path))
            with pytest.raises(Exception):
                loop.run(bad.connect(), timeout=15)
            loop.run(bad.disconnect(), timeout=5)

            async def anon():
                c = Client(lk.endpoint, timeout=4)
                await c.connect()
                await c.disconnect()
            with pytest.raises(Exception):
                loop.run(anon(), timeout=15)
        finally:
            loop.stop()
    finally:
        lk.close()


def test_sign_encrypt_mode_has_no_default_password(monkeypatch):
    monkeypatch.delenv("SEPTWIN_OPC_PASSWORD", raising=False)
    with pytest.raises(ValueError):
        LinkSecurity.from_env("sign-encrypt")
    assert LinkSecurity.from_env("none").mode == "none"


# ---- the dashboard through OPC UA, and the plain demo untouched -------------------------

def test_dashboard_via_opcua_matches_plain_demo(monkeypatch):
    from fastapi.testclient import TestClient
    import septwin.demo.app as base
    from septwin.demo.session import DemoSession
    from septwin.addons.run import build
    monkeypatch.setattr(base, "SessionRegistry", base.SessionRegistry)
    from septwin.addons.opcua.link import free_port
    app, lk, _ = build(opcua=True, grafana=False, opc_endpoint=f"opc.tcp://127.0.0.1:{free_port()}/septwin/")
    try:
        with TestClient(app) as c:
            c.post("/api/session", json={"scenario": "surge", "seed": 2})
            s = c.post("/api/session/step", json={"seconds": 5400}).json()
            st = c.get("/api/addons").json()
            wi = c.post("/api/what-if", json={"horizon_s": 3600, "dt": 10}).json()
    finally:
        lk.close()
    plain = DemoSession(scenario="surge", seed=2)
    p = plain.step(5400)
    pw = plain.whatif(horizon_s=3600, dt=10)
    assert s["data_path"] == "opcua" and st["opcua"]["packets"] >= 5401
    for k in ("t", "meas", "ages", "quality", "twin", "alarms", "history"):
        assert s[k] == p[k], k
    assert wi["columns"] == pw["columns"]


def test_plain_demo_does_not_import_additions():
    code = ("import sys, septwin.demo.app, septwin.demo.session; "
            "print(any(m.startswith('septwin.addons') or m == 'asyncua' for m in sys.modules))")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"
