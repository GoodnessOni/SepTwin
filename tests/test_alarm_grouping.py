"""Consequential alarm grouping (ISA-18.2 logical suppression, EEMUA 191 6.3.2 style), 3 Dec 2026.

While ADV-102 is active, ADV-101, ADV-103 and ADV-105 are shown under it as related conditions.
Presentation only: raise times and the event log must not change. All results simulated.
"""
import ast
import os
import pathlib

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import pytest
from fastapi.testclient import TestClient

from septwin.demo.app import app
from septwin.demo.session import DemoSession, format_plant_time
from septwin.twin import alarms as alarms_mod
from septwin.twin.alarms import (ACKED, NORMAL, RATIONALISATION, RTN_UNACK, UNACK, AlarmEngine,
                                 GROUPING_ENV, apply_grouping, grouping_enabled)

# Plant times measured on main before grouping was added (Inflow surge, seed 2, config B).
EXPECTED_RAISES = {"ADV-102": "01:34:55", "ADV-103": "01:35:58", "ADV-105": "01:37:26", "ADV-101": "01:42:47"}
EXPECTED_2PCT = "01:55:10"


def item(aid, state=UNACK):
    d = RATIONALISATION[aid]
    return {"id": aid, "title": d.title, "priority": d.priority, "state": state, "cause": "", "raised_at": 0.0}


@pytest.fixture(autouse=True)
def _grouping_default(monkeypatch):
    monkeypatch.delenv(GROUPING_ENV, raising=False)


# ---- rationalisation record -------------------------------------------------------------
def test_rationalisation_records_name_the_root():
    for aid in ("ADV-101", "ADV-103", "ADV-105"):
        assert RATIONALISATION[aid].consequential_of == "ADV-102"
    for aid in ("ADV-102", "ADV-104", "ADV-106", "ADV-107", "ADV-108", "ADV-109", "ADV-110"):
        assert RATIONALISATION[aid].consequential_of == ""


# ---- grouping logic ---------------------------------------------------------------------
@pytest.mark.parametrize("root_state", [UNACK, ACKED])
def test_active_102_groups_only_the_active_consequences(root_state):
    items = apply_grouping([item("ADV-102", root_state), item("ADV-101"), item("ADV-103", ACKED),
                            item("ADV-104")])
    by = {i["id"]: i for i in items}
    assert by["ADV-101"]["grouped_under"] == "ADV-102"
    assert by["ADV-103"]["grouped_under"] == "ADV-102"
    assert by["ADV-102"]["related"] == ["ADV-101", "ADV-103"]      # ADV-105 is not active: not listed
    assert by["ADV-102"]["grouped_under"] is None
    assert by["ADV-104"]["grouped_under"] is None and by["ADV-104"]["related"] == []
    assert [i["id"] for i in items] == ["ADV-102", "ADV-101", "ADV-103", "ADV-104"]   # nothing dropped


def test_all_three_listed_when_all_active():
    items = apply_grouping([item("ADV-102"), item("ADV-105"), item("ADV-101"), item("ADV-103")])
    assert items[0]["related"] == ["ADV-101", "ADV-103", "ADV-105"]


def test_ungrouped_when_102_is_not_active():
    assert all(i["grouped_under"] is None and i["related"] == []
               for i in apply_grouping([item("ADV-101"), item("ADV-103"), item("ADV-105")]))
    # return-to-normal (unacknowledged) is not "active": the others are top level again
    items = apply_grouping([item("ADV-102", RTN_UNACK), item("ADV-101"), item("ADV-105")])
    assert all(i["grouped_under"] is None for i in items)


def test_engine_groups_then_ungroups_when_102_clears():
    eng = AlarmEngine(twin=None)
    for aid, st in (("ADV-101", UNACK), ("ADV-103", UNACK), ("ADV-105", ACKED), ("ADV-102", UNACK)):
        eng.alarms[aid].state = st
    vis = {a["id"]: a for a in eng.visible()}
    assert vis["ADV-102"]["related"] == ["ADV-101", "ADV-103", "ADV-105"]
    assert all(vis[k]["grouped_under"] == "ADV-102" for k in ("ADV-101", "ADV-103", "ADV-105"))
    # ADV-102 clears while the others remain active
    eng.alarms["ADV-102"].state = NORMAL
    vis = {a["id"]: a for a in eng.visible()}
    assert "ADV-102" not in vis
    assert all(vis[k]["grouped_under"] is None for k in ("ADV-101", "ADV-103", "ADV-105"))


