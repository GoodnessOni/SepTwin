"""Run and score the real-input scenarios (3W slugs, Volve changes). Simulated plant, simulated twin.

Truth-based classification of alerts (the harness sees plant truth; the twin does not):
  * process alerts  = ADV-101 (interface high), ADV-102 (carry-over predicted), ADV-108 (emulsion),
                      ADV-109 (carry-under);
  * a process alert is FALSE if the true interface never reached 0.80 m (the ADV-101 clear level) and
    true water in oil never exceeded 1% in that run;
  * symptom advisories ADV-103 (dump valve), ADV-105 (inflow surge) and check requests ADV-107,
    ADV-110, ADV-106 are counted and reported but not scored as false: in a slug run the inflow
    really does surge, for example.
"""
from __future__ import annotations

import math
import os
from multiprocessing import Pool

import numpy as np

from ..evaluate import ALARM_IDS, raises, score
from ..runner import run
from ..twin import ml as mlmod

PROCESS_IDS = ("ADV-101", "ADV-102", "ADV-108", "ADV-109")
H_I_FALSE = 0.80
WIO_FALSE = 0.01


def score_real(log, scenario, seed: int, gor_edges: int) -> dict:
    r = score(log, scenario, "B", seed).as_row()
    h_i = log.truth["h_i"]
    wio = log.truth["water_in_oil"]
    after = log.t > 1800.0
    counts = {a: len(raises(log.events, a)) for a in ALARM_IDS}
    supported = bool(h_i[after].max() >= H_I_FALSE or wio[after].max() >= WIO_FALSE)
    n_proc = sum(counts[a] for a in PROCESS_IDS)
    t_first_proc = min([e["t"] for a in PROCESS_IDS for e in raises(log.events, a)], default=math.nan)
    q = log.truth["q_in_m3h"]
    row = dict(
        scenario=scenario.name, seed=seed, duration_h=round(scenario.duration_s / 3600, 2),
        crossed_2pct=r["crossed_2pct"], t_2pct_h=r["t_2pct_h"], twin_lead_min=r["twin_lead_min"],
        instruments_lead_min=r["instruments_lead_min"],
        interface_rms_m=r["interface_rms_m"], interface_max_m=r["interface_max_m"],
        true_h_i_max_m=float(h_i[after].max()), true_wio_max_pct=100 * float(wio[after].max()),
        true_q_in_max_m3h=float(q.max()), true_q_in_min_m3h=float(q.min()),
        process_alerts=n_proc, process_alerts_false=0 if supported else n_proc, truth_supports_process_alert=supported,
        gor_detector_fires=gor_edges, conf_low_frac=r["confidence_low_frac"],
        mae_wio_ml_pct=r["mae_wio_ml_pct"], mae_wio_phys_pct=r["mae_wio_phys_pct"],
        **{f"n_{a}": counts[a] for a in ALARM_IDS})
    row.update({k: v for k, v in getattr(scenario, "meta", {}).items()})
    return row


def run_one(args) -> dict:
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    scenario, seed = args
    model = mlmod.load()
    state = {"prev": False, "edges": 0}

    def cb(m, out, tr):
        g = bool(out.gor_change)
        if g and not state["prev"]:
            state["edges"] += 1
        state["prev"] = g

    try:
        log = run(scenario, dp_fitted=True, seed=seed, ml=model, log_every=10, on_step=cb)
        return score_real(log, scenario, seed, state["edges"])
    except Exception as e:  # keep the campaign going; the failure is reported, not hidden
        row = dict(scenario=scenario.name, seed=seed, run_error=repr(e))
        row.update(getattr(scenario, "meta", {}))
        return row


def run_many(scenarios, seeds, workers: int = 4) -> list[dict]:
    jobs = [(s, int(k)) for s in scenarios for k in seeds]
    if workers <= 1:
        return [run_one(j) for j in jobs]
    with Pool(workers) as p:
        return p.map(run_one, jobs, chunksize=1)
