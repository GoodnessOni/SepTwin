"""Declared scenario set (simulated). Times are plant seconds."""
from dataclasses import dataclass, field

from .field.faults import (GorChange, SensorDrift, SensorFreeze, DumpValveStuck, DumpValveSluggish,
                           Foaming, Emulsion, slugging)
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
    sight_glass_period_s: float | None = None       # routine operator reading of the interface (LG-101)
    sight_glass_offset_s: float = 0.0
    sight_glass_on_request: bool = False            # operator answers ADV-110 within 15 min

    def station(self, dp_fitted: bool = True, seed: int = 0, noisy: bool = True,
                sight_glass_period_s: float | None = None) -> Station:
        inflow = InflowProfile(self.base_q_m3h, self.base_wc, variation=self.variation,
                               events=list(self.events), seed=seed)
        cfg = InstrumentConfig(dp_fitted=dp_fitted, noisy=noisy, seed=seed,
                               sight_glass_period_s=sight_glass_period_s or self.sight_glass_period_s,
                               sight_glass_offset_s=self.sight_glass_offset_s,
                               sight_glass_on_request=self.sight_glass_on_request)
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


def emulsion() -> Scenario:
    """Demulsifier lost at 1.0 h: an emulsion band grows to about 0.35 m. The local
    interface sensor reads the top of the band, so the dump loop holds the band top at
    setpoint and the free water underneath gets thinner (oil-in-water rises)."""
    return Scenario("emulsion", "Emulsion band grows from 1.0 h (interface sensor reads band top).", 5 * H,
                    faults=[Emulsion(1.0 * H)])


def emulsion_displacer() -> Scenario:
    """Same band, but the local interface sensor is density weighted (displacer): the
    dump loop holds the mass-equivalent interface, so the band top rises towards the oil
    outlet and water carry-over can follow."""
    return Scenario("emulsion_displacer", "Emulsion band grows from 1.0 h (density-weighted interface sensor).",
                    5 * H, faults=[Emulsion(1.0 * H, l_max_m=0.6, sensor_reads="mass")])


def emulsion_thin() -> Scenario:
    """A thin band (4 cm). Emerson notes layers under about 50 mm are manageable for guided
    wave radar; SepTwin should not raise an emulsion advisory for it."""
    return Scenario("emulsion_thin", "Thin emulsion band (4 cm) from 1.0 h.", 4 * H,
                    faults=[Emulsion(1.0 * H, l_max_m=0.04)])


def gor_step() -> Scenario:
    """Real gas-oil ratio step +15% at 1.0 h (well switch). Not a separator fault: no
    carry-under advisory should be raised."""
    return Scenario("gor_step", "Gas-oil ratio steps +15% at 1.0 h (well switch).", 4 * H,
                    faults=[GorChange(1.0 * H, 0.15, 0.0)])


def gor_ramp() -> Scenario:
    """Gas-oil ratio ramps +20% over 2 h from 1.0 h (gas coning): slow like an emulsion."""
    return Scenario("gor_ramp", "Gas-oil ratio ramps +20% over 2 h from 1.0 h.", 4 * H,
                    faults=[GorChange(1.0 * H, 0.20, 2.0 * H)])


def gor_step_down() -> Scenario:
    return Scenario("gor_step_down", "Gas-oil ratio steps -15% at 1.0 h.", 4 * H,
                    faults=[GorChange(1.0 * H, -0.15, 0.0)])


def well_switch() -> Scenario:
    """A well switch changes everything at once: gas-oil ratio -15%, inflow 100 -> 90 m3/h and
    water cut 0.40 -> 0.45 over 10 min at 1.0 h. The hardest case for the GOR detector."""
    return Scenario("well_switch", "Well switch at 1.0 h: GOR -15%, inflow to 90 m3/h, water cut to 0.45.",
                    4 * H, events=[InflowStep(1.0 * H, None, dq_m3h=-10.0, wc_to=0.45, ramp_s=600.0)],
                    faults=[GorChange(1.0 * H, -0.15, 600.0, announced=True)])


def well_switch_silent() -> Scenario:
    """Same well switch, but the DCS does not tell the twin (no WELL-SEL tag)."""
    s = well_switch()
    return Scenario("well_switch_silent", s.description + " Not announced to the twin.", s.duration_s,
                    events=s.events, faults=[GorChange(1.0 * H, -0.15, 600.0, announced=False)])


def dp_drift_slow(check_h: float | None = None, on_request: bool = False) -> Scenario:
    """DPT-101 zero drifts +30 Pa/h for 24 h (impulse line fouling, assumed rate; 720 Pa, about
    0.43 m of interface by the end). check_h: routine operator interface reading every check_h
    hours (first one half an interval in); on_request: the operator also answers ADV-110."""
    tag = "none" if check_h is None else f"{check_h:g}h"
    name = "dp_drift_slow" if check_h is None and not on_request else \
        f"dp_drift_checks_{tag}" + ("_req" if on_request else "")
    per = None if check_h is None else check_h * H
    return Scenario(name, f"DPT-101 drifts +30 Pa/h from 1.0 h for 24 h; checks every {tag}"
                    + (", and on request" if on_request else "") + ".", 24 * H,
                    faults=[SensorDrift("DPT-101", 1.0 * H, rate_per_h=30.0)],
                    sight_glass_period_s=per, sight_glass_offset_s=(-per / 2 if per else 0.0),
                    sight_glass_on_request=on_request)


def dp_drift_with_checks() -> Scenario:
    """The headline case: once-per-shift (12 h) readings plus answering ADV-110."""
    s = dp_drift_slow(12.0, True)
    s.name = "dp_drift_with_checks"
    return s


CATALOG = {f().name: f for f in (surge, stuck_dump_valve, sluggish_dump_valve, foaming,
                                 slugging_flow, level_drift, dp_drift, dp_zero_shift, outage,
                                 trust_drift, emulsion, emulsion_displacer, emulsion_thin,
                                 gor_step, gor_ramp, gor_step_down, well_switch,
                                 well_switch_silent, dp_drift_slow, dp_drift_with_checks)}
for _h in (8.0, 12.0, 24.0):
    for _rq in (False, True):
        _s = dp_drift_slow(_h, _rq)
        CATALOG[_s.name] = (lambda h=_h, rq=_rq: dp_drift_slow(h, rq))
_s = dp_drift_slow(None, True)
CATALOG[_s.name] = lambda: dp_drift_slow(None, True)
