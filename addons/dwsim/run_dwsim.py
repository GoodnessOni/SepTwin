"""DWSIM cross-check, part 1: build and solve the V-101 flowsheet in DWSIM (all values simulated).

Runs DWSIM 9 headless through its automation API (DWSIM.Automation.Automation3) with pythonnet
on .NET 8. It builds a surrogate light crude, fits it to SepTwin's design basis, solves a
three-phase separator (V-101, 40 C, 10 barg) plus a stock-tank flash (V-102, 15 C, 1 atm),
saves the flowsheet as septwin_v101.dwxmz (open it in the DWSIM desktop app), and writes
results/dwsim_flash.json for compare.py.

Usage (Linux box):
    DWSIM_DIR=/path/to/dwsim  DOTNET_ROOT=/path/to/dotnet  python addons/dwsim/run_dwsim.py
Windows: set DWSIM_DIR to the DWSIM install folder (with DWSIM.Automation.dll); the .NET 8
runtime comes with DWSIM 9. Needs: pip install pythonnet scipy gsw
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DWSIM_DIR = Path(os.environ.get("DWSIM_DIR", "/workspace/septwin-tools/dwsim/usr/local/lib/dwsim"))

# SepTwin design basis (septwin/params.py, proposal Appendix A)
P_SEP = 1101300.0          # Pa absolute (10 barg)
T_SEP = 313.15             # K
P_STD, T_STD = 101325.0, 288.15
SM3_PER_KMOL = 23.64
TARGET = {"sto_density": 850.0, "gor_total": 50.0, "wc_sep": 0.40}
Q_LIQ_M3H = 100.0          # SepTwin normal inlet liquid, m3/h at vessel conditions

COMPOUNDS = ["Water", "Methane", "Ethane", "Propane", "N-butane", "N-pentane", "N-hexane",
             "N-decane", "N-hexadecane", "N-eicosane", "Toluene", "1-methylnaphthalene"]
# light-end profile (mole ratios, typical black-oil separator feed shape) scaled by a
LIGHT = {"Methane": 0.62, "Ethane": 0.12, "Propane": 0.09, "N-butane": 0.07, "N-pentane": 0.05, "N-hexane": 0.05}
# heavy end: paraffinic part and aromatic part; b is the aromatic share
PARAFFIN = {"N-decane": 0.40, "N-hexadecane": 0.40, "N-eicosane": 0.20}
AROMATIC = {"Toluene": 0.35, "1-methylnaphthalene": 0.65}


def _load():
    os.environ.setdefault("DOTNET_ROOT", "/workspace/septwin-tools/dotnet")
    from pythonnet import load
    load("coreclr", dotnet_root=os.environ["DOTNET_ROOT"])
    import clr
    sys.path.append(str(DWSIM_DIR))
    cwd = os.getcwd()
    os.chdir(DWSIM_DIR)
    for n in ("DWSIM.Automation", "DWSIM.Interfaces", "DWSIM.GlobalSettings", "DWSIM.SharedClasses",
              "DWSIM.Thermodynamics", "DWSIM.UnitOperations", "DWSIM.FlowsheetSolver"):
        clr.AddReference(str(DWSIM_DIR / (n + ".dll")))
    os.chdir(cwd)


def composition(a: float, b: float, w: float) -> list[float]:
    """Mole fractions from relative moles: light ends a, water w, heavy end 1 (aromatic share b)."""
    z = {c: 0.0 for c in COMPOUNDS}
    z["Water"] = w
    for c, f in LIGHT.items():
        z[c] += a * f
    for c, f in PARAFFIN.items():
        z[c] += (1 - b) * f
    for c, f in AROMATIC.items():
        z[c] += b * f
    s = sum(z.values())
    return [z[c] / s for c in COMPOUNDS]


_LOADED = False


class Flowsheet:
    def __init__(self, flash: str = "immiscible", liq_sub: str = "COSTALD", liq_sup: str = "COSTALD"):
        global _LOADED
        if not _LOADED:
            _load()
            _LOADED = True
        from DWSIM.Automation import Automation3
        from DWSIM.Interfaces.Enums.GraphicObjects import ObjectType as OT
        from DWSIM.Interfaces.Enums import FlashSetting
        self.auto = Automation3()
        fs = self.fs = self.auto.CreateFlowsheet()
        for c in COMPOUNDS:
            fs.AddCompound(c)
        self.pp = fs.CreateAndAddPropertyPackage("Peng-Robinson (PR)")
        impl = self.pp.__implementation__
        mode_t = impl.LiquidDensityCalculationMode_Subcritical.GetType()
        import System
        impl.LiquidDensityCalculationMode_Subcritical = System.Enum.Parse(mode_t, liq_sub)
        impl.LiquidDensityCalculationMode_Supercritical = System.Enum.Parse(mode_t, liq_sup)
        self.liq_modes = (liq_sub, liq_sup)
        if flash == "immiscible":
            impl.FlashSettings[FlashSetting.ImmiscibleWaterOption] = "True"
        else:
            import DWSIM.Thermodynamics.PropertyPackages.Auxiliary.FlashAlgorithms as FA
            impl.FlashAlgorithm = FA.GibbsMinimization3P()
        add = lambda t, x, y, n: fs.AddObject(t, x, y, n).GetAsObject()
        self.feed = add(OT.MaterialStream, 0, 100, "FEED")
        self.v101 = add(OT.Vessel, 150, 100, "V-101")
        self.gas = add(OT.MaterialStream, 300, 40, "GAS")
        self.oil = add(OT.MaterialStream, 300, 100, "OIL")
        self.wat = add(OT.MaterialStream, 300, 160, "WATER")
        self.v102 = add(OT.Vessel, 450, 100, "V-102")
        self.stog = add(OT.MaterialStream, 600, 60, "STO-GAS")
        self.stoo = add(OT.MaterialStream, 600, 120, "STO-OIL")
        self.stow = add(OT.MaterialStream, 600, 180, "STO-WATER")
        for o in (self.feed, self.gas, self.oil, self.wat, self.stog, self.stoo, self.stow, self.v101, self.v102):
            o.PropertyPackage = self.pp
        c = fs.ConnectObjects
        c(self.feed.GraphicObject, self.v101.GraphicObject, -1, -1)
        c(self.v101.GraphicObject, self.gas.GraphicObject, 0, -1)
        c(self.v101.GraphicObject, self.oil.GraphicObject, 1, -1)
        c(self.v101.GraphicObject, self.wat.GraphicObject, 2, -1)
        c(self.oil.GraphicObject, self.v102.GraphicObject, -1, -1)
        c(self.v102.GraphicObject, self.stog.GraphicObject, 0, -1)
        c(self.v102.GraphicObject, self.stoo.GraphicObject, 1, -1)
        c(self.v102.GraphicObject, self.stow.GraphicObject, 2, -1)
        self.q102 = add(OT.EnergyStream, 450, 200, "Q-102")
        try:
            c(self.q102.GraphicObject, self.v102.GraphicObject, -1, 6)
        except Exception:
            c(self.q102.GraphicObject, self.v102.GraphicObject, -1, -1)
        self.v102.OverrideP, self.v102.FlashPressure = True, P_STD
        self.v102.OverrideT, self.v102.FlashTemperature = True, T_STD
        self.feed.SetTemperature(T_SEP)
        self.feed.SetPressure(P_SEP)

    def solve(self, z, molar_flow_mol_s: float = 100.0):
        from System import Array, Double
        self.feed.SetOverallComposition(Array[Double](list(map(float, z))))
        self.feed.SetMolarFlow(float(molar_flow_mol_s))
        err = self.auto.CalculateFlowsheet4(self.fs)
        if err is not None and err.Count:
            raise RuntimeError("; ".join(e.Message for e in err))
        return self.results()

    @staticmethod
    def _stream(s):
        p = s.Phases[0].Properties
        if not p.molarflow:
            return {"molar_flow_mol_s": 0.0}
        d = {"T_K": s.GetTemperature(), "P_Pa": s.GetPressure(), "molar_flow_mol_s": p.molarflow,
             "mass_flow_kg_s": p.massflow, "vol_flow_m3_s": p.volumetric_flow, "density": p.density,
             "mw": p.molecularWeight,
             "x": {c: s.Phases[0].Compounds[c].MoleFraction for c in COMPOUNDS}}
        for i, nm in ((2, "vapor"), (3, "liquid1"), (4, "liquid2")):
            q = s.Phases[i].Properties
            if q.molarfraction:
                d[nm] = {"mole_frac": q.molarfraction, "density": q.density, "Z": q.compressibilityFactor,
                         "viscosity_Pa_s": q.viscosity}
        return d

    def results(self):
        return {k: self._stream(getattr(self, k)) for k in ("feed", "gas", "oil", "wat", "stog", "stoo", "stow")}

    def save(self, path: Path):
        self.auto.SaveFlowsheet(self.fs, str(path), True)


def metrics(r) -> dict:
    """Separator and stock-tank numbers in SepTwin's terms."""
    gas_kmol_s = r["gas"]["molar_flow_mol_s"] / 1000.0
    stog_kmol_s = r["stog"]["molar_flow_mol_s"] / 1000.0
    oil_sep = r["oil"]["vol_flow_m3_s"]
    wat_sep = r["wat"]["vol_flow_m3_s"]
    sto = r["stoo"]["vol_flow_m3_s"]
    return {
        "sep_oil_density": r["oil"]["density"], "sep_water_density": r["wat"]["density"],
        "sep_gas_density": r["gas"]["density"], "sep_gas_Z": r["gas"].get("vapor", {}).get("Z"),
        "sep_gas_mw": r["gas"]["mw"],
        "sto_density": r["stoo"]["density"],
        "gor_sep_per_sep_oil": gas_kmol_s * SM3_PER_KMOL / oil_sep,
        "gor_sep_per_sto": gas_kmol_s * SM3_PER_KMOL / sto,
        "gor_total": (gas_kmol_s + stog_kmol_s) * SM3_PER_KMOL / sto,
        "shrinkage_sto_per_sep_oil": sto / oil_sep,
        "wc_sep": wat_sep / (wat_sep + oil_sep),
        "water_in_sep_oil_molfrac": r["oil"]["x"]["Water"],
        "hc_in_sep_water_molfrac": 1.0 - r["wat"]["x"]["Water"],
        "oil_viscosity_Pa_s": r["oil"].get("liquid1", {}).get("viscosity_Pa_s"),
        "oil_vol_m3h": oil_sep * 3600, "water_vol_m3h": wat_sep * 3600,
        "gas_sm3h": gas_kmol_s * SM3_PER_KMOL * 3600,
    }


