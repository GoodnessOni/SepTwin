"""What the twin believes about V-101: design data with a deliberate water density error."""
from dataclasses import dataclass, replace

from ..params import VesselParams, VESSEL


@dataclass(frozen=True)
class TwinConfig:
    dp_fitted: bool = True            # configuration B
    rho_water_assumed: float = 1010.0  # true value 1020 kg/m3 (Appendix A robustness test)
    wc_well_test: float = 0.40         # last well test, used as prior (fixed in config A)
    max_tag_age_s: float = 5.0
    flatline_samples: int = 15
    ml_period_s: float = 10.0
    # Trust extensions (1 Dec 2026): LT-101 bias state with foam detection, DPT-101
    # bias state, and the gas meter as a measurement. Set False to reproduce the
    # 24 Nov 2026 build.
    lt_bias: bool = True
    dp_bias: bool = True
    gas_meas: bool = True
    gas_rel_sigma: float = 0.05        # 1-sigma gas meter + GOR uncertainty (assumed)
    lt_bias_rw: float = 0.0            # m/sqrt(s), LT-101 bias random walk outside foam windows.
    # 2e-4 tracked LT drift but only when the GOR was known exactly; with a 5% GOR error it
    # walked the interface 0.4 m off (simulated, 1 Dec 2026), so it is off.
    dp_bias_rw: float = 0.02           # Pa/sqrt(s), DPT-101 zero drift random walk
    foam_window_s: float = 1200.0      # LT bias learning window after foam starts or stops
    gas_scale: bool = True             # learn a slow GOR correction (held during foam)
    gas_scale_rw: float = 2e-5         # 1/sqrt(s)
    foam_detector: str = "v2"          # "v1": fixed 1.8x design-noise rule (24 Nov to 1 Dec)
    foam_thr_on: float = 1.8
    foam_thr_off: float = 1.4
    foam_persist_s: float = 300.0
    emulsion_monitor: bool = True        # emulsion band estimate and ADV-108
    carryunder_monitor: bool = True      # oil carry-under (gas vs oil line) and ADV-109
    gor_assumed: float | None = None   # None: design GOR; set to test a GOR error


def twin_vessel(cfg: TwinConfig) -> VesselParams:
    v = replace(VESSEL, rho_water=cfg.rho_water_assumed)
    if cfg.gor_assumed is not None:
        v = replace(v, gor_sm3_per_m3=cfg.gor_assumed)
    return v
