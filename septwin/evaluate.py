"""Evaluation metrics from logged simulation runs. All figures are simulated.

This module scores a RunLog (plant truth plus twin output) and can run the
declared scenario set across seeds and configurations. It never invents numbers:
every metric is computed from a log. The laptop script is scripts/evaluate.py.
"""
from __future__ import annotations

import csv
import json
import math
import os
import statistics
from dataclasses import dataclass, field
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from . import scenarios as sc
from .params import VESSEL
from .runner import RunLog, first_time, interface_errors, run
from .twin import ml as mlmod
from .twin.alarms import RATIONALISATION

H = 3600.0
OFFSPEC = 0.02
DUMP_SAT_FRAC = 0.95
GRAB_PERIOD_S = 2 * H          # planned 2-hourly grab-sample comparison
WARMUP_S = 1800.0
ALARM_IDS = tuple(RATIONALISATION.keys())
DEFAULT_SEEDS = (0, 1, 2, 3, 4, 5)
# Declared evaluation set. quiet is listed separately so its duration can vary.
HAZARD_NAMES = ("surge", "stuck_dump_valve")
OTHER_NAMES = ("sluggish_dump_valve", "foaming", "slugging", "level_drift",
               "dp_drift", "outage", "emulsion", "emulsion_displacer", "emulsion_thin",
               "gor_step", "gor_ramp", "gor_step_down", "well_switch", "well_switch_silent",
               "dp_drift_slow", "dp_drift_with_checks")
GOR_NAMES = ("gor_step", "gor_ramp", "gor_step_down", "well_switch", "well_switch_silent")
EMULSION_NAMES = ("emulsion", "emulsion_displacer", "emulsion_thin")
ALL_EVAL_NAMES = ("quiet",) + HAZARD_NAMES + OTHER_NAMES


def _scenario(name: str, quiet_hours: float = 24.0) -> sc.Scenario:
    if name == "quiet":
        return sc.quiet(quiet_hours)
    if name == "trust_drift":
        return sc.trust_drift() if hasattr(sc, "trust_drift") else sc.CATALOG["trust_drift"]()
    if name not in sc.CATALOG and name != "quiet":
        raise ValueError("Unknown scenario: " + name)
    return sc.CATALOG[name]() if name != "quiet" else sc.quiet(quiet_hours)


def raises(events, aid: str | None = None) -> list:
    return [e for e in events if e.get("event") == "raise" and (aid is None or e.get("id") == aid)]


def time_to_limit_s(log: RunLog, limit: float = OFFSPEC) -> float:
    return first_time(log.t, log.truth["water_in_oil"] > limit)


def twin_detect_s(log: RunLog, aid: str = "ADV-102") -> float:
    ev = raises(log.events, aid)
    return float(ev[0]["t"]) if ev else math.nan


def lead_min(t_detect: float, t_limit: float) -> float:
    """Minutes of lead time. Positive means detection before the 2% limit."""
    if math.isnan(t_detect) or math.isnan(t_limit):
        return math.nan
    return (t_limit - t_detect) / 60.0


def instruments_detect_s(log: RunLog, frac: float = DUMP_SAT_FRAC) -> float:
    """First time the water dump is at capacity (visible on FT-101W / truth flow)."""
    cap = frac * VESSEL.dump_capacity_m3h
    return first_time(log.t, log.truth["q_water_m3h"] >= cap)


def grab_sample_detect_s(log: RunLog, period_s: float = GRAB_PERIOD_S,
                         limit: float = OFFSPEC) -> float:
    """First scheduled grab sample at which true water in oil exceeds the limit.

    Samples are taken at period, 2*period, ... (not at t=0). If the limit is
    never crossed, or no later sample falls inside the run, the result is nan.
    """
    t_lim = time_to_limit_s(log, limit)
    if math.isnan(t_lim):
        return math.nan
    # first k * period_s strictly after t=0 that is >= t_lim and inside the log
    k = int(math.ceil(t_lim / period_s))
    if k < 1:
        k = 1
    t_s = k * period_s
    if t_s > float(log.t[-1]) + 1e-9:
        return math.nan
    return float(t_s)


def chatter_counts(events, window_s: float = 600.0) -> tuple[int, int]:
    """(repeat raises, fast re-raises). Each scenario run holds one event, so every raise of
    an advisory after its first in the run is a repeat; a fast re-raise comes back within
    window_s of its own clear (the pattern ISA-18.2 calls chattering or fleeting)."""
    rep = fast = 0
    for aid in ALARM_IDS:
        evs = [e for e in events if e.get("id") == aid and e.get("event") in ("raise", "clear")]
        n_r = sum(1 for e in evs if e["event"] == "raise")
        rep += max(0, n_r - 1)
        last_clear = None
        for e in evs:
            if e["event"] == "clear":
                last_clear = e["t"]
            elif last_clear is not None and e["t"] - last_clear <= window_s:
                fast += 1
    return rep, fast


