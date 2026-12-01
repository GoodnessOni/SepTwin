"""Emulsion band and foam detector v2 (added 1 Dec 2026). Simulated unless stated."""
import math
from pathlib import Path

import numpy as np
import pytest

from septwin import scenarios as sc
from septwin.field.faults import Emulsion
from septwin.field.plant import SeparatorPlant
from septwin.runner import run
from septwin.twin.foam import FoamDetector

H = 3600.0
ROOT = Path(__file__).resolve().parents[1]


def test_emulsion_band_keeps_mass_balance_and_dp_sees_mass_equivalent():
    pl = SeparatorPlant()
    h_i = pl.h_i
    pl.emul_l, pl.emul_phi = 0.30, 0.6
    h_w, h_e = pl.layers()
    assert h_e - h_w == pytest.approx(0.30)
    # water held in the band plus free water equals the mass-equivalent layer
    assert h_w + 0.6 * 0.30 == pytest.approx(h_i)


def test_emulsion_growth_and_decay():
    e = Emulsion(start_s=100.0, l_max_m=0.3, tau_s=1000.0, end_s=5100.0)
    assert e.thickness(50.0) == 0.0
    assert 0.29 < e.thickness(5100.0) <= 0.3
    assert e.thickness(9000.0) < 0.1
    assert e.phi0 <= e.phi(3000.0) <= e.phi1


def test_twin_flags_a_thick_band_but_not_a_thin_one():
    log = run(sc.emulsion(), seed=0, log_every=10)
    r = [e for e in log.events if e["event"] == "raise" and e["id"] == "ADV-108"]
    assert r and r[0]["t"] < 2.0 * H
    post = log.t > 2.5 * H
    assert np.mean(np.abs(log.twin["emulsion_m"][post] - log.truth["emul_l"][post])) < 0.15
    thin = run(sc.emulsion_thin(), seed=0, log_every=10)
    assert not [e for e in thin.events if e["event"] == "raise" and e["id"] == "ADV-108"]


def test_displacer_band_is_invisible_and_we_say_so():
    """Honest limit: with a density-weighted interface sensor the band does not move the
    DP interface, so SepTwin cannot see it (documented in emulsion.py)."""
    log = run(sc.emulsion_displacer(), seed=0, log_every=10)
    assert not [e for e in log.events if e["event"] == "raise" and e["id"] == "ADV-108"]
    assert log.truth["oil_in_water"].max() > 0.05      # the hazard is real in the sim


def test_foam_detector_v2_ignores_scatter_after_an_inlet_flow_change():
    rng = np.random.default_rng(0)
    det = FoamDetector(thr_on=1.8, thr_off=1.4, persist_on_s=300, persist_off_s=300)
    det.flow_floor = [10.0]
    flags = []
    for t in range(7200):
        flow = 50.0 if t < 3600 else 100.0                 # inlet step at 1 h
        sd = 0.01 if t < 3600 else 0.05                    # waves grow with flow, no foam
        flags.append(det.update(rng.normal(0, sd), 1.0, [flow]))
    assert not any(flags)
    det2 = FoamDetector(thr_on=1.8, thr_off=1.4, persist_on_s=300, persist_off_s=300)
    det2.flow_floor = [10.0]
    flags2 = [det2.update(rng.normal(0, 0.01 if t < 3600 else 0.04), 1.0, [50.0]) for t in range(7200)]
    assert any(flags2)                                     # same scatter rise, steady flow: flagged


@pytest.mark.skipif(not (ROOT / "data/cranfield_pronto").exists(), reason="public data not downloaded")
def test_real_data_check_runs_and_v2_beats_v1():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rdc", ROOT / "scripts/real_data_check.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    res = m.main()
    F = res["foam"]
    tot = sum(r["hours"] for r in F)
    v1 = sum(r["v1_time_pct"] * r["hours"] for r in F) / tot
    v2 = sum(r["v2_time_pct"] * r["hours"] for r in F) / tot
    assert v2 < v1
