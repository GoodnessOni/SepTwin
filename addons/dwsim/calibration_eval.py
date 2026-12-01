"""Before/after the DWSIM calibration profile on the carry-over set (all simulated).

Carry-over set: surge and stuck dump valve, seeds 0 to 5 (the 12 hidden-hazard runs), plus quiet
running (6 h, seeds 0 to 5) for false advisories. Two plants: the design plant, and a plant whose
fluid follows DWSIM (oil 828 kg/m3, brine 1018 kg/m3, separator gas ratio 39.7 Sm3/m3).
Writes results/calibration_eval.json (the .md beside it is written by hand from it).   python addons/dwsim/calibration_eval.py
"""
from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

SEEDS = (0, 1, 2, 3, 4, 5)
SCEN = ("surge", "stuck_dump_valve", "quiet6")
WARMUP = 1800.0


def _plant(kind):
    from septwin.params import VESSEL
    if kind == "design":
        return VESSEL
    d = json.loads((ROOT / "results" / "dwsim_flash.json").read_text())
    m = d["immiscible"]["metrics"]
    return replace(VESSEL, rho_oil=m["sep_oil_density"],
                   rho_water=d["brine_density_kg_m3_TEOS10_at_separator"]["SA_35_g_per_kg"],
                   gor_sm3_per_m3=m["gor_sep_per_sep_oil"])


def _job(args):
    plant_kind, prof_name, scen, seed = args
    import numpy as np
    from septwin import scenarios as sc
    from septwin.addons.calibration import PROFILES, make_twin
    from septwin.demo.session import shared_ml
    from septwin.field.inflow import InflowProfile
    from septwin.field.instruments import InstrumentConfig
    from septwin.field.station import Station
    from septwin.twin.alarms import AlarmEngine
    from septwin.twin.model import TwinConfig
    spec = sc.quiet(6) if scen == "quiet6" else getattr(sc, scen)()
    inflow = InflowProfile(spec.base_q_m3h, spec.base_wc, variation=spec.variation,
                           events=list(spec.events), seed=seed)
    st = Station(inflow, list(spec.faults), InstrumentConfig(dp_fitted=True, noisy=True, seed=seed),
                 p=_plant(plant_kind))
    tw = make_twin(TwinConfig(), shared_ml(), PROFILES[prof_name]() if prof_name != "none" else None)
    tw.alarms = AlarmEngine(tw)
    adv102 = cross = None
    raised = []
    errs = []
    low = 0
    shown = set()
    while st.t < spec.duration_s:
        m = st.step()
        o = tw.step(m)
        tr = st.truth
        vis = {a["id"] for a in tw.alarms.visible()}
        raised += [(m.t, a) for a in vis - shown]
        shown = vis
        if adv102 is None and "ADV-102" in vis:
            adv102 = m.t
        if cross is None and tr.water_in_oil > 0.02:
            cross = m.t
        if m.t > WARMUP:
            errs.append(o.h_i - tr.h_i)
        low += o.confidence == "low"
    e = np.asarray(errs)
    return {"plant": plant_kind, "profile": prof_name, "scenario": scen, "seed": seed,
            "adv102_s": adv102, "cross_s": cross,
            "lead_min": (cross - adv102) / 60 if (adv102 is not None and cross is not None and adv102 <= cross) else None,
            "detected_before_limit": bool(adv102 is not None and cross is not None and adv102 <= cross),
            "rms_m": float(np.sqrt(np.mean(e ** 2))), "max_m": float(np.max(np.abs(e))),
            "bias_m": float(np.mean(e)), "advisories_raised": len(raised),
            "raised_ids": sorted({a for _, a in raised}), "low_conf_s": int(low)}


def main():
    jobs = [(pk, pr, s, sd) for pk in ("design", "dwsim") for pr in ("none", "dwsim-oil-gor", "dwsim-oil-gor-water")
            for s in SCEN for sd in SEEDS]
    with Pool(int(os.environ.get("SEPTWIN_JOBS", "7"))) as pool:
        rows = pool.map(_job, jobs)
    summ = {}
    for pk in ("design", "dwsim"):
        for pr in ("none", "dwsim-oil-gor", "dwsim-oil-gor-water"):
            haz = [r for r in rows if r["plant"] == pk and r["profile"] == pr and r["scenario"] != "quiet6"]
            q = [r for r in rows if r["plant"] == pk and r["profile"] == pr and r["scenario"] == "quiet6"]
            crossed = [r for r in haz if r["cross_s"] is not None]
            leads = sorted(r["lead_min"] for r in crossed if r["lead_min"] is not None)
            med = leads[len(leads) // 2] if len(leads) % 2 else (sum(leads[len(leads)//2-1:len(leads)//2+1]) / 2 if leads else math.nan)
            summ[f"{pk}/{pr}"] = {
                "crossed": len(crossed), "detected_before_limit": sum(r["detected_before_limit"] for r in crossed),
                "lead_min_median": round(med, 1), "lead_min_min": round(min(leads), 1) if leads else None,
                "rms_mean_m": round(sum(r["rms_m"] for r in haz + q) / len(haz + q), 3),
                "max_worst_m": round(max(r["max_m"] for r in haz + q), 3),
                "bias_quiet_mean_m": round(sum(r["bias_m"] for r in q) / len(q), 3),
                "quiet_advisories_36h": sum(r["advisories_raised"] for r in q),
                "quiet_ids": sorted({a for r in q for a in r["raised_ids"]}),
                "low_conf_s_total": sum(r["low_conf_s"] for r in haz + q)}
    out = {"rows": rows, "summary": summ, "seeds": SEEDS}
    (ROOT / "results" / "calibration_eval.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