def gibbs_check(fsh: Flowsheet, z) -> dict:
    """Same feed, DWSIM's Gibbs-minimisation VLLE flash (IPOPT), called directly on the
    property package: phase split and mutual solubility of water and hydrocarbons."""
    from System import Array, Double
    import DWSIM.Thermodynamics.PropertyPackages.Auxiliary.FlashAlgorithms as FA
    impl = fsh.pp.__implementation__
    impl.CurrentMaterialStream = fsh.feed
    out = {}
    for name in ("GibbsMinimization3P", "NestedLoopsImmiscible"):
        r = getattr(FA, name)().Flash_PT(Array[Double](list(map(float, z))), P_SEP, T_SEP, impl, False, None)
        L1, V, x1, y, L2, x2 = r[0], r[1], list(r[2]), list(r[3]), r[5], list(r[6])
        iw = COMPOUNDS.index("Water")
        # the aqueous liquid is the one richer in water
        (Lo, xo), (Lw, xw) = sorted(((L1, x1), (L2, x2)), key=lambda p: p[1][iw])
        out[name] = {"converged_three_phase": bool(Lo > 1e-6 and Lw > 1e-6 and V > 1e-6),
                     "vapor_molfrac": V, "oil_liquid_molfrac": Lo, "aqueous_molfrac": Lw,
                     "water_in_oil_molfrac": xo[iw], "hc_in_water_molfrac": 1.0 - xw[iw],
                     "water_in_gas_molfrac": y[iw]}
    return out


