"""Optional twin calibration profiles (off by default; all values simulated).

A profile replaces what the twin *believes* about the fluid (oil density at vessel conditions,
produced-water density, separator gas-oil ratio). It never changes the plant. The default demo
uses no profile. Calibrate only from data for the same fluid: a profile that does not match the
plant makes the twin worse (see results/calibration_eval.md).
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass, replace
from pathlib import Path

from septwin.twin.model import TwinConfig, twin_vessel

ROOT = Path(__file__).resolve().parents[2]
_LOCK = threading.Lock()


@dataclass(frozen=True)
class CalibrationProfile:
    name: str
    rho_oil: float | None = None          # kg/m3 at vessel conditions
    rho_water: float | None = None        # kg/m3 at vessel conditions
    gor_sm3_per_m3: float | None = None   # gas released in the separator per m3 of vessel oil
    source: str = ""

    def vessel(self, cfg: TwinConfig):
        v = twin_vessel(cfg)
        kw = {}
        if self.rho_oil is not None:
            kw["rho_oil"] = float(self.rho_oil)
        if self.rho_water is not None:
            kw["rho_water"] = float(self.rho_water)
        if self.gor_sm3_per_m3 is not None:
            kw["gor_sm3_per_m3"] = float(self.gor_sm3_per_m3)
        return replace(v, **kw)


def dwsim_profile(include_water: bool = False) -> CalibrationProfile:
    """From the DWSIM 9 flash of 1 Dec 2026 (results/dwsim_flash.json)."""
    d = json.loads((ROOT / "results" / "dwsim_flash.json").read_text())
    m = d["immiscible"]["metrics"]
    rho_w = d["brine_density_kg_m3_TEOS10_at_separator"]["SA_35_g_per_kg"] if include_water else None
    return CalibrationProfile(
        name="dwsim-oil-gor-water" if include_water else "dwsim-oil-gor",
        rho_oil=round(m["sep_oil_density"], 1), rho_water=round(rho_w, 1) if rho_w else None,
        gor_sm3_per_m3=round(m["gor_sep_per_sep_oil"], 1),
        source="DWSIM 9.0.5 PR flash of the surrogate fluid at 10 barg, 40 C (simulated)")


PROFILES = {"dwsim-oil-gor": lambda: dwsim_profile(False), "dwsim-oil-gor-water": lambda: dwsim_profile(True)}


def make_twin(cfg: TwinConfig = TwinConfig(), ml=None, profile: CalibrationProfile | None = None):
    """A SepTwin whose fluid beliefs come from the profile (or the design values if None)."""
    import septwin.twin.engine as eng
    if profile is None:
        return eng.SepTwin(cfg, ml=ml)
    p = profile.vessel(cfg)
    with _LOCK:                      # SepTwin reads twin_vessel() once, in its constructor
        orig = eng.twin_vessel
        eng.twin_vessel = lambda _cfg: p
        try:
            tw = eng.SepTwin(cfg, ml=ml)
        finally:
            eng.twin_vessel = orig
    tw.calibration = profile.name
    return tw
