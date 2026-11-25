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


def twin_vessel(cfg: TwinConfig) -> VesselParams:
    return replace(VESSEL, rho_water=cfg.rho_water_assumed)
