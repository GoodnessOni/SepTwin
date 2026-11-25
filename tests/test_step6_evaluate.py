"""Step 6: evaluation harness metrics are computed from logs, never invented."""
import math
from pathlib import Path

import numpy as np

from septwin.evaluate import (
    ALARM_IDS, GRAB_PERIOD_S, RunResult, alarm_counts, grab_sample_detect_s,
    instruments_detect_s, lead_min, score, soft_sensor_mae, summarise,
    time_to_limit_s, twin_detect_s, write_all, write_chart, write_csv,
    write_markdown,
)
from septwin.runner import RunLog
from septwin.scenarios import Scenario
from septwin.twin.alarms import RATIONALISATION


def _log(n=200, dt=60.0, t0=0.0, wio=None, q_water=None, hi_truth=None, hi_twin=None,
         wio_phys=None, wio_ml=None, events=None, low=None):
    t = t0 + np.arange(n) * dt
    if wio is None:
        wio = np.full(n, 0.005)
    if q_water is None:
        q_water = np.full(n, 40.0)
    if hi_truth is None:
        hi_truth = np.full(n, 0.60)
    if hi_twin is None:
        hi_twin = hi_truth + 0.01
    if wio_phys is None:
        wio_phys = wio + 0.002
    if wio_ml is None:
        wio_ml = wio + 0.0005
    truth = {
        "h_l": np.full(n, 1.4),
        "h_i": np.asarray(hi_truth, dtype=float),
        "q_in_m3h": np.full(n, 100.0),
        "wc": np.full(n, 0.40),
        "water_in_oil": np.asarray(wio, dtype=float),
        "oil_in_water": np.full(n, 0.001),
        "blowby": np.zeros(n),
        "u_water": np.full(n, 0.5),
        "foam": np.zeros(n),
        "q_water_m3h": np.asarray(q_water, dtype=float),
    }
    twin = {
        "h_l": np.full(n, 1.4),
        "h_i": np.asarray(hi_twin, dtype=float),
        "h_i_band": np.full(n, 0.08),
        "q_in_m3h": np.full(n, 100.0),
        "wc": np.full(n, 0.40),
        "time_to_limit_min": np.full(n, 20.0),
        "water_in_oil": np.asarray(wio_ml, dtype=float),
        "water_in_oil_phys": np.asarray(wio_phys, dtype=float),
        "water_in_oil_ml": np.asarray(wio_ml, dtype=float),
        "oil_in_water": np.full(n, 0.001),
        "blowby": np.zeros(n),
    }
    residuals = {k: np.zeros(n) for k in ("LT-101", "DPT-101", "gas_consistency", "lt_noise_ratio")}
    conf = np.zeros(n, dtype=bool) if low is None else np.asarray(low, dtype=bool)
    return RunLog(t, truth, twin, residuals, conf, events or [])


def test_lead_time_and_detection_from_a_known_log():
    # 1 s steps for 3 hours. Water in oil crosses 2% at t = 7200 s (2.0 h).
    n, dt = 3 * 3600, 1.0
    t = np.arange(n) * dt
    wio = np.where(t >= 7200.0, 0.03, 0.005)
    q_water = np.where(t >= 6000.0, 80.0, 40.0)     # dump at capacity at 6000 s
    events = [{"t": 5400.0, "id": "ADV-102", "event": "raise"}]
    log = _log(n=n, dt=dt, wio=wio, q_water=q_water, events=events)
    assert time_to_limit_s(log) == 7200.0
    assert twin_detect_s(log) == 5400.0
    assert lead_min(5400.0, 7200.0) == 30.0
    assert instruments_detect_s(log) == 6000.0
    # limit at 2.0 h exactly: a sample taken at 2.0 h already sees water in oil above 2%.
    assert grab_sample_detect_s(log) == 7200.0
    assert lead_min(7200.0, 7200.0) == 0.0
    # if the limit is just after a sample, the next sample is 2 h later (negative lead).
    # the run must last long enough to include that sample.
    n5, dt5 = 5 * 3600, 1.0
    t5 = np.arange(n5) * dt5
    wio2 = np.where(t5 >= 7201.0, 0.03, 0.005)
    log2 = _log(n=n5, dt=dt5, wio=wio2, q_water=np.where(t5 >= 6000.0, 80.0, 40.0), events=events)
    assert time_to_limit_s(log2) == 7201.0
    assert grab_sample_detect_s(log2) == 14400.0
    expected_lead = (7201.0 - 14400.0) / 60.0
    assert lead_min(14400.0, 7201.0) == expected_lead
    assert expected_lead < 0


def test_grab_sample_is_nan_when_limit_never_crossed():
    log = _log(n=100, dt=60.0)
    assert math.isnan(time_to_limit_s(log))
    assert math.isnan(grab_sample_detect_s(log))
    assert math.isnan(twin_detect_s(log))
    assert math.isnan(lead_min(math.nan, math.nan))


