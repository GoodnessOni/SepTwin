"""Additions: the committed DWSIM cross-check results are internally consistent (no DWSIM needed)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dwsim_results_committed_and_t4_consistent():
    flash = json.loads((ROOT / "results" / "dwsim_flash.json").read_text())
    cc = json.loads((ROOT / "results" / "dwsim_crosscheck.json").read_text())
    assert all(abs(r) < 1e-6 for r in flash["fit_params"]["residuals"])
    m = flash["immiscible"]["metrics"]
    assert abs(m["sto_density"] - 850.0) < 0.1 and abs(m["gor_total"] - 50.0) < 0.1
    assert abs(m["wc_sep"] - 0.40) < 1e-3
    worst = max(abs(v["diff_m"]) for v in cc["C_T4"].values())
    assert worst == cc["T4_worst_abs_diff_m"] and cc["T4_met"] == (worst <= 0.10)
    md = (ROOT / "results" / "dwsim_crosscheck.md").read_text()
    assert f"{worst:.3f} m" in md
    assert (ROOT / "addons" / "dwsim" / "septwin_v101.dwxmz").stat().st_size > 10000
