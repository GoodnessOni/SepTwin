"""Run SepTwin's data-quality checks and LT-101 foam detector on REAL public data.

Real data used (see data/README.md for links and licences):
  * Cranfield PRONTO benchmark (2017 tests): three-phase separator level LI502 (%), 1 Hz.
  * Cranfield 2015 benchmark (Ruiz-Carcel et al.): LI504 three-phase separator gas-liquid
    level (%), LI405 top separator level (m), 1 Hz.
  * Petrobras 3W v2.0.0: real well pressure and temperature tags, 1 Hz.
  * Equinor Volve: daily well production volumes.
None of these vessels had foam, so every foam flag on them is a false trigger.
None has an oil-water interface reading, so interface accuracy cannot be tested here.
Writes results/real_data_check.md and .json.
"""
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from septwin.twin.foam import FoamDetector  # noqa: E402

D = ROOT / "data"


def series():
    out, seen = [], set()
    for f in sorted(glob.glob(str(D / "cranfield_pronto/PRONTO benchmark case study/*/*/Process Data/*.csv"))):
        d = pd.read_csv(f, skiprows=2, low_memory=False).rename(columns=lambda c: c.strip())
        lv = pd.to_numeric(d["Water level"], errors="coerce").to_numpy()
        p = Path(f)
        if p.name in seen:          # several PRONTO tests share one day file
            continue
        seen.add(p.name)
        fl = np.c_[pd.to_numeric(d["Air In1"], errors="coerce"), pd.to_numeric(d["Water In1"], errors="coerce")]
        out.append(("PRONTO " + p.name, "LI502 (%)", lv, fl, [10.0, 0.5]))
    for f in sorted(glob.glob(str(D / "cranfield_2015_benchmark/CVACaseStudy/*.mat"))):
        m = sio.loadmat(f)
        for k, v in m.items():
            if k.startswith("_") or v.ndim != 2 or v.shape[1] < 23:
                continue
            fl = v[:, [7, 8]].astype(float)            # FT305 inlet air, FT104 inlet water
            out.append((f"Cranfield2015 {k}", "LI504 (%)", v[:, 18].astype(float), fl, [0.005, 0.5]))
            out.append((f"Cranfield2015 {k}", "LI405 (m)", v[:, 10].astype(float), fl, [0.005, 0.5]))
    return out


def v1_flag(x):
    """Version 1 rule: 120 s scatter above 1.8 times the normal scatter, no persistence.
    The normal scatter is taken as the median over the file (real data has no design noise)."""
    d = np.diff(x, prepend=x[0])
    j = pd.Series(0.5 * d * d).ewm(alpha=1 / 120).mean().to_numpy() ** 0.5
    base = np.nanmedian(j[600:]) if len(j) > 1200 else np.nanmedian(j)
    return j / max(base, 1e-12) > 1.8


def v2_flag(x, flows=None, floors=None):
    """Version 2 with the SepTwin defaults (thr 1.8 on, 1.4 off, 300 s persistence)."""
    det = FoamDetector(thr_on=1.8, thr_off=1.4, persist_on_s=300.0, persist_off_s=300.0)
    det.flow_floor = floors
    flag, exc = [], []
    for i, v in enumerate(x):
        flag.append(det.update(float(v), 1.0, None if flows is None else flows[i]))
        exc.append(det.excused)
    return np.array(flag), np.array(exc)


def events(flag):
    f = np.asarray(flag, int)
    return int(((f[1:] - f[:-1]) == 1).sum() + f[0])


def flatline(x, n=15):
    same = np.r_[False, np.diff(x) == 0]
    run = np.zeros(len(x), int)
    for i in range(1, len(x)):
        run[i] = run[i - 1] + 1 if same[i] else 0
    return run >= n


