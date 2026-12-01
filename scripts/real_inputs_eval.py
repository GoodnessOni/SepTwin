#!/usr/bin/env python3
"""Wire the three real public data sets into SepTwin's evaluation and write results/real_inputs_eval.md.

  1. Petrobras 3W real severe-slugging traces -> slug period, waveform -> inflow disturbance.
  2. Equinor Volve real daily water cut and gas-oil ratio changes -> step/ramp scenarios.
  3. UNIVPM real tank-level recordings -> data-quality and foam checks (as done for Cranfield).

Usage: OMP_NUM_THREADS=1 .venv/bin/python scripts/real_inputs_eval.py [--workers 4] [--quick]
All plant and twin numbers are simulated. None of the data has an oil-water interface reading.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from septwin.realdata import evalreal, replay, threew, univpm, volve  # noqa: E402
from septwin.realdata import report  # noqa: E402


def gas_sweep(tpls, seeds, workers):
    """Slug (+60 m3/h) with the gas-oil ratio lowered by 3, 5, 10% x waveform (15% is in the main set)."""
    scn = [replay.slug_only(t, 60.0, gas_frac=g) for t in tpls for g in (0.03, 0.05, 0.10)]
    return evalreal.run_many(scn, seeds, workers)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--quick", action="store_true", help="1 seed, fewer scenarios (smoke test)")
    ap.add_argument("--skip-sim", action="store_true", help="only the UNIVPM data-quality part")
    ap.add_argument("--gas-sweep-only", action="store_true", help="add the gas amplitude sweep to an existing JSON and rewrite the markdown")
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    a = ap.parse_args()
    seeds_slug = (0,) if a.quick else (0, 1, 2, 3, 4, 5)
    seeds_volve = (0,) if a.quick else (0, 1, 2)
    a.out.mkdir(exist_ok=True)
    t0 = time.time()
    res = {"seeds_slug": list(seeds_slug), "seeds_volve": list(seeds_volve)}

    tpls = threew.load_templates()
    if a.gas_sweep_only:
        res = json.loads((a.out / "real_inputs_eval.json").read_text())
        res["slug_gas_sweep"] = gas_sweep(tpls, seeds_slug, a.workers)
        (a.out / "real_inputs_eval.json").write_text(json.dumps(res, indent=1, default=str))
        (a.out / "real_inputs_eval.md").write_text(report.markdown(res))
        print("gas sweep added", round(time.time() - t0), "s")
        return
    res["templates"] = [dict(name=t.name, source=t.source, tag=t.tag, period_s=t.period_s, rel_pp=t.rel_pp,
                             n_cycles=t.n_cycles_found, mean_shape=t.peak_to_mean, fwhm_frac=t.fwhm_frac,
                             shape=[round(float(x), 3) for x in t.shape[::8]]) for t in tpls]
    ch = volve.daily_changes()
    summ = volve.summary(ch)
    res["volve_summary"] = summ

    if not a.skip_sim:
        slug_scn = []
        for t in tpls:
            for amp in ((60.0,) if a.quick else (30.0, 60.0, 90.0)):
                slug_scn.append(replay.slug_only(t, amp))
            slug_scn.append(replay.slug_only(t, 60.0, gas_frac=0.15))
        haz_scn = [replay.slug_with_hazard(t, amp, h) for t in tpls for amp in ((30.0,) if a.quick else (30.0, 60.0))
                   for h in ("surge", "stuck")]
        res["slug_only"] = evalreal.run_many(slug_scn, seeds_slug, a.workers)
        print("slug-only done", round(time.time() - t0), "s", flush=True)
        res["slug_gas_sweep"] = gas_sweep(tpls, seeds_slug, a.workers)
        (a.out / "real_inputs_eval.partial.json").write_text(json.dumps(res, indent=1, default=str))
        # baselines: the same hazards without slugs, same seeds (existing scenarios)
        from septwin import scenarios as sc
        res["baseline_hazard"] = evalreal.run_many([sc.surge(), sc.stuck_dump_valve(), sc.slugging_flow(), sc.quiet(4.0)],
                                                   seeds_slug, a.workers)
        res["slug_hazard"] = evalreal.run_many(haz_scn, seeds_slug, a.workers)
        print("slug-hazard done", round(time.time() - t0), "s", flush=True)
        (a.out / "real_inputs_eval.partial.json").write_text(json.dumps(res, indent=1, default=str))
        vs = volve.build_scenarios(summ)
        if a.quick:
            vs = [s for s in vs if s.name in ("volve_wc_p95_up", "volve_gor_p95_up")]
        res["volve"] = evalreal.run_many(vs, seeds_volve, a.workers)
        # compression stress: worst real water-cut days at 48 x
        fast = [s for s in volve.build_scenarios(summ, volve.RAMP_H_FAST)
                if "worst" in s.name and s.name.startswith("volve_wc")]
        if a.quick:
            fast = fast[:1]
        for s in fast:
            s.name += "_fast"
        res["volve_fast"] = evalreal.run_many(fast, seeds_volve, a.workers)
        print("volve done", round(time.time() - t0), "s", flush=True)
    res["univpm"] = univpm.run_all()
    res["elapsed_s"] = round(time.time() - t0)
    a.out.mkdir(exist_ok=True)
    (a.out / "real_inputs_eval.json").write_text(json.dumps(res, indent=1, default=str))
    (a.out / "real_inputs_eval.md").write_text(report.markdown(res))
    print("wrote", a.out / "real_inputs_eval.md")


if __name__ == "__main__":
    main()