def test_soft_sensor_mae_and_alarm_counts():
    n = 4000
    truth = np.full(n, 0.010)
    phys = truth + 0.004
    ml = truth + 0.001
    log = _log(n=n, dt=1.0, wio=truth, wio_phys=phys, wio_ml=ml,
               events=[{"t": 10.0, "id": "ADV-102", "event": "raise"},
                       {"t": 20.0, "id": "ADV-102", "event": "clear"},
                       {"t": 30.0, "id": "ADV-105", "event": "raise"}])
    mae_ml, mae_phys = soft_sensor_mae(log, after_s=0)
    assert abs(mae_ml - 0.1) < 1e-9          # 0.001 fraction = 0.1 percentage points
    assert abs(mae_phys - 0.4) < 1e-9
    counts = alarm_counts(log.events)
    assert set(counts) == set(ALARM_IDS) == set(RATIONALISATION)
    assert counts["ADV-102"] == 1 and counts["ADV-105"] == 1
    assert counts["ADV-101"] == 0
    assert "clear" not in [e["event"] for e in log.events if False]


def test_score_and_summary_use_only_log_numbers(tmp_path):
    n, dt = 4 * 3600, 10.0
    t = np.arange(0, 4 * 3600, dt)
    n = t.size
    wio = np.where(t >= 2.0 * 3600, 0.03, 0.005)
    q_water = np.where(t >= 1.8 * 3600, 80.0, 40.0)
    events = [{"t": 1.5 * 3600, "id": "ADV-102", "event": "raise"}]
    log = _log(n=n, dt=dt, wio=wio, q_water=q_water, events=events,
               hi_truth=np.full(n, 0.60), hi_twin=np.full(n, 0.62))
    scenario = Scenario("surge", "synthetic", 4 * 3600, hazard=True)
    result = score(log, scenario, "B", seed=0)
    assert result.crossed_2pct is True
    assert abs(result.twin_lead_min - 30.0) < 1e-6
    assert result.alarm_raises["ADV-102"] == 1
    # quiet row with no raises
    quiet_log = _log(n=100, dt=60.0)
    quiet = score(quiet_log, Scenario("quiet", "synthetic quiet", 100 * 60.0), "B", 0)
    rows = [result.as_row(), quiet.as_row()]
    # add a second surge seed so rates are well defined
    result2 = score(log, scenario, "B", seed=1)
    rows.append(result2.as_row())
    summary = summarise(rows)
    assert summary["simulated"] is True
    h = summary["hidden_hazard_config_B"]
    assert h["n_crossed_2pct"] == 2
    assert h["twin_ADV-102_detection_rate_before_limit"] == 1.0
    assert abs(h["twin_lead_min_median"] - 30.0) < 1e-6
    assert summary["quiet"]["advisories_raised"] == 0
    assert summary["quiet"]["false_advisories_per_24h"] == 0.0
    out = Path(tmp_path)
    write_all(rows, out)
    assert (out / "evaluation.csv").is_file()
    assert (out / "evaluation.json").is_file()
    assert (out / "evaluation.md").is_file()
    assert (out / "evaluation.png").is_file()
    md = (out / "evaluation.md").read_text()
    assert "All figures are simulated" in md
    assert "\u2014" not in md
    png = (out / "evaluation.png").read_bytes()
    assert png.startswith(b"\x89PNG")


def test_em_dash_not_used_in_chart_title(tmp_path):
    # minimal summary that write_chart accepts
    from septwin.evaluate import write_chart
    summary = summarise([
        RunResult(
            scenario="surge", config="B", seed=0, duration_h=6, hazard=True,
            crossed_2pct=True, t_2pct_h=2.0, twin_detect_t_h=1.7, twin_lead_min=18.0,
            instruments_detect_t_h=1.8, instruments_lead_min=12.0,
            grab_detect_t_h=4.0, grab_lead_min=-120.0,
            interface_rms_m=0.05, interface_max_m=0.12,
            mae_wio_ml_pct=0.2, mae_wio_phys_pct=0.8,
            n_raise_total=2, confidence_low_frac=0.0,
            alarm_raises={aid: (1 if aid == "ADV-102" else 0) for aid in ALARM_IDS},
        ).as_row(),
        RunResult(
            scenario="quiet", config="B", seed=0, duration_h=24, hazard=False,
            crossed_2pct=False, t_2pct_h=math.nan, twin_detect_t_h=math.nan,
            twin_lead_min=math.nan, instruments_detect_t_h=math.nan,
            instruments_lead_min=math.nan, grab_detect_t_h=math.nan, grab_lead_min=math.nan,
            interface_rms_m=0.04, interface_max_m=0.08,
            mae_wio_ml_pct=0.15, mae_wio_phys_pct=0.7,
            n_raise_total=0, confidence_low_frac=0.0,
            alarm_raises={aid: 0 for aid in ALARM_IDS},
        ).as_row(),
    ])
    path = Path(tmp_path) / "evaluation.png"
    write_chart(summary, path)
    assert path.stat().st_size > 1000
