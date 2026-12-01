"""UNIVPM multiphase plant (zenodo.org/records/16978349, CC BY 4.0): real tank level recordings.

Real laboratory plant, WATER AND AIR ONLY (no oil, no interface). Sensor S6 is the water level in
the tank (mm), S2 the inlet water flow (m3/h), S7 the inlet air flow (m3/h), sampled at 10 Hz.
46 normal "working condition" tests (about 3 to 5 minutes each) and 21 "anomaly" tests (7 valve
faults at three severities: a valve is closed by a set angle during the run).

What we run through SepTwin's checks, as done for Cranfield (scripts/real_data_check.py):
  * flat-line rule: 15 identical consecutive samples at the 1 s scan (DataQuality default),
  * noise: first-difference estimate of level noise (compared with the 10 mm assumed for LT-101),
  * spike count: descriptive only (SepTwin has no spike check),
  * foam detector version 1 (fixed ratio) and version 2 (SepTwin default).

Each test is too short for the foam detector (600 s warm-up, 300 s persistence), so the normal tests
are joined into one session by chaining their within-test level steps only (the level jump between two
tests is dropped, the inlet flows are chained as recorded, so operating-point changes stay in and the
inlet-flow excuse can act). The anomaly tests are then replayed one at a time through a copy of the
detector that has learned the normal session. The valve faults are not foam: a foam flag on them is a
false trigger in the foam sense and a "scatter change" detection in the data-quality sense; both views
are reported. The faults are 3 to 6 minutes long, shorter than the 300 s persistence of version 2.
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path

import numpy as np

from ..twin.foam import FoamDetector

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "data/univpm_multiphase_plant/Data"
LT_NOISE_ASSUMED_MM = 10.0     # 0.01 m in septwin/field/instruments.py
FLOW_FLOORS = [0.5, 2.0]       # [water m3/h, air m3/h]: floor for the 10 % change test


def _load(path: Path) -> dict:
    j = json.loads(path.read_text())
    S = j["Sensors"]
    n = min(len(S["S6"]), len(S["S2"]), len(S["S7"]))
    dt = float(j["Simulation"]["sample time"])
    step = max(1, int(round(1.0 / dt)))
    pick = lambda k: np.asarray(S[k][:n], float)[::step]       # what a 1 s scan would read
    return dict(name=path.stem, level=pick("S6"), water=pick("S2"), air=pick("S7"),
                raw_level=np.asarray(S["S6"][:n], float), dt_raw=dt,
                severity=j["Simulation"].get("severity"), anomaly=j["Simulation"].get("anomaly"))


def load_normal() -> list[dict]:
    fs = sorted((BASE / "Working_conditions").glob("working_condition*/working_condition*.json"),
                key=lambda p: int(p.stem.replace("working_condition", "")))
    return [_load(f) for f in fs]


def load_anomalies() -> list[dict]:
    fs = sorted((BASE / "Test_with_anomalies").glob("anomalyVM*/anomalyVM*_*/*.json"))
    order = {"slight": 0, "medium": 1, "severe": 2}
    out = [_load(f) for f in fs]
    return sorted(out, key=lambda r: (str(r["anomaly"]), order.get(str(r["severity"]), 9)))


def flatline_share(x: np.ndarray, n: int = 15) -> float:
    same = np.r_[False, np.diff(x) == 0]
    run = np.zeros(len(x), int)
    for i in range(1, len(x)):
        run[i] = run[i - 1] + 1 if same[i] else 0
    return float((run >= n).mean())


def noise_mm(x: np.ndarray) -> tuple[float, float]:
    d = np.diff(x)
    sd = float(np.std(d) / math.sqrt(2))
    mad = float(1.4826 * np.median(np.abs(d - np.median(d))) / math.sqrt(2))
    return sd, mad


def spike_count(x: np.ndarray, k: float = 6.0) -> int:
    """Descriptive: first differences beyond k x robust sigma. SepTwin has no spike check."""
    d = np.diff(x)
    s = 1.4826 * np.median(np.abs(d - np.median(d))) + 1e-12
    return int((np.abs(d) > k * s).sum())


def _chain(recs: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Chain within-test level steps (join steps dropped) and flows as recorded."""
    lv, fl = [], []
    last = 0.0
    for r in recs:
        d = np.diff(r["level"], prepend=r["level"][0])
        d[0] = 0.0
        lv.append(last + np.cumsum(d))
        last = lv[-1][-1]
        fl.append(np.c_[r["water"], r["air"]])
    return np.concatenate(lv), np.vstack(fl)


def _events(flag) -> int:
    f = np.asarray(flag, int)
    return int(((f[1:] - f[:-1]) == 1).sum() + f[0]) if len(f) else 0


class _V1:
    """Version 1: short-term scatter over a fixed baseline, no persistence."""
    def __init__(self, base: float | None = None):
        self.base, self.short, self.prev = base, None, None
        self.hist = []

    def update(self, x: float) -> float:
        if self.prev is None:
            self.prev = x
            return 1.0
        d = x - self.prev
        self.prev = x
        v = 0.5 * d * d
        self.short = v if self.short is None else self.short + (v - self.short) / 120.0
        if self.base is None:
            self.hist.append(self.short)
            return 1.0
        return math.sqrt(self.short / max(self.base, 1e-12))


