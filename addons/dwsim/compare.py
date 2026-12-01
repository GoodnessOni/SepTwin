"""DWSIM cross-check, part 2: compare SepTwin's model with the DWSIM results (all simulated).

Reads results/dwsim_flash.json (from run_dwsim.py), then:
  A. equilibrium split and phase densities, SepTwin design basis against DWSIM;
  B. what the density differences do to the DP-based interface estimate;
  C. proposal target T4: the what-if peak interface when the plant follows DWSIM's properties.
Writes results/dwsim_crosscheck.json; the write-up is results/dwsim_crosscheck.md.

    python addons/dwsim/compare.py          (repo venv; about 2 minutes)
"""
from __future__ import annotations

import copy
import json
import math
import os
import sys
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from septwin import physics as ph  # noqa: E402
from septwin.demo.session import ScaledInflow, _make_scenario, shared_ml  # noqa: E402
from septwin.field.inflow import InflowProfile  # noqa: E402
from septwin.field.instruments import InstrumentConfig  # noqa: E402
from septwin.field.station import Station  # noqa: E402
from septwin.params import G, R_GAS, VESSEL  # noqa: E402
from septwin.twin.alarms import AlarmEngine  # noqa: E402
from septwin.twin.engine import SepTwin  # noqa: E402
from septwin.twin.model import TwinConfig  # noqa: E402

FORK_T = 6000.0          # 01:40:00 plant time on surge seed 2, just after ADV-102 raises
HORIZON, DT = 3 * 3600.0, 5.0
CHOKE, LOWER_SP = 0.20, 0.45
OFFSPEC = 0.02
T4_TOL = 0.10


def station_for(spec, seed, p):
    inflow = InflowProfile(spec.base_q_m3h, spec.base_wc, variation=spec.variation,
                           events=list(spec.events), seed=seed)
    cfg = InstrumentConfig(dp_fitted=True, noisy=True, seed=seed)
    return Station(inflow, list(spec.faults), cfg, p=p)


def make_twin(cfg: TwinConfig, twin_p=None):
    import septwin.twin.engine as eng
    orig = eng.twin_vessel
    if twin_p is not None:
        eng.twin_vessel = lambda _cfg: twin_p     # what the twin believes (this script only)
    try:
        tw = SepTwin(cfg, ml=shared_ml())
    finally:
        eng.twin_vessel = orig
    tw.alarms = AlarmEngine(tw)
    return tw


def fork(station, twin, choke=None, sp=None):
    station = copy.deepcopy(station)
    if choke:
        station.inflow = ScaledInflow(station.inflow, 1.0 - choke)
    if sp is not None:
        station.lc_int.sp = sp
    twin.alarms = None
    end = station.t + HORIZON
    pk_tw = pk_tr = pk_wio = -1e9
    above = 0.0
    while station.t < end - 1e-9:
        t0 = station.t
        m = station.step(dt=min(DT, end - station.t))
        o = twin.step(m)
        tr = station.truth
        pk_tw, pk_tr, pk_wio = max(pk_tw, o.h_i), max(pk_tr, tr.h_i), max(pk_wio, tr.water_in_oil)
        if tr.water_in_oil > OFFSPEC:
            above += station.t - t0
    return {"twin_peak_interface_m": round(pk_tw, 4), "true_peak_interface_m": round(pk_tr, 4),
            "true_peak_water_in_oil_pct": round(100 * pk_wio, 2), "true_min_above_2pct": round(above / 60, 1)}


def run_case(p_plant, twin_cfg, seed=2, twin_p=None):
    spec = _make_scenario("surge")
    st, tw = station_for(spec, seed, p_plant), make_twin(twin_cfg, twin_p)
    adv102 = cross = None
    low_conf = 0
    while st.t < FORK_T:
        m = st.step()
        o = tw.step(m)
        low_conf += o.confidence == "low"
        if adv102 is None and any(a["id"] == "ADV-102" for a in tw.alarms.visible()):
            adv102 = m.t
        if cross is None and st.truth.water_in_oil > OFFSPEC:
            cross = m.t
    # keep running (no fork) to find the true 2% crossing if it is later than the fork time
    st2, tw2 = copy.deepcopy(st), None
    while cross is None and st2.t < spec.duration_s:
        st2.step()
        if st2.truth.water_in_oil > OFFSPEC:
            cross = st2.t
    saved = tw.ml
    tw.ml = None
    base_tw = copy.deepcopy(tw)
    tw.ml = saved
    base_tw.ml = saved
    cols = {}
    for name, kw in (("do_nothing", {}), ("choke_20pct", {"choke": CHOKE}), ("lower_sp_0.45", {"sp": LOWER_SP})):
        t = copy.deepcopy(base_tw)
        t.ml = saved
        cols[name] = fork(st, t, **kw)
    return {"adv102_s": adv102, "true_2pct_crossing_s": cross,
            "lead_min": round((cross - adv102) / 60, 1) if adv102 and cross else None,
            "low_confidence_s_before_fork": low_conf,
            "state_at_fork": {"twin_h_i": round(o.h_i, 4), "true_h_i": round(st.truth.h_i, 4)},
            "whatif": cols}


def interface_from_dp(dp, h_l, rho_o, rho_w):
    return (dp / G - rho_o * h_l) / (rho_w - rho_o)


