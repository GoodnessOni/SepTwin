"""Calibration profile addition: off by default, changes only the twin's fluid beliefs."""
import json
from pathlib import Path

import septwin.twin.engine as eng
from septwin.addons.calibration import PROFILES, CalibrationProfile, make_twin
from septwin.twin.model import TwinConfig, twin_vessel

ROOT = Path(__file__).resolve().parents[1]


def test_default_is_design():
    cfg = TwinConfig()
    assert make_twin(cfg).p == twin_vessel(cfg) == eng.SepTwin(cfg).p


def test_profile_sets_only_fluid_beliefs_and_restores_module():
    cfg = TwinConfig()
    orig = eng.twin_vessel
    tw = make_twin(cfg, profile=PROFILES["dwsim-oil-gor"]())
    assert eng.twin_vessel is orig
    base = twin_vessel(cfg)
    assert abs(tw.p.rho_oil - 828.2) < 0.5 and abs(tw.p.gor_sm3_per_m3 - 39.7) < 0.5
    assert tw.p.rho_water == base.rho_water
    assert tw.p.length == base.length and tw.p.diameter == base.diameter
    assert make_twin(cfg).p == base          # later twins are back on design values


def test_committed_eval_supports_claims():
    d = json.loads((ROOT / "results" / "calibration_eval.json").read_text())["summary"]
    unc, cal = d["dwsim/none"], d["dwsim/dwsim-oil-gor"]
    assert cal["detected_before_limit"] == cal["crossed"] == 12
    assert cal["lead_min_min"] >= 15 > unc["lead_min_min"]
    assert cal["rms_mean_m"] < unc["rms_mean_m"]
    assert d["design/none"]["quiet_advisories_36h"] == 0


def test_profile_dataclass_none_means_keep():
    cfg = TwinConfig()
    assert CalibrationProfile("noop").vessel(cfg) == twin_vessel(cfg)