def main():
    res = {"foam": [], "flatline": [], "noise": [], "three_w": [], "volve": {}}
    S = series()
    for name, tag, x, flows, floors in S:
        ok = np.isfinite(x)
        x, flows = x[ok], flows[ok]
        if len(x) < 1800:
            continue
        hours = len(x) / 3600
        row = {"set": name, "tag": tag, "hours": round(hours, 2)}
        f1 = v1_flag(x)
        row["v1_time_pct"] = round(100 * f1[600:].mean(), 1)
        row["v1_events_per_day"] = round(events(f1[600:]) / hours * 24, 1)
        f2, _ = v2_flag(x)
        row["v2_no_flow_time_pct"] = round(100 * f2.mean(), 1)
        row["v2_no_flow_events_per_day"] = round(events(f2) / hours * 24, 1)
        f3, ex = v2_flag(x, flows, floors)
        row["v2_time_pct"] = round(100 * f3.mean(), 1)
        row["v2_events_per_day"] = round(events(f3) / hours * 24, 1)
        row["v2_excused_blind_pct"] = round(100 * ex.mean(), 1)
        res["foam"].append(row)
        fl = flatline(x)
        d = np.diff(x)
        res["flatline"].append({"set": name, "tag": tag, "flatline15_pct": round(100 * fl.mean(), 1),
                                "zero_step_pct": round(100 * np.mean(d == 0), 1)})
        res["noise"].append({"set": name, "tag": tag,
                             "step_sd": float(np.std(d) / math.sqrt(2)),
                             "step_mad_sd": float(1.4826 * np.median(np.abs(d - np.median(d))) / math.sqrt(2)),
                             "range": float(np.ptp(x))})
    # Petrobras 3W real well tags
    for f in sorted(glob.glob(str(D / "petrobras_3w/*.parquet"))):
        d = pd.read_parquet(f)
        for tag in ("P-PDG", "P-TPT", "T-TPT", "P-MON-CKP", "T-JUS-CKP"):
            if tag not in d or d[tag].isna().all():
                continue
            x = d[tag].to_numpy(float)
            ok = np.isfinite(x)
            res["three_w"].append({"file": Path(f).name, "tag": tag, "missing_pct": round(100 * (1 - ok.mean()), 1),
                                   "flatline15_pct": round(100 * flatline(x[ok]).mean(), 1)})
    # Volve daily
    v = pd.read_parquet(D / "volve_production/data/Volve_production_data/Daily_Production_Data.parquet")
    v.columns = ["row"] + list(v.iloc[0, 1:])      # first row holds the header in this copy
    v = v.iloc[1:]
    vv = pd.DataFrame({"well": v["NPD_WELL_BORE_NAME"],
                       "oil": pd.to_numeric(v["BORE_OIL_VOL"], errors="coerce"),
                       "wat": pd.to_numeric(v["BORE_WAT_VOL"], errors="coerce")}).dropna()
    vv = vv[(vv.oil + vv.wat) > 0]
    vv["wc"] = vv.wat / (vv.oil + vv.wat)
    per = []
    for w, g in vv.groupby("well"):
        if len(g) < 30:
            continue
        dwc = g.wc.diff().abs().dropna()
        per.append({"well": w, "days": len(g), "wc_median": round(g.wc.median(), 3),
                    "abs_daily_wc_change_median": round(dwc.median(), 4),
                    "abs_daily_wc_change_p95": round(dwc.quantile(0.95), 4),
                    "repeated_value_days_pct": round(100 * (g.wc.diff() == 0).mean(), 1)})
    res["volve"] = per
    (ROOT / "results/real_data_check.json").write_text(json.dumps(res, indent=1))
    write_md(res)
    return res


def _tab(rows, keys):
    out = ["| " + " | ".join(keys) + " |", "|" + " --- |" * len(keys)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(k, "")) for k in keys) + " |")
    return "\n".join(out)


def write_md(res):
    F = res["foam"]
    tot_h = sum(r["hours"] for r in F)
    def agg(k):
        return round(sum(r[k] * r["hours"] for r in F) / tot_h, 1)
    def ev(k):
        return round(sum(r[k] * r["hours"] / 24 for r in F) / tot_h * 24, 1)
    md = ["# SepTwin checks on REAL public data", "",
          "Generated by scripts/real_data_check.py. All series are real measurements from test rigs or fields with NO foam,",
          "so every foam flag is a false trigger. None has an oil-water interface reading, so interface accuracy is NOT tested here.", "",
          f"## Foam detector on real separator levels ({len(F)} series, {tot_h:.1f} h)", "",
          f"- Version 1 (fixed 1.8x rule): flagged {agg('v1_time_pct')} % of the time, {ev('v1_events_per_day')} triggers per day.",
          f"- Version 2 without the inlet-flow excuse: {agg('v2_no_flow_time_pct')} % of the time, {ev('v2_no_flow_events_per_day')} triggers per day.",
          f"- Version 2 (SepTwin default): {agg('v2_time_pct')} % of the time, {ev('v2_events_per_day')} triggers per day;",
          f"  but the detector was excused (blind) {agg('v2_excused_blind_pct')} % of the time because these test programmes change the inlet flows every few minutes.", "",
          _tab(F, ["set", "tag", "hours", "v1_time_pct", "v1_events_per_day", "v2_no_flow_time_pct", "v2_time_pct", "v2_events_per_day", "v2_excused_blind_pct"]), "",
          "## Flat-line check (15 identical samples) on real level tags", "",
          _tab(res["flatline"], ["set", "tag", "flatline15_pct", "zero_step_pct"]), "",
          "## Level noise seen on real tags (first-difference estimate)", "",
          _tab([{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in res["noise"]], ["set", "tag", "step_sd", "step_mad_sd", "range"]), "",
          "## Petrobras 3W real well tags: missing and flat-line", "",
          _tab(res["three_w"], ["file", "tag", "missing_pct", "flatline15_pct"]), "",
          "## Equinor Volve daily water cut (real, likely allocated)", "",
          _tab(res["volve"], ["well", "days", "wc_median", "abs_daily_wc_change_median", "abs_daily_wc_change_p95", "repeated_value_days_pct"]), ""]
    (ROOT / "results/real_data_check.md").write_text("\n".join(md))
    print("\n".join(md[:12]))


if __name__ == "__main__":
    main()