def run_all() -> dict:
    normal, anom = load_normal(), load_anomalies()
    res: dict = {"n_normal": len(normal), "n_anomaly": len(anom)}
    # --- noise, flat-line, spikes on normal tests ---
    nz = [noise_mm(r["level"]) for r in normal]
    res["normal_noise_mm"] = dict(
        step_sd_median=float(np.median([a for a, b in nz])), step_sd_p10=float(np.percentile([a for a, b in nz], 10)),
        step_sd_p90=float(np.percentile([a for a, b in nz], 90)),
        mad_sd_median=float(np.median([b for a, b in nz])), assumed_lt_noise_mm=LT_NOISE_ASSUMED_MM,
        level_range_mm=[float(min(r["level"].min() for r in normal)), float(max(r["level"].max() for r in normal))],
        raw_10hz_step_sd_median=float(np.median([noise_mm(r["raw_level"])[0] for r in normal])))
    hours = sum(len(r["level"]) for r in normal) / 3600
    res["normal_hours"] = hours
    res["normal_flatline15_pct"] = 100 * float(np.mean([flatline_share(r["level"]) for r in normal]))
    res["normal_flatline15_max_pct"] = 100 * float(max(flatline_share(r["level"]) for r in normal))
    res["normal_zero_step_pct"] = 100 * float(np.mean(np.concatenate([np.diff(r["level"]) == 0 for r in normal])))
    res["normal_spikes_per_hour"] = float(sum(spike_count(r["level"]) for r in normal) / hours)
    # --- foam on the chained normal session ---
    x, fl = _chain(normal)
    t = len(x)
    v1 = _V1()
    ratios = [v1.update(float(v)) for v in x]
    base1 = float(np.median(v1.hist[600:]))
    v1b = _V1(base1)
    r1 = np.array([v1b.update(float(v)) for v in x])
    f1 = (r1 > 1.8)[600:]
    det2, det2n = FoamDetector(thr_on=1.8, thr_off=1.4, persist_on_s=300.0, persist_off_s=300.0), None
    det2.flow_floor = FLOW_FLOORS
    flag2, exc2 = [], []
    det_nf = FoamDetector(thr_on=1.8, thr_off=1.4, persist_on_s=300.0, persist_off_s=300.0)
    flag_nf = []
    for i, v in enumerate(x):
        flag2.append(det2.update(float(v), 1.0, fl[i]))
        exc2.append(det2.excused)
        flag_nf.append(det_nf.update(float(v), 1.0, None))
    flag2, exc2, flag_nf = np.array(flag2), np.array(exc2), np.array(flag_nf)
    days = (t - 600) / 86400
    res["foam_normal_session"] = dict(
        hours=t / 3600, v1_max_ratio=float(r1[600:].max()), v1_time_pct=100 * float(f1.mean()), v1_events_per_day=_events(f1) / days,
        v2_noflow_time_pct=100 * float(flag_nf.mean()), v2_noflow_events_per_day=_events(flag_nf) / (t / 86400),
        v2_time_pct=100 * float(flag2.mean()), v2_events_per_day=_events(flag2) / (t / 86400),
        v2_excused_pct=100 * float(exc2.mean()))
    # --- anomaly tests through a copy of the warmed detectors ---
    rows = []
    for r in anom:
        d = np.diff(r["level"], prepend=r["level"][0])
        d[0] = 0.0
        xa = np.cumsum(d) + x[-1]
        fa = np.c_[r["water"], r["air"]]
        det = copy.deepcopy(det2)
        det_n = copy.deepcopy(det_nf)
        v = _V1(base1)
        v.short, v.prev = None, float(x[-1])
        ra = np.array([v.update(float(u)) for u in xa])
        fl2 = [det.update(float(u), 1.0, fa[i]) for i, u in enumerate(xa)]
        fln = [det_n.update(float(u), 1.0, None) for u in xa]
        sd, mad = noise_mm(r["level"])
        rows.append(dict(
            test=r["name"], anomaly=r["anomaly"], severity=r["severity"], seconds=len(r["level"]),
            level_start_mm=float(r["level"][:10].mean()), level_end_mm=float(r["level"][-10:].mean()),
            level_swing_mm=float(np.ptp(r["level"])), step_sd_mm=sd, step_mad_mm=mad,
            flatline15_pct=100 * flatline_share(r["level"]), spikes=spike_count(r["level"]),
            max_scatter_ratio=float(ra.max()), v1_time_pct=100 * float((ra > 1.8).mean()),
            v1_flag_ever=bool((ra > 1.8).any()), v2_flag_ever=bool(any(fl2)), v2_noflow_flag_ever=bool(any(fln)),
            water_flow_change_pct=100 * float(abs(r["water"][-20:].mean() - r["water"][:20].mean()) / max(abs(r["water"][:20].mean()), 0.5)),
            air_flow_change_pct=100 * float(abs(r["air"][-20:].mean() - r["air"][:20].mean()) / max(abs(r["air"][:20].mean()), 2.0))))
    res["anomaly_rows"] = rows
    agg = {}
    for sev in ("slight", "medium", "severe"):
        g = [q for q in rows if q["severity"] == sev]
        agg[sev] = dict(n=len(g), v1_flag_ever=sum(q["v1_flag_ever"] for q in g), v2_flag_ever=sum(q["v2_flag_ever"] for q in g),
                        v2_noflow_flag_ever=sum(q["v2_noflow_flag_ever"] for q in g),
                        median_level_swing_mm=float(np.median([q["level_swing_mm"] for q in g])),
                        median_step_sd_mm=float(np.median([q["step_sd_mm"] for q in g])),
                        median_max_ratio=float(np.median([q["max_scatter_ratio"] for q in g])))
    res["anomaly_by_severity"] = agg
    res["anomaly_flatline_any"] = int(sum(q["flatline15_pct"] > 0 for q in rows))
    return res