def alarm_counts(events) -> dict:
    return {aid: len(raises(events, aid)) for aid in ALARM_IDS}


def soft_sensor_mae(log: RunLog, after_s: float = WARMUP_S) -> tuple[float, float]:
    """MAE of water in oil, in percentage points, ML vs physics, after warmup."""
    m = log.t > after_s
    truth = log.truth["water_in_oil"][m]
    phys = log.twin["water_in_oil_phys"][m]
    mae_phys = float(np.mean(np.abs(phys - truth)) * 100.0)
    if "water_in_oil_ml" not in log.twin:
        return math.nan, mae_phys
    ml = log.twin["water_in_oil_ml"][m]
    ok = np.isfinite(ml)
    if not np.any(ok):
        return math.nan, mae_phys
    mae_ml = float(np.mean(np.abs(ml[ok] - truth[ok])) * 100.0)
    return mae_ml, mae_phys


def _nanmean(xs) -> float:
    ys = [x for x in xs if x is not None and not math.isnan(x)]
    return float(statistics.mean(ys)) if ys else math.nan


def _nanmedian(xs) -> float:
    ys = [x for x in xs if x is not None and not math.isnan(x)]
    return float(statistics.median(ys)) if ys else math.nan


def _fmt(x, digits=2, suffix=""):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:.{digits}f}{suffix}"


@dataclass
class RunResult:
    scenario: str
    config: str
    seed: int
    duration_h: float
    hazard: bool
    crossed_2pct: bool
    t_2pct_h: float
    twin_detect_t_h: float
    twin_lead_min: float
    instruments_detect_t_h: float
    instruments_lead_min: float
    grab_detect_t_h: float
    grab_lead_min: float
    interface_rms_m: float
    interface_max_m: float
    mae_wio_ml_pct: float
    mae_wio_phys_pct: float
    n_raise_total: int
    confidence_low_frac: float
    alarm_raises: dict = field(default_factory=dict)
    n_repeat_raises: int = 0
    n_fast_reraises: int = 0
    emul_true_max_m: float = 0.0
    emul_est_err_m: float = math.nan      # mean |estimate - truth| after 2.5 h, runs with a band
    adv108_t_h: float = math.nan          # first ADV-108 raise
    emul_l_at_adv108_m: float = math.nan
    adv109_t_h: float = math.nan          # first ADV-109 (carry-under) raise
    oiw_true_max_pct: float = 0.0
    oiw_twin_mae_pct: float = math.nan

    def as_row(self) -> dict:
        row = {
            "scenario": self.scenario,
            "config": self.config,
            "seed": self.seed,
            "duration_h": round(self.duration_h, 3),
            "hazard": self.hazard,
            "crossed_2pct": self.crossed_2pct,
            "t_2pct_h": self.t_2pct_h,
            "twin_detect_t_h": self.twin_detect_t_h,
            "twin_lead_min": self.twin_lead_min,
            "instruments_detect_t_h": self.instruments_detect_t_h,
            "instruments_lead_min": self.instruments_lead_min,
            "grab_detect_t_h": self.grab_detect_t_h,
            "grab_lead_min": self.grab_lead_min,
            "interface_rms_m": self.interface_rms_m,
            "interface_max_m": self.interface_max_m,
            "mae_wio_ml_pct": self.mae_wio_ml_pct,
            "mae_wio_phys_pct": self.mae_wio_phys_pct,
            "n_raise_total": self.n_raise_total,
            "confidence_low_frac": self.confidence_low_frac,
            "emul_true_max_m": self.emul_true_max_m,
            "emul_est_err_m": self.emul_est_err_m,
            "adv108_t_h": self.adv108_t_h,
            "emul_l_at_adv108_m": self.emul_l_at_adv108_m,
            "adv109_t_h": self.adv109_t_h,
            "oiw_true_max_pct": self.oiw_true_max_pct,
            "oiw_twin_mae_pct": self.oiw_twin_mae_pct,
        }
        for aid in ALARM_IDS:
            row[f"n_raise_{aid}"] = self.alarm_raises.get(aid, 0)
        row["n_repeat_raises"] = self.n_repeat_raises
        row["n_fast_reraises"] = self.n_fast_reraises
        return row


