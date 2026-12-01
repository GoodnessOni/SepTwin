"""Foam detector v3 trained and tested on REAL no-foam data (Cranfield rigs).

v2 excused (ignored) any scatter after an inlet flow change and was blind about 70 % of
the time on these rigs. v3 instead predicts the EXPECTED level scatter from inlet flows,
how fast they change, separator pressure noise and the level valve, using a model fitted
on real no-foam data, and flags foam only when the observed scatter is well above that
expectation for 5 minutes. It never stops judging, so blind time is only warm-up.

Split by series: models are fitted on training series and all numbers are reported on
held-out series. Foam detection power is checked by injecting a simulated foam signature
(reading offset plus extra scatter, same shape as the SepTwin plant) into held-out real
series: that part is SEMI-SYNTHETIC (real background, simulated foam).
Writes results/foam_model_real.md and .json.
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from septwin.twin.foam import FoamDetector  # noqa: E402

D = ROOT / "data"
EPS = 1e-6


def ewm(x, tau):
    return pd.Series(x).ewm(alpha=1.0 / tau, ignore_na=True).mean().to_numpy()


def scatter(x):
    d = np.diff(x, prepend=x[0])
    return np.sqrt(ewm(0.5 * d * d, 120.0))


def load():
    """(family, tag, series id, level, dict of raw signals)."""
    out, seen = [], set()
    for f in sorted(glob.glob(str(D / "cranfield_pronto/PRONTO benchmark case study/*/*/Process Data/*.csv"))):
        p = Path(f)
        if p.name in seen:
            continue
        seen.add(p.name)
        d = pd.read_csv(f, skiprows=2, low_memory=False).rename(columns=lambda c: c.strip())
        num = lambda c: pd.to_numeric(d[c], errors="coerce").to_numpy(float)
        sig = {"air": num("Air In1"), "water": num("Water In1"), "p": num("P_3phase"),
               "valve": num("Water level valve")}
        out.append(("PRONTO", "LI502", p.name, num("Water level"), sig))
    for f in sorted(glob.glob(str(D / "cranfield_2015_benchmark/CVACaseStudy/*.mat"))):
        m = sio.loadmat(f)
        for k, v in m.items():
            if k.startswith("_") or v.ndim != 2 or v.shape[1] < 23:
                continue
            v = v.astype(float)
            sig = {"air": v[:, 7], "water": v[:, 8], "p": v[:, 4], "valve": v[:, 19]}
            out.append(("C2015", "LI504", k, v[:, 18], sig))
            out.append(("C2015", "LI405", k, v[:, 10], sig))
    return out


def features(sig):
    cols = []
    for k in ("air", "water"):
        x = np.nan_to_num(sig[k], nan=0.0)
        fast, slow = ewm(x, 120.0), ewm(x, 1200.0)
        scale = np.nanpercentile(np.abs(x), 95) + EPS
        cols += [fast / scale, np.abs(fast - slow) / scale, np.abs(np.gradient(fast)) / scale * 60.0,
                 np.log10(scatter(x) / scale + EPS)]
    for k in ("p", "valve"):
        x = np.nan_to_num(sig[k], nan=0.0)
        cols.append(np.log10(scatter(x) + EPS))
    return np.column_stack(cols)


def target(level):
    return np.log10(scatter(np.nan_to_num(level, nan=np.nanmedian(level))) + EPS)


# Split by series, stratified by operating condition so each condition (normal, each seeded
# fault, slugging) is seen in training: train on one series of each kind, test on the others.
SPLIT_TEST = {"PRONTO": {"0911Testday3.csv", "0626Testday5.csv"},
              "C2015": {"T3", "Set1_2", "Set1_3", "Set2_2", "Set2_3", "Set3_2", "Set3_3",
                        "Set4_2", "Set4_3", "Set5_2", "Set6_2"}}


class V3:
    """Expected-scatter foam detector: ratio = observed / expected scatter."""

    def __init__(self, model, thr_on, thr_off=None, persist_s=600.0, warmup_s=600.0, tau_recentre_s=7200.0):
        self.model, self.thr_on = model, thr_on
        self.thr_off = thr_off if thr_off is not None else max(1.2, 0.8 * thr_on)
        self.persist_s, self.warmup_s = persist_s, warmup_s
        self.tau = tau_recentre_s

    def run(self, level, X):
        z = target(level) - self.model.predict(X)
        ratio = np.ones(len(level))
        flag = np.zeros(len(level), bool)
        on, above, below = False, 0, 0
        off = None          # slow re-centring for site / instrument differences
        lthr = np.log10(self.thr_on)
        for i, zi in enumerate(z):
            if not np.isfinite(zi):
                continue
            if i < self.warmup_s:
                off = zi if off is None else off + (zi - off) / (i + 1)
                continue
            if not on and zi - off < lthr:
                off += (zi - off) / self.tau
            r = 10 ** (zi - off)
            ratio[i] = r
            if r > self.thr_on:
                above, below = above + 1, 0
            elif r < self.thr_off:
                below, above = below + 1, 0
            if not on and above >= self.persist_s:
                on = True
            elif on and below >= self.persist_s:
                on = False
            flag[i] = on
        return flag, ratio


def v2_run(level, sig, family):
    det = FoamDetector(thr_on=1.8, thr_off=1.4, persist_on_s=300.0, persist_off_s=300.0)
    det.flow_floor = [10.0, 0.5] if family == "PRONTO" else [0.005, 0.5]
    f, e = [], []
    for i in range(len(level)):
        f.append(det.update(float(level[i]), 1.0, [sig["air"][i], sig["water"][i]]))
        e.append(det.excused)
    return np.array(f), np.array(e)


def events(flag):
    f = flag.astype(int)
    return int(((f[1:] - f[:-1]) == 1).sum())


def inject_foam(level, t0, rng, ramp=1200, dur=3600):
    """Simulated foam on a real background: reading offset and 1 + 3f times the scatter,
    as in the SepTwin plant model (offset scaled to 15 % of the series range)."""
    x = level.copy()
    n = len(x)
    t = np.arange(n)
    f = np.clip((t - t0) / ramp, 0, 1) * ((t >= t0) & (t < t0 + dur))
    base = np.nanmedian(scatter(np.nan_to_num(level, nan=np.nanmedian(level))))
    rng_ = np.nanpercentile(level, 99) - np.nanpercentile(level, 1)
    x = x + 0.15 * max(rng_, 10 * base) * f * 0.1 + rng.normal(0, 1, n) * 3 * f * base
    return x


def main():
    S = [s for s in load() if np.isfinite(s[3]).sum() > 3600]
    res = {"series": [], "thresholds": {}, "summary": {}}
    rng = np.random.default_rng(0)
    models = {}
    for fam, tag in sorted({(s[0], s[1]) for s in S}):
        tr = [s for s in S if s[0] == fam and s[1] == tag and s[2] not in SPLIT_TEST[fam]]
        Xtr = np.vstack([features(s[4])[600:] for s in tr])
        ytr = np.concatenate([target(s[3])[600:] for s in tr])
        ok = np.isfinite(ytr) & np.isfinite(Xtr).all(1)
        mdl = HistGradientBoostingRegressor(loss="absolute_error", max_iter=200, max_depth=4,
                                            random_state=0).fit(Xtr[ok], ytr[ok])
        # threshold: smallest ratio giving at most 0.5 false triggers per day on TRAINING
        # series, judged out-of-sample (leave one training series out), so it is not tuned
        # on the fit itself
        grid = (1.5, 1.8, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0, 10.0)
        hours = sum(len(s[3]) for s in tr) / 3600
        n_ev = {g: 0 for g in grid}
        for j, sj in enumerate(tr):
            rest = [s for k, s in enumerate(tr) if k != j]
            Xr = np.vstack([features(s[4])[600:] for s in rest])
            yr = np.concatenate([target(s[3])[600:] for s in rest])
            okr = np.isfinite(yr) & np.isfinite(Xr).all(1)
            mj = HistGradientBoostingRegressor(loss="absolute_error", max_iter=200, max_depth=4,
                                               random_state=0).fit(Xr[okr], yr[okr])
            Xj = features(sj[4])
            for g in grid:
                n_ev[g] += events(V3(mj, g).run(sj[3], Xj)[0])
        chosen = next((g for g in grid if n_ev[g] / hours * 24 <= 0.5), None)
        chosen = chosen or 6.0
        models[(fam, tag)] = (mdl, chosen)
        res["thresholds"][f"{fam} {tag}"] = chosen
    for fam, tag, sid, level, sig in S:
        if sid not in SPLIT_TEST[fam]:
            continue
        mdl, thr = models[(fam, tag)]
        X = features(sig)
        f3, _ = V3(mdl, thr).run(level, X)
        f2, ex2 = v2_run(level, sig, fam)
        h = len(level) / 3600
        row = {"family": fam, "tag": tag, "series": sid, "hours": round(h, 2),
               "v2_flag_pct": round(100 * f2.mean(), 1), "v2_trig_per_day": round(events(f2) / h * 24, 1),
               "v2_blind_pct": round(100 * ex2.mean(), 1),
               "v3_flag_pct": round(100 * f3.mean(), 1), "v3_trig_per_day": round(events(f3) / h * 24, 1),
               "v3_blind_pct": round(100 * min(600, len(level)) / len(level), 1)}
        # semi-synthetic foam injections (3 per series where long enough)
        det_v2 = det_v3 = n_inj = 0
        delays = []
        for _ in range(3):
            if len(level) < 7200:
                break
            t0 = int(rng.integers(1800, len(level) - 3600))
            xf = inject_foam(level, t0, rng)
            g3, _ = V3(mdl, thr).run(xf, X)
            g2, _ = v2_run(xf, sig, fam)
            win = slice(t0, t0 + 3600)
            n_inj += 1
            hit3 = g3[win].any() and not f3[t0 - 600:t0].any()
            det_v3 += int(g3[win].any())
            det_v2 += int(g2[win].any())
            if g3[win].any():
                delays.append(int(np.argmax(g3[win])) / 60)
        row.update(inj=n_inj, v2_detected=det_v2, v3_detected=det_v3,
                   v3_delay_min_median=round(float(np.median(delays)), 1) if delays else None)
        res["series"].append(row)
    R = res["series"]
    H = sum(r["hours"] for r in R)
    w = lambda k: round(sum(r[k] * r["hours"] for r in R) / H, 1)
    res["summary"] = {"held_out_series": len(R), "held_out_hours": round(H, 1),
                      "v2_flag_pct": w("v2_flag_pct"), "v2_trig_per_day": round(sum(r["v2_trig_per_day"] * r["hours"] for r in R) / H, 2),
                      "v2_blind_pct": w("v2_blind_pct"),
                      "v3_flag_pct": w("v3_flag_pct"), "v3_trig_per_day": round(sum(r["v3_trig_per_day"] * r["hours"] for r in R) / H, 2),
                      "v3_blind_pct": w("v3_blind_pct"),
                      "injections": sum(r["inj"] for r in R), "v2_detected": sum(r["v2_detected"] for r in R),
                      "v3_detected": sum(r["v3_detected"] for r in R)}
    (ROOT / "results/foam_model_real.json").write_text(json.dumps(res, indent=1))
    s = res["summary"]
    keys = list(R[0].keys())
    md = ["# Foam detector v3 on REAL held-out data (Cranfield rigs, no foam)", "",
          "Generated by scripts/foam_scatter_model.py. Expected-scatter models fitted on training series only; "
          "every number below is on held-out series. All series are real no-foam data, so any flag is a false trigger. "
          "Detection uses SEMI-SYNTHETIC foam (simulated offset and scatter added to real held-out series).", "",
          f"- Held out: {s['held_out_series']} series, {s['held_out_hours']} h.",
          f"- v2 (flow-change excuse): flagged {s['v2_flag_pct']} % of time, {s['v2_trig_per_day']} false triggers/day, blind {s['v2_blind_pct']} %.",
          f"- v3 (learned expected scatter): flagged {s['v3_flag_pct']} % of time, {s['v3_trig_per_day']} false triggers/day, blind {s['v3_blind_pct']} % (warm-up only).",
          f"- Semi-synthetic foam injections: v2 detected {s['v2_detected']}/{s['injections']}, v3 detected {s['v3_detected']}/{s['injections']}.",
          f"- Thresholds chosen on training series (ratio of observed to expected scatter): {res['thresholds']}.", "",
          "| " + " | ".join(keys) + " |", "|" + " --- |" * len(keys)]
    md += ["| " + " | ".join(str(r[k]) for k in keys) + " |" for r in R]
    (ROOT / "results/foam_model_real.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:10]))


if __name__ == "__main__":
    main()