def test_switch_turns_grouping_off(monkeypatch):
    for v in ("0", "false", "off", "no"):
        monkeypatch.setenv(GROUPING_ENV, v)
        assert not grouping_enabled()
        items = apply_grouping([item("ADV-102"), item("ADV-101")])
        assert all(i["grouped_under"] is None and i["related"] == [] for i in items)
    monkeypatch.setenv(GROUPING_ENV, "1")
    assert grouping_enabled()


def test_suppression_of_108_and_109_unchanged():
    # Designed low-confidence suppression is untouched: the model-based set is as before.
    assert sorted(k for k, d in RATIONALISATION.items() if d.model_based) == [
        "ADV-101", "ADV-102", "ADV-108", "ADV-109"]


# ---- the demo scenario: same times, grouping visible ------------------------------------
def _run_demo():
    s = DemoSession(scenario="surge", seed=2)
    s.step(4799)                                        # pause at plant time 01:20:00
    raises, cross, grouped, snaps = {}, None, None, []
    for _ in range(2400):
        snap = s.step(1)
        for e in s.events:
            if e["event"] == "raise":
                raises.setdefault(e["id"], e["t"])
        w = s.station.truth.water_in_oil
        if cross is None and w > 0.02:
            cross = snap["t"]
        if grouped is None and any(a.get("grouped_under") for a in snap["alarms"]):
            grouped = snap
        if cross is not None and snap["t"] > cross + 5:
            break
    return {k: format_plant_time(v) for k, v in raises.items()}, format_plant_time(cross), grouped, snap


@pytest.fixture(scope="module")
def demo_on():
    os.environ.pop(GROUPING_ENV, None)
    return _run_demo()


def test_raise_times_unchanged_and_grouping_shown(demo_on):
    raises, cross, grouped, final = demo_on
    assert {k: raises[k] for k in EXPECTED_RAISES} == EXPECTED_RAISES
    assert cross == EXPECTED_2PCT
    assert grouped is not None, "grouping should appear once ADV-102 and a consequence are both active"
    top = [a for a in grouped["alarms"] if not a["grouped_under"]]
    assert [a["id"] for a in top] == ["ADV-102"]                      # one top-level item
    assert top[0]["related"] == sorted(a["id"] for a in grouped["alarms"] if a["grouped_under"])
    # final state: all four active, one top-level item, three related
    top = [a for a in final["alarms"] if not a["grouped_under"]]
    assert [a["id"] for a in top] == ["ADV-102"]
    assert top[0]["related"] == ["ADV-101", "ADV-103", "ADV-105"]


def test_grouping_off_gives_identical_raise_times(demo_on, monkeypatch):
    monkeypatch.setenv(GROUPING_ENV, "0")
    raises_off, cross_off, grouped_off, final_off = _run_demo()
    assert raises_off == demo_on[0]
    assert cross_off == demo_on[1]
    assert grouped_off is None
    assert all(a["grouped_under"] is None for a in final_off["alarms"])


# ---- API / UI / read-only ---------------------------------------------------------------
@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_api_shows_grouping_and_ack_does_not_write_to_the_plant(client):
    client.post("/api/session", json={"scenario": "surge", "seed": 2})
    s = None
    for _ in range(90):
        s = client.post("/api/session/step", json={"seconds": 100}).json()
        if any(a["id"] == "ADV-105" for a in s["alarms"]):
            break
    ids = {a["id"] for a in s["alarms"]}
    assert {"ADV-102", "ADV-103", "ADV-105"} <= ids
    by = {a["id"]: a for a in s["alarms"]}
    assert by["ADV-103"]["grouped_under"] == "ADV-102" and by["ADV-105"]["grouped_under"] == "ADV-102"
    assert by["ADV-102"]["related"] == sorted(k for k in ("ADV-101", "ADV-103", "ADV-105") if k in ids)
    before = s["meas"]
    r = client.post("/api/alarms/ADV-103/acknowledge")        # a grouped item can still be acknowledged
    assert r.status_code == 200
    s2 = r.json()
    a103 = next(a for a in s2["alarms"] if a["id"] == "ADV-103")
    assert a103["state"] == ACKED and a103["grouped_under"] == "ADV-102"
    assert s2["t"] == s["t"]
    for k in ("LIC-101.OP", "PIC-101.OP", "FT-101O", "FT-101W"):
        assert s2["meas"][k] == before[k]


def test_page_renders_grouping_fields(client):
    body = client.get("/").text
    for token in ("grouped_under", "related", "why-group", "same root problem"):
        assert token in body
    assert "\u2014" not in body


def test_grouping_code_has_no_write_path():
    tree = ast.parse(pathlib.Path(alarms_mod.__file__).read_text())
    imported = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {
        a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not any("asyncua" in m or "opcua" in m or "requests" in m or "socket" in m for m in imported)
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            assert not n.attr.startswith("write") and n.attr not in ("send", "post", "put", "call_method")