def score(log: RunLog, scenario: sc.Scenario, config: str, seed: int) -> RunResult:
    t2 = time_to_limit_s(log)
    t_twin = twin_detect_s(log, "ADV-102")
    t_inst = instruments_detect_s(log)
    t_grab = grab_sample_detect_s(log)
    rms, mx = interface_errors(log)
    mae_ml, mae_phys = soft_sensor_mae(log)
    counts = alarm_counts(log.events)
    crossed = not math.isnan(t2)
    L = np.asarray(log.truth.get("emul_l", np.zeros(len(log.t))), float)
    Lh = np.asarray(log.twin.get("emulsion_m", np.zeros(len(log.t))), float)
    post = log.t > 2.5 * H
    e108 = raises(log.events, "ADV-108")
    t108 = e108[0]["t"] if e108 else math.nan
    oiw_t = np.asarray(log.truth["oil_in_water"], float)
    oiw_w = np.asarray(log.twin["oil_in_water"], float)
    m = log.t > WARMUP_S
    emul = dict(
        emul_true_max_m=float(L.max()) if len(L) else 0.0,
        emul_est_err_m=float(np.mean(np.abs(Lh[post] - L[post]))) if (len(L) and L.max() > 0 and post.any()) else math.nan,
        adv108_t_h=t108 / H if e108 else math.nan,
        emul_l_at_adv108_m=float(L[min(np.searchsorted(log.t, t108), len(L) - 1)]) if e108 and len(L) else math.nan,
        adv109_t_h=(raises(log.events, "ADV-109")[0]["t"] / H) if raises(log.events, "ADV-109") else math.nan,
        oiw_true_max_pct=100 * float(oiw_t.max()),
        oiw_twin_mae_pct=100 * float(np.mean(np.abs(oiw_w[m] - oiw_t[m]))),
    )
    return RunResult(**emul,
        scenario=scenario.name,
        config=config,
        seed=seed,
        duration_h=scenario.duration_s / H,
        hazard=bool(scenario.hazard),
        crossed_2pct=crossed,
        t_2pct_h=t2 / H if crossed else math.nan,
        twin_detect_t_h=t_twin / H if not math.isnan(t_twin) else math.nan,
        twin_lead_min=lead_min(t_twin, t2),
        instruments_detect_t_h=t_inst / H if not math.isnan(t_inst) else math.nan,
        instruments_lead_min=lead_min(t_inst, t2),
        grab_detect_t_h=t_grab / H if not math.isnan(t_grab) else math.nan,
        grab_lead_min=lead_min(t_grab, t2),
        interface_rms_m=rms,
        interface_max_m=mx,
        mae_wio_ml_pct=mae_ml,
        mae_wio_phys_pct=mae_phys,
        n_raise_total=sum(counts.values()),
        confidence_low_frac=float(np.mean(log.confidence_low)) if len(log.confidence_low) else math.nan,
        alarm_raises=counts,
        n_repeat_raises=chatter_counts(log.events)[0],
        n_fast_reraises=chatter_counts(log.events)[1],
    )


def _job(args) -> dict:
    name, seed, dp_fitted, quiet_hours, log_every = args
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    scenario = _scenario(name, quiet_hours=quiet_hours)
    model = mlmod.load()
    log = run(scenario, dp_fitted=dp_fitted, seed=seed, ml=model, log_every=log_every)
    cfg = "B" if dp_fitted else "A"
    return score(log, scenario, cfg, seed).as_row()


def run_campaign(seeds=DEFAULT_SEEDS, names=ALL_EVAL_NAMES, configs=("B", "A"),
                 quiet_hours: float = 24.0, log_every: int = 10,
                 workers: int | None = None) -> list[dict]:
    """Run every (scenario, seed, config) pair and return a list of result rows."""
    jobs = []
    for name in names:
        # Configuration A is scored on quiet plus the hidden-hazard cases.
        # Showing A on every fault adds runtime without changing the headline.
        use_configs = configs
        if name in OTHER_NAMES:
            use_configs = tuple(c for c in configs if c == "B") or configs
        for cfg in use_configs:
            for seed in seeds:
                jobs.append((name, int(seed), cfg == "B", quiet_hours, log_every))
    n_workers = workers if workers is not None else min(4, os.cpu_count() or 1)
    if n_workers <= 1 or len(jobs) == 1:
        return [_job(j) for j in jobs]
    with Pool(n_workers) as pool:
        return pool.map(_job, jobs)


def _rows_where(rows, **kw):
    out = rows
    for k, v in kw.items():
        out = [r for r in out if r.get(k) == v]
    return out


