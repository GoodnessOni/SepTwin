"""Instrument layer: what the station's transmitters and RTU publish.

Only basic tags exist (PT, TT, LT, three flow meters, two DCS loop outputs).
Configuration B adds one bottom-to-top DP transmitter. Configuration A may add a
sight-glass reading entered by the operator every 4 hours. The interface, water
cut, inlet flow and carry-over are never published.
"""
from dataclasses import dataclass, field
import random

from ..params import NoiseParams, NOISE, VesselParams, VESSEL
from .. import physics as ph
from .faults import SensorDrift, SensorFreeze

BASIC_TAGS = ("PT-101", "TT-101", "LT-101", "FT-101G", "FT-101O", "FT-101W",
              "LIC-101.OP", "PIC-101.OP", "LIC-102.OP")


@dataclass
class Measurement:
    t: float
    values: dict
    stamps: dict          # time each value was last refreshed at the source
    quality: dict         # "good" or "bad"

    def fresh(self, tag: str, max_age_s: float = 5.0) -> bool:
        return tag in self.values and self.quality.get(tag) == "good" and \
            self.t - self.stamps[tag] <= max_age_s


@dataclass
class InstrumentConfig:
    dp_fitted: bool = True                    # configuration B
    sight_glass_period_s: float | None = None  # e.g. 4 h in configuration A, one per shift in B
    sight_glass_offset_s: float = 0.0          # first routine reading at offset + period
    sight_glass_on_request: bool = False       # operator also answers an ADV-110 request
    noise: NoiseParams = NOISE
    noisy: bool = True
    seed: int = 0


class Instruments:
    def __init__(self, cfg: InstrumentConfig, p: VesselParams = VESSEL,
                 drifts: list | None = None, freezes: list | None = None):
        self.cfg, self.p = cfg, p
        self.rng = random.Random(cfg.seed)
        self.drifts = drifts or []
        self.freezes = freezes or []
        self.tags = list(BASIC_TAGS) + (["DPT-101"] if cfg.dp_fitted else []) + \
            (["LG-101"] if (cfg.sight_glass_period_s or cfg.sight_glass_on_request) else [])
        self._pub_values, self._pub_stamps = {}, {}
        self._sg_value, self._sg_time = None, -1e18
        # legacy (offset 0): first reading at t = 0; a negative offset starts part-way into a shift
        off = cfg.sight_glass_offset_s
        self._sg_next = ((off if off >= 0 else off + cfg.sight_glass_period_s)
                         if cfg.sight_glass_period_s else float("inf"))
        self._sg_request = float("inf")
        self.sg_log = []          # (t, value, reason)

    def request_sight_glass(self, t_due: float):
        """Operator answers an ADV-110 request: one reading at t_due (if not already due)."""
        if self.cfg.sight_glass_on_request and t_due < self._sg_request:
            self._sg_request = t_due

    def _n(self, sigma: float) -> float:
        return self.rng.gauss(0.0, sigma) if self.cfg.noisy else 0.0

    def _offset(self, tag: str, t: float) -> float:
        return sum(d.offset(t) for d in self.drifts if d.tag == tag)

    def sense(self, truth, t: float) -> dict:
        """Raw transmitter outputs (what local loops see), including faults."""
        n, p = self.cfg.noise, self.p
        foam = truth.foam
        raw = {
            "PT-101": truth.p_kpa + self._n(n.pressure_kpa),
            "TT-101": truth_temp_c(p) + self._n(n.temperature_k),
            "LT-101": truth.h_l + 0.15 * foam + self._n(n.level_m * (1 + 3 * foam)),
            "FT-101G": truth.gas_sm3h * (1 + self._n(n.flow_frac * (1 + 2 * foam))),
            "FT-101O": truth.q_oil_m3h * (1 + self._n(n.flow_frac)),
            "FT-101W": truth.q_water_m3h * (1 + self._n(n.flow_frac)),
        }
        if self.cfg.dp_fitted:
            raw["DPT-101"] = ph.dp_bottom_to_top(truth.h_l, truth.h_i, p.rho_oil, p.rho_water) + self._n(n.dp_pa)
        for tag in list(raw):
            raw[tag] += self._offset(tag, t)
        return raw

    def local_interface(self, truth) -> float:
        """Local interface sensor used only by the local dump controller.

        With an emulsion band it reads either the top of the band ("top") or the
        mass-equivalent interface ("mass"), see faults.Emulsion."""
        h = truth.h_e if (getattr(self, "interface_reads", "mass") == "top" and truth.emul_l > 0) else truth.h_i
        return h + self._n(self.cfg.noise.local_interface_m)

    def publish(self, raw: dict, loop_outputs: dict, truth, t: float) -> Measurement:
        values = dict(raw)
        values.update(loop_outputs)
        stamps = {k: t for k in values}
        sp = self.cfg.sight_glass_period_s
        if sp or self.cfg.sight_glass_on_request:
            reason = None
            if t >= self._sg_next:
                reason, self._sg_next = "routine", self._sg_next + sp
            elif t >= self._sg_request:
                reason = "requested"
            if reason:
                self._sg_request = float("inf")
                self._sg_value = truth.h_i + self._n(self.cfg.noise.sight_glass_m)
                self._sg_time = t
                self.sg_log.append((t, self._sg_value, reason))
            if self._sg_value is not None:
                values["LG-101"], stamps["LG-101"] = self._sg_value, self._sg_time
        for fz in self.freezes:
            if fz.active(t):
                for k in values:
                    if fz.covers(k) and k in self._pub_values:
                        values[k] = self._pub_values[k]
                        stamps[k] = t if fz.keep_timestamps else self._pub_stamps[k]
        self._pub_values, self._pub_stamps = dict(values), dict(stamps)
        quality = {k: "good" for k in values}
        return Measurement(t=t, values=values, stamps=stamps, quality=quality)


def truth_temp_c(p: VesselParams) -> float:
    return p.temperature_k - 273.15
