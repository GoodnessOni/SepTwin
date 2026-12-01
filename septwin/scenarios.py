"""Declared scenario set (simulated). Times are plant seconds."""
from dataclasses import dataclass, field

from .field.faults import (SensorDrift, SensorFreeze, DumpValveStuck, DumpValveSluggish,
                           Foaming, slugging)
from .field.inflow import InflowProfile, InflowStep
from .field.instruments import InstrumentConfig
from .field.station import Station

H = 3600.0


@dataclass
class Scenario:
    name: str
    description: str
    duration_s: float
    events: list = field(default_factory=list)     # inflow events
    faults: list = field(default_factory=list)
    variation: bool = True                          # normal operating wander
    base_q_m3h: float = 100.0
    base_wc: float = 0.40
    hazard: bool = False                            # True if water in oil is expected to pass 2%

    def station(self, dp_fitted: bool = True, seed: int = 0, noisy: bool = True,
                sight_glass_period_s: float | None = None) -> Station:
        inflow = InflowProfile(self.base_q_m3h, self.base_wc, variation=self.variation,
                               events=list(self.events), seed=seed)
        cfg = InstrumentConfig(dp_fitted=dp_fitted, noisy=noisy, seed=seed,
                               sight_glass_period_s=sight_glass_period_s)
        return Station(inflow, list(self.faults), cfg)


def quiet(hours: float = 24.0) -> Scenario:
    return Scenario("quiet", "Normal operation with noise and normal inflow wander.", hours * H)


def surge() -> Scenario:
    """Proposal section 2.6: at 1.5 h inflow 100 to 150 m3/h and WC 0.40 to 0.60 for 1.5 h."""
    return Scenario("surge", "Inflow surge with water-cut rise; dump valve saturates.", 6 * H,
                    events=[InflowStep(1.5 * H, 1.5 * H, dq_m3h=50.0, wc_to=0.60)], hazard=True)


def stuck_dump_valve() -> Scenario:
    return Scenario("stuck_dump_valve",
                    "Water dump valve sticks at 0.5 h; water cut creeps from 0.40 to 0.52 from 1.0 h.",
                    4 * H, events=[InflowStep(1.0 * H, None, wc_to=0.52, ramp_s=1800.0)],
                    faults=[DumpValveStuck(0.5 * H)], hazard=True)


def sluggish_dump_valve() -> Scenario:
    return Scenario("sluggish_dump_valve",
                    "Dump valve becomes slow with stiction at 0.5 h; a short surge arrives at 1.0 h.",
                    4 * H, events=[InflowStep(1.0 * H, 0.75 * H, dq_m3h=30.0, wc_to=0.55)],
                    faults=[DumpValveSluggish(0.5 * H)])


def foaming() -> Scenario:
    return Scenario("foaming", "Foaming builds from 1.0 h over 20 min.", 4 * H,
                    faults=[Foaming(1.0 * H)])


def slugging_flow() -> Scenario:
    return Scenario("slugging", "Liquid slugs every 20 min from 1.0 h.", 4 * H,
                    events=[slugging(1.0 * H)])


def level_drift() -> Scenario:
    return Scenario("level_drift", "LT-101 drifts +0.10 m/h from 1.0 h.", 4 * H,
                    faults=[SensorDrift("LT-101", 1.0 * H, rate_per_h=0.10)])


def dp_drift() -> Scenario:
    return Scenario("dp_drift", "DPT-101 drifts +300 Pa/h from 1.0 h.", 4 * H,
                    faults=[SensorDrift("DPT-101", 1.0 * H, rate_per_h=300.0)])


def dp_zero_shift() -> Scenario:
    """DPT-101 zero shifts +124 Pa at 1.0 h.

    124 Pa is 0.2 % of the 62.16 kPa upper range limit of a Rosemount 3051C range 2
    cell, the published 10-year stability limit (data sheet 00813-0100-4001). It is
    applied as a step so the bias estimator can be tested inside a 4 h run.
    """
    return Scenario("dp_zero_shift", "DPT-101 zero shifts +124 Pa at 1.0 h (10-year stability limit).",
                    4 * H, faults=[SensorDrift("DPT-101", 1.0 * H, bias=124.0)])


def outage() -> Scenario:
    return Scenario("outage", "All published tags freeze for 20 min at 1.0 h.", 3 * H,
                    faults=[SensorFreeze(1.0 * H, 1200.0)])


def trust_drift() -> Scenario:
    """False advisories, then a real hidden hazard.

    Three short inflow spikes raise ADV-105 while water in oil stays below 2%.
    A proposal-style surge at 2.5 h then drives water in oil through the limit.
    Used to log whether the twin still explains the true upset after the false
    advisories, and whether the operator can dismiss them.
    """
    spike = 12 * 60.0
    return Scenario(
        "trust_drift",
        "Three short inflow spikes raise false advisories, then a real inflow surge at 2.5 h.",
        7 * H,
        events=[
            InflowStep(0.30 * H, spike, dq_m3h=50.0),
            InflowStep(0.90 * H, spike, dq_m3h=50.0),
            InflowStep(1.50 * H, spike, dq_m3h=50.0),
            InflowStep(2.50 * H, 1.5 * H, dq_m3h=50.0, wc_to=0.60),
        ],
        hazard=True,
    )


CATALOG = {f().name: f for f in (surge, stuck_dump_valve, sluggish_dump_valve, foaming,
                                 slugging_flow, level_drift, dp_drift, dp_zero_shift, outage,
                                 trust_drift)}