def summarise(rows: list[dict]) -> dict:
    """Build the published summary tables from per-run rows. Numbers stay simulated."""
    b = _rows_where(rows, config="B")
    quiet = _rows_where(b, scenario="quiet")
    quiet_hours = sum(r["duration_h"] for r in quiet)
    quiet_raises = sum(r["n_raise_total"] for r in quiet)
    false_per_hour = (quiet_raises / quiet_hours) if quiet_hours else math.nan
    false_per_24h = 24.0 * false_per_hour if not math.isnan(false_per_hour) else math.nan

    def _leads(rows_, key="twin_lead_min"):
        return [r[key] for r in rows_ if r.get("crossed_2pct") and not math.isnan(r.get(key, math.nan))]

    hazard_b = [r for r in b if r["scenario"] in HAZARD_NAMES]
    crossed_b = [r for r in hazard_b if r["crossed_2pct"]]
    n_crossed = len(crossed_b)
    twin_hits = sum(1 for r in crossed_b if not math.isnan(r["twin_lead_min"]) and r["twin_lead_min"] > 0)
    inst_hits = sum(1 for r in crossed_b if not math.isnan(r["instruments_lead_min"]) and r["instruments_lead_min"] > 0)
    grab_hits = sum(1 for r in crossed_b if not math.isnan(r["grab_lead_min"]) and r["grab_lead_min"] > 0)
    # grab samples can only detect after the limit, so "hit before limit" should be 0.
    # Also report "eventually detected" for grab and instruments.
    inst_any = sum(1 for r in crossed_b if not math.isnan(r["instruments_detect_t_h"]))
    grab_any = sum(1 for r in crossed_b if not math.isnan(r["grab_detect_t_h"]))

    per_scenario = {}
    names = []
    for r in b:
        if r["scenario"] not in names:
            names.append(r["scenario"])
    for name in names:
        rs = _rows_where(b, scenario=name)
        leads = _leads(rs)
        inst_leads = _leads(rs, "instruments_lead_min")
        grab_leads = _leads(rs, "grab_lead_min")
        crossed = [x for x in rs if x["crossed_2pct"]]
        detected = [x for x in crossed if not math.isnan(x["twin_lead_min"]) and x["twin_lead_min"] > 0]
        counts = {aid: int(sum(x.get(f"n_raise_{aid}", 0) for x in rs)) for aid in ALARM_IDS}
        per_scenario[name] = {
            "n_runs": len(rs),
            "n_crossed_2pct": len(crossed),
            "detection_rate_before_limit": (len(detected) / len(crossed)) if crossed else math.nan,
            "twin_lead_min_median": _nanmedian(leads),
            "twin_lead_min_min": min(leads) if leads else math.nan,
            "twin_lead_min_max": max(leads) if leads else math.nan,
            "instruments_lead_min_median": _nanmedian(inst_leads),
            "grab_lead_min_median": _nanmedian(grab_leads),
            "interface_rms_m_mean": _nanmean(x["interface_rms_m"] for x in rs),
            "interface_max_m_worst": max((x["interface_max_m"] for x in rs), default=math.nan),
            "mae_wio_ml_pct_mean": _nanmean(x["mae_wio_ml_pct"] for x in rs),
            "mae_wio_phys_pct_mean": _nanmean(x["mae_wio_phys_pct"] for x in rs),
            "alarm_raises_sum": counts,
            "n_raise_total_sum": int(sum(x["n_raise_total"] for x in rs)),
        }

    # config A: no ADV-102; detection of visible dump/surge advisories
    a_rows = _rows_where(rows, config="A")
    config_a = {}
    for name in names:
        rs = _rows_where(a_rows, scenario=name)
        if not rs:
            continue
        vis = []
        for x in rs:
            # first visible advisory among ADV-103, ADV-105
            vis.append(x["n_raise_ADV-103"] + x["n_raise_ADV-105"])
        config_a[name] = {
            "n_runs": len(rs),
            "n_with_visible_advisory": sum(1 for v in vis if v > 0),
            "n_raise_ADV-103_sum": int(sum(x["n_raise_ADV-103"] for x in rs)),
            "n_raise_ADV-105_sum": int(sum(x["n_raise_ADV-105"] for x in rs)),
            "n_raise_ADV-102_sum": int(sum(x["n_raise_ADV-102"] for x in rs)),
        }

    alarm_totals_b = {aid: int(sum(r.get(f"n_raise_{aid}", 0) for r in b)) for aid in ALARM_IDS}

    # headline soft-sensor MAE: mean across config B runs (after the per-run warmup)
    mae_ml = _nanmean(r["mae_wio_ml_pct"] for r in b)
    mae_phys = _nanmean(r["mae_wio_phys_pct"] for r in b)
    # also specifically on crossed hazard runs, where carry-over matters most
    mae_ml_haz = _nanmean(r["mae_wio_ml_pct"] for r in crossed_b)
    mae_phys_haz = _nanmean(r["mae_wio_phys_pct"] for r in crossed_b)

    interface_b = [r for r in b if r["scenario"] in ("quiet",) + HAZARD_NAMES + OTHER_NAMES]
    # The proposal RMS target is for tracking when the instruments still fit the
    # model. Foaming, LT drift and DP drift pull the all-scenario mean up; those
    # cases are reported separately.
    track = [r for r in b if r["scenario"] in ("quiet",) + HAZARD_NAMES]
    fault = [r for r in b if r["scenario"] in ("foaming", "level_drift", "dp_drift")]
    return {
        "simulated": True,
        "note": ("All figures are simulated. No field data is claimed. "
                 "Lead time is minutes before true water in oil exceeds 2% "
                 "(an assumed off-spec limit for testing only). "
                 "Instruments-only detection is the first time the water dump "
                 "is at 95% of its 80 m3/h capacity, which is visible on FT-101W. "
                 "Grab-sample detection is the first 2-hourly sample after the limit. "
                 "Configuration B is the headline; configuration A cannot track the interface."),
        "seeds": sorted({int(r["seed"]) for r in rows}),
        "grab_sample_period_h": GRAB_PERIOD_S / H,
        "quiet": {
            "n_runs": len(quiet),
            "hours": quiet_hours,
            "advisories_raised": quiet_raises,
            "false_advisories_per_hour": false_per_hour,
            "false_advisories_per_24h": false_per_24h,
        },
        "hidden_hazard_config_B": {
            "scenarios": list(HAZARD_NAMES),
            "n_runs": len(hazard_b),
            "n_crossed_2pct": n_crossed,
            "twin_ADV-102_detection_rate_before_limit": (twin_hits / n_crossed) if n_crossed else math.nan,
            "instruments_dump_at_capacity_rate_before_limit": (inst_hits / n_crossed) if n_crossed else math.nan,
            "instruments_dump_at_capacity_rate_anytime": (inst_any / n_crossed) if n_crossed else math.nan,
            "grab_sample_rate_before_limit": (grab_hits / n_crossed) if n_crossed else math.nan,
            "grab_sample_rate_anytime": (grab_any / n_crossed) if n_crossed else math.nan,
            "twin_lead_min_median": _nanmedian(_leads(hazard_b)),
            "instruments_lead_min_median": _nanmedian(_leads(hazard_b, "instruments_lead_min")),
            "grab_lead_min_median": _nanmedian(_leads(hazard_b, "grab_lead_min")),
        },
        "soft_sensor_water_in_oil_mae_pct_points": {
            "ml_all_config_B": mae_ml,
            "physics_all_config_B": mae_phys,
            "ml_hidden_hazard_crossed": mae_ml_haz,
            "physics_hidden_hazard_crossed": mae_phys_haz,
        },
        "interface_error_config_B_m": {
            "rms_mean_all": _nanmean(r["interface_rms_m"] for r in interface_b),
            "max_worst_all": max((r["interface_max_m"] for r in interface_b), default=math.nan),
            "rms_mean_quiet_and_hidden_hazard": _nanmean(r["interface_rms_m"] for r in track),
            "max_worst_quiet_and_hidden_hazard": max((r["interface_max_m"] for r in track), default=math.nan),
            "rms_mean_foaming_or_transmitter_fault": _nanmean(r["interface_rms_m"] for r in fault),
            "max_worst_foaming_or_transmitter_fault": max((r["interface_max_m"] for r in fault), default=math.nan),
        },
        "alarm_raises_config_B_sum": alarm_totals_b,
        "per_scenario_config_B": per_scenario,
        "config_A": config_a,
    }


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    # stable column order
    keys = list(rows[0].keys())
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            out = {}
            for k, v in r.items():
                if isinstance(v, float) and math.isnan(v):
                    out[k] = ""
                else:
                    out[k] = v
            w.writerow(out)


