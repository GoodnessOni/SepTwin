"""Tests for septwin.realdata (real public data wired into the evaluation). New file only."""
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from septwin.realdata import replay, threew, univpm, volve
from septwin.realdata.threew import SlugTemplate, N_SHAPE

ROOT = Path(__file__).resolve().parents[1]
HAVE_3W = any((ROOT / "data/petrobras_3w").glob("*.parquet")) if (ROOT / "data/petrobras_3w").exists() else False
HAVE_VOLVE = volve.VOLVE.exists()
HAVE_UNIVPM = (univpm.BASE / "Working_conditions").exists()


def _tpl(period=1000.0):
    k = np.arange(N_SHAPE) / N_SHAPE
    shape = 0.5 * (1 + np.cos(2 * np.pi * k))
    return SlugTemplate("T", "synthetic", "P", period, shape, 0.1, 5, float(shape.mean()), 0.5)


def test_extract_recovers_period_of_a_synthetic_slug_signal():
    t = np.arange(0, 20000)
    x = 5e6 + 3e5 * np.maximum(0, np.sin(2 * np.pi * t / 2000.0)) + np.random.default_rng(0).normal(0, 5e3, t.size)
    tp = threew.extract(x, "syn", "synthetic")
    assert abs(tp.period_s - 2000.0) < 100.0
    assert tp.shape.min() == pytest.approx(0.0) and tp.shape.max() == pytest.approx(1.0)
    assert tp.n_cycles_found >= 3


@pytest.mark.skipif(not HAVE_3W, reason="3W files not downloaded")
def test_real_3w_templates_have_plausible_period_and_shape():
    tpls = threew.load_templates()
    assert len(tpls) == 3
    for t in tpls:
        assert 1500.0 < t.period_s < 9000.0       # 25 min to 2.5 h severe-slugging cycles
        assert t.shape.shape == (N_SHAPE,)
        assert 0.0 <= t.shape.min() and t.shape.max() == pytest.approx(1.0)


def test_template_slug_adds_peak_flow_and_replay_inflow_follows_it():
    tp = _tpl()
    ev = replay.TemplateSlug(100.0, tp, 40.0, None, 0.0, 0.0)
    assert ev.shape(50.0) == 0.0                       # before the start
    assert ev.shape(100.0) == pytest.approx(1.0)       # shape peak at phase 0
    inf = replay.ReplayInflow(100.0, 0.40, variation=False, events=[ev])
    q0, _ = inf.step(50.0, 1.0)
    q1, _ = inf.step(100.0, 1.0)
    q2, _ = inf.step(600.0, 1.0)                      # half a period later: shape minimum
    assert q0 == pytest.approx(100.0) and q1 == pytest.approx(140.0) and q2 == pytest.approx(100.0, abs=0.1)


def test_gas_variant_lowers_gas_oil_ratio_during_a_slug():
    tp = _tpl()
    s = replay.RealScenario("g", "g", 3600.0, events=[replay.TemplateSlug(0.0, tp, 40.0, None, 0.2, 0.0)])
    st = s.station(seed=0)
    st.step()
    assert st.plant.gor_factor == pytest.approx(0.8, abs=0.01)


def test_real_scenario_runs_and_leaves_existing_scenarios_alone():
    from septwin import scenarios as sc
    from septwin.runner import run
    tp = _tpl(600.0)
    s = replay.RealScenario("short", "short", 900.0, events=[replay.TemplateSlug(0.0, tp, 30.0, None, 0.0, 0.0)])
    log = run(s, seed=0, log_every=10)
    assert len(log.t) > 50 and np.all(np.isfinite(log.truth["h_i"]))
    assert log.truth["q_in_m3h"].max() > 120.0      # the slug reached the plant
    # the existing catalogue is unchanged and still builds plain Scenarios
    assert type(sc.CATALOG["slugging"]()).__name__ == "Scenario"


def test_volve_daily_changes_and_scenarios_from_a_small_frame():
    d = pd.date_range("2014-01-01", periods=40)
    rng = np.random.default_rng(1)
    wc = np.clip(0.3 + np.cumsum(rng.normal(0, 0.01, 40)), 0.05, 0.9)
    oil = rng.uniform(900, 1100, 40)
    wat = oil * wc / (1 - wc)
    df = pd.DataFrame({"well": "W1", "date": d, "hrs": 24.0, "oil": oil, "gas": oil * 150.0, "wat": wat, "kind": "production"})
    ch = volve.daily_changes(df)
    assert len(ch) == 39
    s = volve.summary(ch)
    scn = volve.build_scenarios(s)
    names = [x.name for x in scn]
    assert "volve_wc_p95_up" in names and "volve_gor_worst_dn" in names
    wcs = [x for x in scn if x.name == "volve_wc_p95_up"][0]
    assert wcs.meta["compression"] == pytest.approx(12.0)
    assert 0.40 < wcs.meta["wc_target"] <= volve.WC_CEIL


@pytest.mark.skipif(not HAVE_VOLVE, reason="Volve file not downloaded")
def test_real_volve_statistics_are_sane():
    s = volve.summary(volve.daily_changes())
    P = s["pooled"]
    assert 0.0 < P["dwc_abs_median"] < P["dwc_abs_p95"] < 0.2
    assert len(s["wells"]) >= 5


def test_univpm_flatline_noise_and_spike_helpers():
    x = np.r_[np.arange(50.0), np.full(30, 7.0), np.arange(20.0)]
    assert univpm.flatline_share(x) == pytest.approx((30 - 14) / len(x), abs=0.02)
    sd, mad = univpm.noise_mm(np.random.default_rng(2).normal(0, 2.0, 5000))
    assert 1.7 < sd < 2.3 and 1.7 < mad < 2.3
    y = np.zeros(1000) + np.random.default_rng(3).normal(0, 0.1, 1000)
    y[500] += 10.0
    assert univpm.spike_count(y) >= 1


@pytest.mark.skipif(not HAVE_UNIVPM, reason="UNIVPM files not downloaded")
def test_univpm_real_recordings_load_and_run():
    r = univpm.run_all()
    assert r["n_normal"] == 46 and r["n_anomaly"] == 21
    assert r["foam_normal_session"]["hours"] > 2.0
    assert r["normal_flatline15_pct"] < 5.0
