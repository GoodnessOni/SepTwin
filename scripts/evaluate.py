#!/usr/bin/env python3
"""Run the SepTwin evaluation campaign and write results plus a chart.

Usage:
  OMP_NUM_THREADS=1 .venv/bin/python scripts/evaluate.py
  OMP_NUM_THREADS=1 .venv/bin/python scripts/evaluate.py --quick

All numbers are simulated. The script does not invent metrics: every figure
comes from a logged plant-and-twin run.
"""
import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from septwin.evaluate import (  # noqa: E402
    ALL_EVAL_NAMES, DEFAULT_SEEDS, run_campaign, write_all,
)


def main():
    p = argparse.ArgumentParser(description="SepTwin simulated evaluation harness")
    p.add_argument("--out", type=Path, default=ROOT / "results",
                   help="Directory for evaluation.csv, .json, .md and .png")
    p.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    p.add_argument("--quick", action="store_true",
                   help="Short smoke run: 1 seed, 2 h quiet, surge and stuck valve only")
    args = p.parse_args()

    if args.quick:
        seeds = (0,)
        names = ("quiet", "surge", "stuck_dump_valve")
        quiet_hours = 2.0
        configs = ("B",)
    else:
        seeds = DEFAULT_SEEDS
        names = ALL_EVAL_NAMES
        quiet_hours = 24.0
        configs = ("B", "A")

    print("SepTwin evaluation (all values simulated)")
    print(f"  scenarios: {', '.join(names)}")
    print(f"  seeds: {list(seeds)}  configs: {list(configs)}  quiet hours: {quiet_hours}")
    print(f"  workers: {args.workers}")
    rows = run_campaign(seeds=seeds, names=names, configs=configs,
                        quiet_hours=quiet_hours, workers=args.workers)
    summary = write_all(rows, args.out)
    q = summary["quiet"]
    h = summary["hidden_hazard_config_B"]
    mae = summary["soft_sensor_water_in_oil_mae_pct_points"]
    print(f"Wrote {len(rows)} runs to {args.out}")
    print(f"  Quiet: {q['advisories_raised']} advisories in {q['hours']:.0f} h "
          f"({q['false_advisories_per_24h']:.3f} per 24 h)")
    print(f"  Twin ADV-102 detection rate before 2% limit: "
          f"{100 * h['twin_ADV-102_detection_rate_before_limit']:.1f}% "
          f"(median lead {h['twin_lead_min_median']:.1f} min)")
    print(f"  Water-in-oil MAE, all config B: ML {mae['ml_all_config_B']:.3f} pp, "
          f"physics {mae['physics_all_config_B']:.3f} pp")
    print(f"  Chart: {args.out / 'evaluation.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