def fit(fsh: Flowsheet):
    from scipy.optimize import least_squares

    def resid(p):
        a, b, w = p
        m = metrics(fsh.solve(composition(a, b, w)))
        return [(m["sto_density"] - TARGET["sto_density"]) / 10.0,
                (m["gor_total"] - TARGET["gor_total"]) / 5.0,
                (m["wc_sep"] - TARGET["wc_sep"]) / 0.02]
    sol = least_squares(resid, x0=[0.45, 0.6, 10.0], bounds=([0.01, 0.0, 0.5], [3.0, 1.0, 60.0]),
                        xtol=1e-8, ftol=1e-10, diff_step=1e-3)
    return sol.x, sol


def main():
    out_json = ROOT / "results" / "dwsim_flash.json"
    fsh = Flowsheet("immiscible")
    (a, b, w), sol = fit(fsh)
    z = composition(a, b, w)
    m1 = metrics(fsh.solve(z, 100.0))
    flow = 100.0 * Q_LIQ_M3H / (m1["oil_vol_m3h"] + m1["water_vol_m3h"])
    r = fsh.solve(z, flow)
    m = metrics(r)
    fsh.save(HERE / "septwin_v101.dwxmz")
    mg = gibbs_check(fsh, z)
    # sensitivity of the vessel-condition numbers to DWSIM's liquid density method (same feed)
    variants = {}
    for sub, sup in (("Rackett_and_ExpData", "Rackett_and_ExpData"), ("COSTALD", "COSTALD"), ("Rackett_and_ExpData", "EOS"), ("EOS", "EOS")):
        f2 = Flowsheet("immiscible", sub, sup)
        variants[f"{sub}/{sup}"] = metrics(f2.solve(z, flow))
    brine = {}
    try:
        import gsw
        for sa in (0.0, 35.0, 50.0):
            brine[f"SA_{sa:g}_g_per_kg"] = float(gsw.rho_t_exact(sa, T_SEP - 273.15, (P_SEP - P_STD) / 1e4))
    except Exception as exc:
        brine["error"] = str(exc)
    data = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dwsim_version": "9.0.5 (Linux .deb, .NET 8, automation API)",
        "property_package": "Peng-Robinson (PR), DWSIM default binary interaction parameters",
        "flash": {"main": "DWSIM default flash with the immiscible water option",
                  "check": "Gibbs Minimization VLLE (IPOPT)"},
        "conditions": {"separator_P_Pa": P_SEP, "separator_T_K": T_SEP, "stock_tank_P_Pa": P_STD,
                       "stock_tank_T_K": T_STD},
        "fit_targets": TARGET,
        "fit_params": {"light_ends_a": float(a), "aromatic_share_b": float(b), "water_w": float(w),
                       "residuals": [float(v) for v in sol.fun]},
        "feed_composition_molfrac": dict(zip(COMPOUNDS, z)), "feed_molar_flow_mol_s": flow,
        "immiscible": {"metrics": m, "streams": r},
        "gibbs": {"metrics": mg},
        "liquid_density_method": {"main": "/".join(fsh.liq_modes), "variants_same_feed": variants},
        "brine_density_kg_m3_TEOS10_at_separator": brine,
    }
    out_json.write_text(json.dumps(data, indent=1, default=float))
    print(json.dumps({"fit": data["fit_params"], "metrics": m, "gibbs": mg, "brine": brine}, indent=1, default=float))


if __name__ == "__main__":
    main()
