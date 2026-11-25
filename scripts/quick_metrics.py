"""Quick simulated metrics for steps 1 to 4 (not the planned evaluation harness).

Usage: .venv/bin/python scripts/quick_metrics.py
"""
import math
import os
import statistics
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from septwin import scenarios as sc  # noqa: E402
from septwin.runner import run, interface_errors, first_time  # noqa: E402
from septwin.twin import ml  # noqa: E402

SEEDS = range(6)


def job(args):
    name, seed = args
    s = sc.quiet(24) if name == "quiet" else sc.CATALOG[name]()
    log = run(s, seed=seed, ml=ml.load(), log_every=10)
    rms, mx = interface_errors(log)
    t2 = first_time(log.t, log.truth["water_in_oil"] > 0.02)
    r = [e for e in log.events if e["event"] == "raise"]
    c = [e["t"] for e in r if e["id"] == "ADV-102"]
    lead = (t2 - c[0]) / 60 if c and not math.isnan(t2) else math.nan
    return name, seed, rms, mx, lead, len(r), s.duration_s / 3600


if __name__ == "__main__":
    names = ["quiet", "surge", "stuck_dump_valve", "sluggish_dump_valve", "slugging"]
    with Pool(min(8, os.cpu_count() or 1)) as p:
        res = p.map(job, [(n, s) for n in names for s in SEEDS])
    print("All values simulated. Config B, water density deliberately 1010 vs 1020 kg/m3.")
    for n in names:
        rows = [r for r in res if r[0] == n]
        rms = [r[2] for r in rows]
        mx = [r[3] for r in rows]
        leads = [r[4] for r in rows if not math.isnan(r[4])]
        line = f"{n:22s} interface RMS {statistics.mean(rms):.3f} m (worst {max(rms):.3f}), max err {max(mx):.3f} m"
        if leads:
            line += f"; ADV-102 lead before 2%: median {statistics.median(leads):.1f} min, min {min(leads):.1f}, max {max(leads):.1f}"
        if n == "quiet":
            hours = sum(r[6] for r in rows)
            line += f"; advisories {sum(r[5] for r in rows)} in {hours:.0f} h = {24 * sum(r[5] for r in rows) / hours:.2f} per 24 h"
        else:
            line += f"; advisories raised per run {statistics.mean(r[5] for r in rows):.1f}"
        print(line)