def _json_ready(obj):
    if isinstance(obj, dict):
        return {k: _json_ready(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_ready(v) for v in obj]
    if isinstance(obj, float) and math.isnan(obj):
        return None
    return obj


def write_json(summary: dict, rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_json_ready({"summary": summary, "runs": rows}), indent=2) + "\n")


def write_markdown(summary: dict, rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    s = summary
    q = s["quiet"]
    h = s["hidden_hazard_config_B"]
    mae = s["soft_sensor_water_in_oil_mae_pct_points"]
    lines = [
        "# SepTwin evaluation results",
        "",
        s["note"],
        "",
        f"Seeds: {', '.join(str(x) for x in s['seeds'])}. "
        f"Grab-sample interval: {s['grab_sample_period_h']:.0f} h.",
        "",
        "## Quiet running (configuration B)",
        "",
        f"- {q['n_runs']} runs, {q['hours']:.0f} simulated hours.",
        f"- Advisories raised: {q['advisories_raised']}.",
        f"- False advisories per quiet hour: {_fmt(q['false_advisories_per_hour'], 4)}.",
        f"- False advisories per 24 h: {_fmt(q['false_advisories_per_24h'], 3)} "
        "(proposal target: at most one).",
        "",
        "## Hidden-hazard detection (configuration B)",
        "",
        f"Scenarios: {', '.join(h['scenarios'])}. "
        f"{h['n_crossed_2pct']} of {h['n_runs']} runs crossed the 2% water-in-oil limit.",
        "",
        "| Method | Detection rate before the 2% limit | Median lead time (min) |",
        "| --- | --- | --- |",
        f"| Twin ADV-102 | {_fmt(100 * h['twin_ADV-102_detection_rate_before_limit'], 1, ' %')} "
        f"| {_fmt(h['twin_lead_min_median'], 1)} |",
        f"| Instruments only (dump at capacity) | "
        f"{_fmt(100 * h['instruments_dump_at_capacity_rate_before_limit'], 1, ' %')} "
        f"| {_fmt(h['instruments_lead_min_median'], 1)} |",
        f"| 2-hourly grab sample | {_fmt(100 * h['grab_sample_rate_before_limit'], 1, ' %')} "
        f"| {_fmt(h['grab_lead_min_median'], 1)} |",
        "",
        "A negative lead time means the method only saw the off-spec oil after the limit.",
        "",
        "## Soft-sensor water-in-oil MAE (percentage points, configuration B)",
        "",
        f"- ML, all runs: {_fmt(mae['ml_all_config_B'], 3)}",
        f"- Physics correlation, all runs: {_fmt(mae['physics_all_config_B'], 3)}",
        f"- ML, hidden-hazard runs that crossed 2%: {_fmt(mae['ml_hidden_hazard_crossed'], 3)}",
        f"- Physics, hidden-hazard runs that crossed 2%: {_fmt(mae['physics_hidden_hazard_crossed'], 3)}",
        "",
        "## Interface estimation error (configuration B)",
        "",
        f"- Quiet and hidden-hazard runs: mean RMS "
        f"{_fmt(s['interface_error_config_B_m']['rms_mean_quiet_and_hidden_hazard'], 3, ' m')}, "
        f"worst max {_fmt(s['interface_error_config_B_m']['max_worst_quiet_and_hidden_hazard'], 3, ' m')} "
        "(proposal target: RMS at most 0.08 m, maximum at most 0.15 m).",
        f"- Foaming, LT drift and DP drift: mean RMS "
        f"{_fmt(s['interface_error_config_B_m']['rms_mean_foaming_or_transmitter_fault'], 3, ' m')}, "
        f"worst max {_fmt(s['interface_error_config_B_m']['max_worst_foaming_or_transmitter_fault'], 3, ' m')}. "
        "On foaming the twin learns the LT-101 offset and raises ADV-107; on LT drift it marks low confidence; DP drift is only partly absorbed by the DPT-101 bias state and still looks like a water-cut change (planned: periodic zero check or sight-glass and grab-sample cross-check).",
        f"- All config B runs in this campaign: mean RMS "
        f"{_fmt(s['interface_error_config_B_m']['rms_mean_all'], 3, ' m')}, "
        f"worst max {_fmt(s['interface_error_config_B_m']['max_worst_all'], 3, ' m')}.",
        "",
        "## Advisory raise counts by ISA-18.2 id (configuration B, all scenarios in this campaign)",
        "",
        "| Id | Title | Raises |",
        "| --- | --- | --- |",
    ]
    for aid, n in s["alarm_raises_config_B_sum"].items():
        title = RATIONALISATION[aid].title
        lines.append(f"| {aid} | {title} | {n} |")
    lines += ["", "## Per-scenario detail (configuration B)", ""]
    lines.append(
        "| Scenario | Runs | Crossed 2% | Twin detect-before-limit | "
        "Twin lead median (min) | Inst. lead median (min) | Grab lead median (min) | "
        "Interface RMS (m) | MAE ML (pp) | MAE physics (pp) |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for name, d in s["per_scenario_config_B"].items():
        lines.append(
            f"| {name} | {d['n_runs']} | {d['n_crossed_2pct']} | "
            f"{_fmt(100 * d['detection_rate_before_limit'], 1, ' %')} | "
            f"{_fmt(d['twin_lead_min_median'], 1)} | "
            f"{_fmt(d['instruments_lead_min_median'], 1)} | "
            f"{_fmt(d['grab_lead_min_median'], 1)} | "
            f"{_fmt(d['interface_rms_m_mean'], 3)} | "
            f"{_fmt(d['mae_wio_ml_pct_mean'], 3)} | "
            f"{_fmt(d['mae_wio_phys_pct_mean'], 3)} |"
        )
    lines += ["", "### Alarm raises per scenario (configuration B)", ""]
    header = "| Scenario | " + " | ".join(ALARM_IDS) + " | Total |"
    lines.append(header)
    lines.append("| --- | " + " | ".join("---" for _ in ALARM_IDS) + " | --- |")
    for name, d in s["per_scenario_config_B"].items():
        cells = " | ".join(str(d["alarm_raises_sum"][aid]) for aid in ALARM_IDS)
        lines.append(f"| {name} | {cells} | {d['n_raise_total_sum']} |")
    bb = _rows_where(rows, config="B")
    rep = sum(r.get("n_repeat_raises", 0) for r in bb)
    fast = sum(r.get("n_fast_reraises", 0) for r in bb)
    lines += ["", "### Chattering check (configuration B)", "",
              f"Each run holds one event, so an advisory should raise at most once per run. Repeat raises "
              f"(second or later raise of the same advisory in a run): {rep} in {len(bb)} runs. "
              f"Fast re-raises (back within 10 min of its own clear): {fast}."]
    gr = [r for r in bb if r["scenario"] in GOR_NAMES]
    if gr:
        lines += ["", f"Gas-oil ratio change runs (real GOR step up, ramp, step down; not separator faults): "
                  f"{len(gr)} runs, advisories raised {sum(r['n_raise_total'] for r in gr)} "
                  f"(ADV-109 {sum(r.get('n_raise_ADV-109', 0) for r in gr)}, "
                  f"ADV-102 {sum(r.get('n_raise_ADV-102', 0) for r in gr)})."]
    if s["config_A"]:
        lines += [
            "",
            "## Configuration A (no DP transmitter)",
            "",
            "ADV-101 and ADV-102 are not available. Visible symptoms are ADV-103 "
            "(dump at limit or not responding) and ADV-105 (inflow surge).",
            "",
            "| Scenario | Runs | Runs with ADV-103 or ADV-105 | ADV-103 raises | ADV-105 raises | ADV-102 raises |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for name, d in s["config_A"].items():
            lines.append(
                f"| {name} | {d['n_runs']} | {d['n_with_visible_advisory']} | "
                f"{d['n_raise_ADV-103_sum']} | {d['n_raise_ADV-105_sum']} | "
                f"{d['n_raise_ADV-102_sum']} |"
            )
    em = [r for r in _rows_where(rows, config="B") if r["scenario"] in EMULSION_NAMES]
    if em:
        lines += ["", "## Emulsion band (configuration B, simulated)", "",
                  "Band grows from 1.0 h after demulsifier loss (first-order growth, assumed). 'emulsion': the local "
                  "interface sensor reads the band top; 'emulsion_displacer': it is density weighted; "
                  "'emulsion_thin': a 4 cm band that should not alarm.", "",
                  "| Scenario | Runs | True band max (m) | Runs with ADV-108 | First ADV-108 (h, median) | "
                  "Band at ADV-108 (m, median) | Band estimate error after 2.5 h (m) | True oil in water max (%) | "
                  "Twin oil-in-water MAE (pp) | Runs with ADV-109 | First ADV-109 (h, median) |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for name in EMULSION_NAMES:
            rr = [r for r in em if r["scenario"] == name]
            if not rr:
                continue
            t108 = [r["adv108_t_h"] for r in rr if not math.isnan(r["adv108_t_h"])]
            l108 = [r["emul_l_at_adv108_m"] for r in rr if not math.isnan(r["emul_l_at_adv108_m"])]
            t109 = [r["adv109_t_h"] for r in rr if not math.isnan(r.get("adv109_t_h", math.nan))]
            lines.append(
                f"| {name} | {len(rr)} | {_fmt(max(r['emul_true_max_m'] for r in rr), 2)} | {len(t108)} | "
                f"{_fmt(float(np.median(t108)) if t108 else math.nan, 2)} | "
                f"{_fmt(float(np.median(l108)) if l108 else math.nan, 2)} | "
                f"{_fmt(_nanmean(r['emul_est_err_m'] for r in rr), 3)} | "
                f"{_fmt(max(r['oiw_true_max_pct'] for r in rr), 1)} | "
                f"{_fmt(_nanmean(r['oiw_twin_mae_pct'] for r in rr), 2)} | "
                f"{len(t109)} | {_fmt(float(np.median(t109)) if t109 else math.nan, 2)} |")
        others = [r for r in _rows_where(rows, config="B") if r["scenario"] not in EMULSION_NAMES]
        n_false = sum(r.get("n_raise_ADV-108", 0) for r in others)
        lines += ["", f"ADV-108 raises in the {len(others)} non-emulsion runs: {n_false} "
                  "(each one is a false emulsion advisory)."]
        n_false9 = sum(r.get("n_raise_ADV-109", 0) for r in others)
        lines += [f"ADV-109 (oil carry-under) raises in the same {len(others)} non-emulsion runs: {n_false9}."]
    lines += ["", f"Per-run rows are in the CSV written next to this file ({len(rows)} runs).", ""]
    path.write_text("\n".join(lines))


def write_chart(summary: dict, path: Path) -> None:
    """One multi-panel PNG of the headline simulated metrics."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    s = summary
    per = s["per_scenario_config_B"]
    # hazard scenarios first, then others that crossed or have leads
    hazard = list(s["hidden_hazard_config_B"]["scenarios"])
    names = [n for n in hazard if n in per]
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.4))
    fig.suptitle("SepTwin evaluation (all values simulated)", fontsize=13, fontweight="bold")

    # Panel 1: lead times
    ax = axes[0, 0]
    x = np.arange(len(names))
    width = 0.25
    twin = [per[n]["twin_lead_min_median"] for n in names]
    inst = [per[n]["instruments_lead_min_median"] for n in names]
    grab = [per[n]["grab_lead_min_median"] for n in names]
    def _z(vs):
        return [0.0 if (v is None or math.isnan(v)) else v for v in vs]
    ax.axhline(0.0, color="#444", linewidth=0.8)
    ax.bar(x - width, _z(twin), width, label="Twin ADV-102", color="#1f4e79")
    ax.bar(x, _z(inst), width, label="Instruments (dump at capacity)", color="#7a7a7a")
    ax.bar(x + width, _z(grab), width, label="2-hourly grab sample", color="#b57f2a")
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace("_", "\n") for n in names])
    ax.set_ylabel("Median lead time (min)")
    ax.set_title("Lead time before 2% water in oil")
    ax.legend(frameon=False, fontsize=8)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    # annotate n/a where the method never detected
    for i, (a, b, c) in enumerate(zip(twin, inst, grab)):
        for dx, v in ((-width, a), (0.0, b), (width, c)):
            if v is None or math.isnan(v):
                ax.text(x[i] + dx, 1.0, "n/a", ha="center", va="bottom", fontsize=7, color="#444")

    # Panel 2: detection rate
    ax = axes[0, 1]
    h = s["hidden_hazard_config_B"]
    labels = ["Twin\nADV-102", "Instruments\n(dump at capacity)", "2-hourly\ngrab sample"]
    rates = [
        100 * h["twin_ADV-102_detection_rate_before_limit"],
        100 * h["instruments_dump_at_capacity_rate_before_limit"],
        100 * h["grab_sample_rate_before_limit"],
    ]
    colors = ["#1f4e79", "#7a7a7a", "#b57f2a"]
    bars = ax.bar(labels, _z(rates), color=colors)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Detection rate before the limit (%)")
    ax.set_title(f"Hidden-hazard detection rate (n = {h['n_crossed_2pct']} crossed runs)")
    for bar, v in zip(bars, rates):
        if v is None or math.isnan(v):
            continue
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2, f"{v:.0f}%",
                ha="center", va="bottom", fontsize=9)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle=":", alpha=0.6)

    # Panel 3: soft-sensor MAE
    ax = axes[1, 0]
    mae = s["soft_sensor_water_in_oil_mae_pct_points"]
    cats = ["All config B runs", "Hidden-hazard\nruns that crossed 2%"]
    ml_v = [mae["ml_all_config_B"], mae["ml_hidden_hazard_crossed"]]
    ph_v = [mae["physics_all_config_B"], mae["physics_hidden_hazard_crossed"]]
    x = np.arange(len(cats))
    ax.bar(x - 0.18, _z(ml_v), 0.36, label="ML regressor", color="#1f4e79")
    ax.bar(x + 0.18, _z(ph_v), 0.36, label="Physics correlation", color="#7a7a7a")
    ax.set_xticks(x)
    ax.set_xticklabels(cats)
    ax.set_ylabel("MAE (percentage points)")
    ax.set_title("Soft-sensor water-in-oil error")
    ax.legend(frameon=False, fontsize=8)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    for i, (a, b) in enumerate(zip(ml_v, ph_v)):
        if not math.isnan(a):
            ax.text(x[i] - 0.18, a, f"{a:.2f}", ha="center", va="bottom", fontsize=8)
        if not math.isnan(b):
            ax.text(x[i] + 0.18, b, f"{b:.2f}", ha="center", va="bottom", fontsize=8)

    # Panel 4: alarm counts + quiet rate
    ax = axes[1, 1]
    counts = s["alarm_raises_config_B_sum"]
    aids = list(counts.keys())
    vals = [counts[a] for a in aids]
    ax.bar(aids, vals, color="#1f4e79")
    ax.set_ylabel("Raises in this campaign")
    ax.set_title("Advisory raises by ISA-18.2 id (config B)")
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    for i, v in enumerate(vals):
        ax.text(i, v, str(v), ha="center", va="bottom", fontsize=8)
    q = s["quiet"]
    ax.text(0.02, 0.98,
            f"Quiet: {q['advisories_raised']} advisories in {q['hours']:.0f} h\n"
            f"({_fmt(q['false_advisories_per_24h'], 2)} per 24 h)",
            transform=ax.transAxes, va="top", ha="left", fontsize=8,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#ccc"))

    fig.tight_layout(rect=[0, 0.04, 1, 0.96])
    fig.text(0.5, 0.01,
             "Simulated only. 2% water in oil is an assumed off-spec limit for testing. "
             "Positive lead time means the method flagged before that limit.",
             ha="center", fontsize=8, color="#333")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def write_all(rows: list[dict], out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = summarise(rows)
    write_csv(rows, out_dir / "evaluation.csv")
    write_json(summary, rows, out_dir / "evaluation.json")
    write_markdown(summary, rows, out_dir / "evaluation.md")
    write_chart(summary, out_dir / "evaluation.png")
    return summary
