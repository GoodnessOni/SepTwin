"""Step 4: advisory alarm logic, ISA-18.2 style (all results simulated)."""
from dataclasses import replace
import math
import statistics

import numpy as np
import pytest

from septwin import scenarios as sc
from septwin.runner import run, first_time
from septwin.twin import ml
from septwin.twin.alarms import (AlarmEngine, RATIONALISATION, UNACK, ACKED, SHELVED, SUPPRESSED,
                                 NORMAL, INTERFACE_HIGH, CARRY_HI_MIN, CARRY_TTL_MIN, CARRY_WIO,
                                 DUMP_SAT_FRAC, BLOWBY_LEVEL, INFLOW_HIGH)
from septwin.twin.engine import TwinOutput

H = 3600.0
MODEL = ml.load()


def raises(log, aid=None):
    return [e for e in log.events if e["event"] == "raise" and (aid is None or e["id"] == aid)]


def lead_min(log):
    t2 = first_time(log.t, log.truth["water_in_oil"] > 0.02)
    r = raises(log, "ADV-102")
    return (t2 - r[0]["t"]) / 60.0 if r and not math.isnan(t2) else math.nan


def test_rationalisation_is_complete():
    assert len(RATIONALISATION) == 10
    for d in RATIONALISATION.values():
        assert d.priority in ("high", "medium", "low")
        assert d.consequence and d.action and d.max_response_min > 0
        assert d.on_delay_s > 0 and d.off_delay_s > 0
    for set_, clear in (INTERFACE_HIGH, CARRY_HI_MIN, CARRY_WIO, DUMP_SAT_FRAC, INFLOW_HIGH):
        assert clear < set_                      # deadband on high-side limits
    assert BLOWBY_LEVEL[1] > BLOWBY_LEVEL[0]      # deadband on the low-side limit
    assert CARRY_TTL_MIN[1] > CARRY_TTL_MIN[0]


@pytest.mark.parametrize("seed", [0, 1])
def test_quiet_24h_has_no_false_advisories(seed):
    log = run(sc.quiet(24), seed=seed, ml=MODEL, log_every=60)
    assert raises(log) == []                      # target: at most 1 per simulated 24 h
    assert not log.confidence_low.any()


@pytest.fixture(scope="module")
def surge_logs():
    return [run(sc.surge(), seed=s, ml=MODEL, log_every=10) for s in range(4)]


def test_carry_over_advisory_fires_before_the_2pct_limit_on_surge(surge_logs):
    leads = [lead_min(log) for log in surge_logs]
    assert all(l > 10.0 for l in leads), leads
    assert statistics.median(leads) >= 15.0, leads
    for log in surge_logs:
        assert len(raises(log, "ADV-102")) == 1          # no chatter
        r = raises(log, "ADV-102")[0]
        # Since the 1 Dec 2026 bias states, ADV-102 can fire before the dump valve
        # saturates, so either explanation is acceptable.
        assert ("dump valve at full capacity" in r["text"]
                or "inlet water cut or inflow rising" in r["text"])


def test_surge_advisories_do_not_chatter(surge_logs):
    for log in surge_logs:
        ids = [e["id"] for e in raises(log)]
        assert len(ids) == len(set(ids))


def test_stuck_dump_valve_is_explained_before_off_spec():
    for seed in range(3):
        log = run(sc.stuck_dump_valve(), seed=seed, ml=MODEL, log_every=10)
        assert lead_min(log) >= 15.0
        r103 = raises(log, "ADV-103")
        assert len(r103) == 1 and "stuck" in r103[0]["text"]
        assert len(raises(log, "ADV-102")) == 1


def test_slugging_does_not_chatter():
    log = run(sc.slugging_flow(), seed=0, ml=MODEL, log_every=60)
    ids = [e["id"] for e in raises(log)]
    assert len(ids) == len(set(ids)) and len(ids) <= 1


def test_low_confidence_on_outage_and_foam_withholds_firm_alarms():
    out = run(sc.outage(), seed=0, ml=MODEL, log_every=10)
    r = raises(out, "ADV-106")
    assert r and r[0]["t"] - 1.0 * H <= 15 and "not updating" in r[0]["text"]
    assert {e["id"] for e in raises(out)} == {"ADV-106"}
    # Since 1 Dec 2026 the twin estimates the LT-101 offset that foam causes, so it
    # keeps a good interface estimate and raises ADV-107 (LT-101 offset) instead of
    # going to low confidence. No interface or carry-over advisory is raised.
    fo = run(sc.foaming(), seed=0, ml=MODEL, log_every=10)
    assert {e["id"] for e in raises(fo)} == {"ADV-107"}
    assert "foam likely" in raises(fo, "ADV-107")[0]["text"]