def main():
    d = json.loads((ROOT / "results" / "dwsim_flash.json").read_text())
    m = d["immiscible"]["metrics"]
    brine = d["brine_density_kg_m3_TEOS10_at_separator"]
    rho_o_dw, rho_w_fresh, rho_w_brine = m["sep_oil_density"], m["sep_water_density"], brine["SA_35_g_per_kg"]
    gor_sep = m["gor_sep_per_sep_oil"]
    p_kpa, T = VESSEL.pressure_sp_kpa, VESSEL.temperature_k
    ideal_gas_rho = p_kpa * m["sep_gas_mw"] / (R_GAS * T)
    # A. split and densities --------------------------------------------------------------
    a = {
        "oil_density_vessel": {"septwin": VESSEL.rho_oil, "dwsim": rho_o_dw},
        "oil_density_stock_tank": {"septwin": None, "dwsim": m["sto_density"]},
        "water_density": {"septwin_plant": VESSEL.rho_water, "septwin_twin": TwinConfig().rho_water_assumed,
                          "dwsim_fresh": rho_w_fresh, "teos10_fresh": brine["SA_0_g_per_kg"],
                          "teos10_35gkg": rho_w_brine, "teos10_50gkg": brine["SA_50_g_per_kg"]},
        "gas_released_at_separator_sm3_per_m3_oil": {"septwin": VESSEL.gor_sm3_per_m3, "dwsim": gor_sep,
                                                     "dwsim_total_incl_stock_tank_per_sto": m["gor_total"]},
        "gas_rate_sm3h_at_100m3h_40pct": {"septwin": VESSEL.gor_sm3_per_m3 * 60.0, "dwsim": m["gas_sm3h"]},
        "gas_Z": {"septwin": 1.0, "dwsim": m["sep_gas_Z"]},
        "gas_density": {"septwin_ideal_with_dwsim_mw": ideal_gas_rho, "dwsim": m["sep_gas_density"]},
        "shrinkage_sto_per_vessel_oil": {"septwin": 1.0, "dwsim": m["shrinkage_sto_per_sep_oil"]},
        "water_cut_vessel": {"septwin": 0.40, "dwsim": m["wc_sep"]},
        "hydrocarbon_in_water_molfrac": {"septwin_cu_base_volfrac": VESSEL.cu_base, "dwsim": m["hc_in_sep_water_molfrac"]},
        "liquid_density_method_sensitivity": d["liquid_density_method"]["variants_same_feed"],
        "full_vlle_mutual_solubility": d["gibbs"]["metrics"],
    }
    # B. DP interface sensitivity at the normal operating point -----------------------------
    h_l, h_i = VESSEL.level_sp, VESSEL.interface_sp
    b = {}
    for label, ro, rw in (("dwsim_oil_brine35", rho_o_dw, rho_w_brine), ("dwsim_oil_fresh", rho_o_dw, rho_w_fresh),
                          ("septwin_plant", VESSEL.rho_oil, VESSEL.rho_water)):
        dp = ph.dp_bottom_to_top(h_l, h_i, ro, rw)
        est = interface_from_dp(dp, h_l, VESSEL.rho_oil, TwinConfig().rho_water_assumed)
        b[label] = {"true_h_i": h_i, "twin_static_h_i": round(est, 4), "error_m": round(est - h_i, 4)}
    # C. T4: what-if peak interface --------------------------------------------------------
    p_dw = replace(VESSEL, rho_oil=rho_o_dw, rho_water=rho_w_brine, gor_sm3_per_m3=gor_sep)
    cases = {
        "0_septwin_design": run_case(VESSEL, TwinConfig()),
        "1_plant_dwsim_twin_uncalibrated": run_case(p_dw, TwinConfig()),
        "2_plant_dwsim_twin_gor_water_calibrated": run_case(p_dw, TwinConfig(gor_assumed=gor_sep,
                                                                             rho_water_assumed=rho_w_brine)),
        "3_plant_dwsim_twin_fully_calibrated": run_case(
            p_dw, TwinConfig(gor_assumed=gor_sep, rho_water_assumed=rho_w_brine), twin_p=p_dw),
    }
    base = cases["0_septwin_design"]["whatif"]
    t4 = {}
    for cname in ("1_plant_dwsim_twin_uncalibrated", "2_plant_dwsim_twin_gor_water_calibrated",
                  "3_plant_dwsim_twin_fully_calibrated"):
        for col, v in cases[cname]["whatif"].items():
            t4[f"{cname}/{col}"] = {
                "septwin_design_whatif_peak_m": base[col]["twin_peak_interface_m"],
                "dwsim_property_plant_true_peak_m": v["true_peak_interface_m"],
                "diff_m": round(base[col]["twin_peak_interface_m"] - v["true_peak_interface_m"], 4),
                "twin_in_case_peak_m": v["twin_peak_interface_m"],
                "twin_in_case_vs_truth_m": round(v["twin_peak_interface_m"] - v["true_peak_interface_m"], 4),
            }
    worst = max(abs(x["diff_m"]) for x in t4.values())
    out = {"A_split_and_densities": a, "B_dp_interface_static": b, "C_cases": cases, "C_T4": t4,
           "T4_tolerance_m": T4_TOL, "T4_worst_abs_diff_m": worst, "T4_met": worst <= T4_TOL,
           "fork_t_s": FORK_T, "horizon_s": HORIZON, "dt_s": DT,
           "plant_params_dwsim": {"rho_oil": rho_o_dw, "rho_water": rho_w_brine, "gor_sm3_per_m3": gor_sep}}
    (ROOT / "results" / "dwsim_crosscheck.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({"A": {k: v for k, v in a.items() if k not in ("liquid_density_method_sensitivity",)},
                      "B": b, "cases": {k: {kk: vv for kk, vv in v.items()} for k, v in cases.items()},
                      "T4": t4, "worst": worst}, indent=1, default=float))


if __name__ == "__main__":
    main()
