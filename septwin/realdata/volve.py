"""Equinor Volve daily production: real day-to-day water cut and gas-oil ratio changes.

Data: data/volve_production (Open Well Data copy, CC BY-NC-SA 4.0). Reported/allocated daily
volumes per well, NOT separator measurements. The gas-oil ratio is about 150 for every well,
so it looks allocated and its day-to-day changes are partly allocation artefacts.

What is taken from the data: the distribution of one-day changes (median and 95th percentile
of the absolute change, and the worst real day up and down per well) of
  * water cut  wc = water / (water + oil)   (absolute change, in water-cut points),
  * gas-oil ratio  gor = gas / oil          (relative change).
What is NOT taken: the level of the water cut (SepTwin's base water cut stays 0.40) or any
timing inside the day. One real day-to-day change is replayed as a linear ramp over RAMP_H
hours of plant time, a time compression of 24 / RAMP_H. This is a stress test of the
direction and size of real changes, not a replay of Volve.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..field.faults import GorChange
from ..field.inflow import InflowStep
from ..scenarios import Scenario, H

ROOT = Path(__file__).resolve().parents[2]
VOLVE = ROOT / "data/volve_production/data/Volve_production_data/Daily_Production_Data.parquet"
RAMP_H = 2.0           # one real day replayed over 2 h: compression 12 x
RAMP_H_FAST = 0.5      # stress: compression 48 x
T_CHANGE = 1.0 * H
DURATION = 5.0 * H
# 0.90 not 0.95: the plant model divides by zero when the oil layer empties at water cut 0.95 (seed dependent).
WC_FLOOR, WC_CEIL = 0.02, 0.90


def load_daily() -> "pd.DataFrame":
    import pandas as pd
    v = pd.read_parquet(VOLVE)
    v.columns = ["row"] + list(v.iloc[0, 1:])          # first row holds the header in this copy
    v = v.iloc[1:]
    df = pd.DataFrame({
        "well": v["NPD_WELL_BORE_NAME"].astype(str),
        "date": pd.to_datetime(v["DATEPRD"]),
        "hrs": pd.to_numeric(v["ON_STREAM_HRS"], errors="coerce"),
        "oil": pd.to_numeric(v["BORE_OIL_VOL"], errors="coerce"),
        "gas": pd.to_numeric(v["BORE_GAS_VOL"], errors="coerce"),
        "wat": pd.to_numeric(v["BORE_WAT_VOL"], errors="coerce"),
        "kind": v["FLOW_KIND"].astype(str),
    })
    return df


def daily_changes(df=None) -> "pd.DataFrame":
    """One row per consecutive producing-day pair: well, date, on-stream hours, dwc, dgor_rel."""
    import pandas as pd
    df = load_daily() if df is None else df
    df = df[(df.kind == "production") & (df.oil > 0) & (df.wat >= 0) & (df.hrs > 0)].copy()
    df = df.sort_values(["well", "date"])
    df["wc"] = df.wat / (df.oil + df.wat)
    df["gor"] = df.gas / df.oil
    rows = []
    for w, g in df.groupby("well"):
        if len(g) < 30:
            continue
        g = g.copy()
        g["gap"] = g.date.diff().dt.days
        g["dwc"] = g.wc.diff()
        g["dgor"] = g.gor.diff() / g.gor.shift()
        g = g[g.gap == 1].dropna(subset=["dwc", "dgor"])
        rows.append(g[["well", "date", "hrs", "wc", "gor", "dwc", "dgor"]])
    return pd.concat(rows, ignore_index=True)


def summary(ch) -> dict:
    """Per-well and pooled statistics of the one-day changes (the numbers used to build scenarios)."""
    out = {"wells": {}}
    for w, g in ch.groupby("well"):
        iu, idn = g.dwc.idxmax(), g.dwc.idxmin()
        gu, gd = g.dgor.idxmax(), g.dgor.idxmin()
        out["wells"][w] = dict(
            days=int(len(g)), wc_median=float(g.wc.median()),
            dwc_abs_median=float(g.dwc.abs().median()), dwc_abs_p95=float(g.dwc.abs().quantile(0.95)),
            dwc_worst_up=float(g.dwc[iu]), dwc_worst_up_date=str(g.date[iu].date()), dwc_worst_up_hrs=float(g.hrs[iu]),
            dwc_worst_down=float(g.dwc[idn]), dwc_worst_down_date=str(g.date[idn].date()), dwc_worst_down_hrs=float(g.hrs[idn]),
            dgor_abs_median=float(g.dgor.abs().median()), dgor_abs_p95=float(g.dgor.abs().quantile(0.95)),
            dgor_worst_up=float(g.dgor[gu]), dgor_worst_down=float(g.dgor[gd]))
    out["pooled"] = dict(
        days=int(len(ch)),
        dwc_abs_median=float(ch.dwc.abs().median()), dwc_abs_p95=float(ch.dwc.abs().quantile(0.95)),
        dgor_abs_median=float(ch.dgor.abs().median()), dgor_abs_p95=float(ch.dgor.abs().quantile(0.95)),
        dgor_worst_up=float(ch.dgor.max()), dgor_worst_down=float(ch.dgor.min()))
    return out


def _wc_scn(name: str, desc: str, dwc: float, ramp_h: float, meta: dict) -> Scenario:
    target = float(min(max(0.40 + dwc, WC_FLOOR), WC_CEIL))
    s = Scenario(name, desc, DURATION, events=[InflowStep(T_CHANGE, None, wc_to=target, ramp_s=ramp_h * H)])
    s.meta = dict(meta, kind="volve_wc", dwc=dwc, wc_target=target, ramp_h=ramp_h, compression=24.0 / ramp_h)
    return s


def _gor_scn(name: str, desc: str, frac: float, ramp_h: float, meta: dict) -> Scenario:
    s = Scenario(name, desc, DURATION, faults=[GorChange(T_CHANGE, frac, ramp_h * H)])
    s.meta = dict(meta, kind="volve_gor", dgor=frac, ramp_h=ramp_h, compression=24.0 / ramp_h)
    return s


def build_scenarios(summ: dict, ramp_h: float = RAMP_H) -> list[Scenario]:
    """Water cut: pooled median and p95 (up and down), worst real day up and down per well.
    Gas-oil ratio: pooled median and p95 (up and down), worst real day up and down (pooled)."""
    P = summ["pooled"]
    out = []
    for lab, key in (("med", "dwc_abs_median"), ("p95", "dwc_abs_p95")):
        for sgn, sg in (("up", 1), ("dn", -1)):
            d = sg * P[key]
            out.append(_wc_scn(f"volve_wc_{lab}_{sgn}", f"Volve pooled {lab} one-day water-cut change {d:+.4f}, ramp {ramp_h:g} h.",
                               d, ramp_h, dict(stat=lab, dirn=sgn, well="pooled")))
    for w, W in summ["wells"].items():
        tag = w.replace("15/9-", "").replace(" ", "")
        out.append(_wc_scn(f"volve_wc_worst_up_{tag}", f"Volve {w} worst real day up {W['dwc_worst_up']:+.3f} ({W['dwc_worst_up_date']}, {W['dwc_worst_up_hrs']:.0f} h on stream).",
                           W["dwc_worst_up"], ramp_h, dict(stat="worst", dirn="up", well=w, hrs=W["dwc_worst_up_hrs"])))
        out.append(_wc_scn(f"volve_wc_worst_dn_{tag}", f"Volve {w} worst real day down {W['dwc_worst_down']:+.3f} ({W['dwc_worst_down_date']}, {W['dwc_worst_down_hrs']:.0f} h on stream).",
                           W["dwc_worst_down"], ramp_h, dict(stat="worst", dirn="dn", well=w, hrs=W["dwc_worst_down_hrs"])))
    for lab, key in (("med", "dgor_abs_median"), ("p95", "dgor_abs_p95")):
        for sgn, sg in (("up", 1), ("dn", -1)):
            f = sg * P[key]
            out.append(_gor_scn(f"volve_gor_{lab}_{sgn}", f"Volve pooled {lab} one-day GOR change {f:+.1%}, ramp {ramp_h:g} h.",
                                f, ramp_h, dict(stat=lab, dirn=sgn)))
    out.append(_gor_scn("volve_gor_worst_up", f"Volve worst real GOR day up {P['dgor_worst_up']:+.0%} (allocation artefact likely).",
                        P["dgor_worst_up"], ramp_h, dict(stat="worst", dirn="up")))
    out.append(_gor_scn("volve_gor_worst_dn", f"Volve worst real GOR day down {P['dgor_worst_down']:+.0%}.",
                        P["dgor_worst_down"], ramp_h, dict(stat="worst", dirn="dn")))
    return out