def test_config_a_raises_visible_symptoms_within_10_min():
    log = run(sc.surge(), dp_fitted=False, seed=0, ml=MODEL, log_every=10)
    ids = {e["id"]: e["t"] for e in reversed(raises(log))}
    assert "ADV-101" not in ids and "ADV-102" not in ids        # interface not available
    assert ids["ADV-103"] - 1.5 * H <= 10 * 60
    assert ids["ADV-105"] - 1.5 * H <= 10 * 60


# ---- state machine unit tests with synthetic twin outputs ----------------
def _out(t, **kw):
    base = dict(t=t, h_l=1.4, h_i=0.6, h_i_band=0.08, interface_available=True, q_in_m3h=100.0,
                wc=0.4, rate_hi_m_per_min=0.0, time_to_limit_min=math.inf,
                time_to_limit_at_capacity_min=math.inf, h_i_limit=0.985, water_in_oil_phys=0.002,
                water_in_oil_ml=None, water_in_oil=0.002, oil_in_water=0.001, blowby=0.0,
                q_oil_m3h=60.0, q_water_m3h=40.0, gas_sm3h=3000.0, lic_op=0.3, residuals={},
                tag_status={}, confidence="normal", confidence_reasons=[])
    base.update(kw)
    return TwinOutput(**base)


class _T:  # stand-in twin
    pass


def _feed(eng, t0, t1, **kw):
    shown = []
    for t in range(t0, t1):
        shown = eng.evaluate(_out(float(t), **kw))
    return shown


def test_on_delay_deadband_ack_hold_dismiss():
    eng = AlarmEngine(_T())
    _feed(eng, 0, 10)
    assert eng.evaluate(_out(10.0, h_i=0.86)) == []                 # on-delay not yet met
    shown = _feed(eng, 11, 80, h_i=0.86)
    assert [a["id"] for a in shown] == ["ADV-101"] and shown[0]["state"] == UNACK
    eng.acknowledge("ADV-101")
    assert eng.alarms["ADV-101"].state == ACKED
    _feed(eng, 80, 200, h_i=0.82)                                    # inside deadband: stays
    assert eng.alarms["ADV-101"].active
    _feed(eng, 200, 300, h_i=0.70)
    assert eng.alarms["ADV-101"].state == NORMAL
    _feed(eng, 300, 400, h_i=0.86)
    eng.hold("ADV-101", minutes=5)
    assert _feed(eng, 400, 500, h_i=0.86) == [] and eng.alarms["ADV-101"].state == SHELVED
    assert [a["id"] for a in _feed(eng, 500, 720, h_i=0.86)] == ["ADV-101"]   # hold expired
    eng.dismiss("ADV-101")
    assert _feed(eng, 720, 900, h_i=0.86) == []
    _feed(eng, 900, 1000, h_i=0.6)                                   # returns to normal
    assert [a["id"] for a in _feed(eng, 1000, 1100, h_i=0.86)] == ["ADV-101"]  # can alarm again
    kinds = [e["event"] for e in eng.drain_events()]
    assert {"raise", "ack", "clear", "hold", "dismiss"} <= set(kinds)


def test_low_confidence_withholds_model_based_advisories():
    eng = AlarmEngine(_T())
    low = dict(confidence="low", confidence_reasons=["Data not updating or bad: LT-101"])
    shown = _feed(eng, 0, 200, h_i=0.9, **low)
    assert [a["id"] for a in shown] == ["ADV-106"]
    assert eng.alarms["ADV-101"].state == SUPPRESSED
    shown = _feed(eng, 200, 400, h_i=0.9)                             # confidence restored
    assert "ADV-101" in [a["id"] for a in shown]


def test_reason_panel_fields_present(surge_logs):
    st = sc.surge().station(seed=0)
    from septwin.twin.engine import SepTwin
    tw = SepTwin(ml=MODEL)
    tw.alarms = AlarmEngine(tw)
    panel = None
    for _ in range(int(2.0 * H)):
        o = tw.step(st.step())
        for a in o.alarms:
            if a["id"] == "ADV-102":
                panel = a
    assert panel is not None
    for k in ("cause", "consequence", "action", "priority", "max_response_min", "time_to_limit_min"):
        assert panel[k] is not None
    assert "%" in panel["cause"] and panel["priority"] == "high"
