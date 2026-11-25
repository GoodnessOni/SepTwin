"""Step 1: physics plant and local controllers (all results simulated)."""
import math

import pytest

from septwin import physics as ph
from septwin.params import VESSEL as P, R_GAS
from septwin.field.controllers import PI
from septwin.field.inflow import InflowProfile, InflowStep
from septwin.field.instruments import InstrumentConfig
from septwin.field.station import Station

R, L = P.radius, P.length


def test_geometry_matches_hand_calculations():
    # Hand calculations for R = 1.2 m, L = 7.5 m
    assert ph.segment_area(R, R) == pytest.approx(math.pi * R * R / 2)
    assert ph.segment_area(2 * R, R) == pytest.approx(math.pi * R * R)
    # h = 0.6: A = R^2 acos(0.5) - 0.6 sqrt(1.08) = 1.50796 - 0.62354 = 0.88442 m2
    assert ph.segment_area(0.6, R) == pytest.approx(0.88442, abs=1e-4)
    assert ph.volume_from_level(0.6, R, L) == pytest.approx(6.6332, abs=1e-3)
    # h = 1.4: A = pi R^2 - A(1.0); A(1.0) = 1.44 acos(1/6) - 0.2 sqrt(1.4) = 1.78418
    assert ph.segment_area(1.4, R) == pytest.approx(math.pi * 1.44 - 1.78418, abs=1e-4)
    assert ph.chord_width(0.6, R) == pytest.approx(2 * math.sqrt(1.08))
    assert ph.volume_from_level(2 * R, R, L) == pytest.approx(math.pi * R * R * L)


@pytest.mark.parametrize("h", [0.01, 0.3, 0.6, 1.0, 1.2, 1.4, 2.0, 2.39])
def test_level_volume_inverse(h):
    assert ph.level_from_volume(ph.volume_from_level(h, R, L), R, L) == pytest.approx(h, abs=1e-9)


def test_dp_and_correlations():
    dp = ph.dp_bottom_to_top(1.4, 0.6, 850, 1020)
    assert dp == pytest.approx(9.81 * (1020 * 0.6 + 850 * 0.8))
    # carry-over is small at the setpoint and rises sharply near 1.05 m
    assert ph.water_in_oil(0.6, P) < 0.005
    assert ph.water_in_oil(1.05, P) > 0.05
    h2 = ph.interface_at_fraction(0.02, P)
    assert 0.95 < h2 < 1.05
    assert ph.blowby_index(1.4, P) < 1e-6 and ph.blowby_index(0.4, P) > 0.5


def test_pi_anti_windup_recovers_quickly():
    c = PI(kc=1.0, ti=10.0, sp=0.0, bias=0.5)
    for _ in range(1000):
        c.update(5.0, 1.0)          # saturated high for a long time
    assert c.output == 1.0
    assert c.integral < 10.0         # integral did not wind up
    for _ in range(3):
        c.update(-1.0, 1.0)
    assert c.output < 1.0


def _run(st, seconds):
    for _ in range(int(seconds)):
        st.step()
    return st


def test_quiet_run_holds_setpoints_noise_free():
    st = _run(Station(instruments=InstrumentConfig(noisy=False)), 6 * 3600)
    tr = st.truth
    assert tr.h_l == pytest.approx(P.level_sp, abs=1e-6)
    assert tr.h_i == pytest.approx(P.interface_sp, abs=1e-6)
    assert tr.p_kpa == pytest.approx(P.pressure_sp_kpa, abs=1e-3)


def test_quiet_run_with_noise_and_normal_variation_holds_setpoints():
    st = Station(InflowProfile(variation=True, seed=3), instruments=InstrumentConfig(seed=3))
    worst = dict(h_l=0.0, h_i=0.0, p=0.0)
    for _ in range(6 * 3600):
        st.step()
        tr = st.truth
        worst["h_l"] = max(worst["h_l"], abs(tr.h_l - P.level_sp))
        worst["h_i"] = max(worst["h_i"], abs(tr.h_i - P.interface_sp))
        worst["p"] = max(worst["p"], abs(tr.p_kpa - P.pressure_sp_kpa))
    assert worst["h_l"] < 0.05
    assert worst["h_i"] < 0.05
    assert worst["p"] < 15.0


@pytest.mark.parametrize("noisy", [False, True])
def test_mass_balance_closes_through_a_surge(noisy):
    st = Station(InflowProfile(events=[InflowStep(5400, 5400, 50.0, 0.60)]),
                 instruments=InstrumentConfig(noisy=noisy))
    _run(st, 6 * 3600)
    err = st.plant.balance_errors()
    assert err["clamp"] == 0.0
    assert abs(err["liquid_m3"]) < 1e-6
    assert abs(err["water_m3"]) < 1e-6
    assert abs(err["gas_kmol"]) < 1e-6
    # pressure is consistent with the ideal-gas state
    pl = st.plant
    assert pl.pressure_kpa == pytest.approx(pl.n_gas * R_GAS * P.temperature_k / (pl.v_total - pl.v_l))


def test_surge_saturates_dump_valve_and_causes_carry_over():
    st = Station(InflowProfile(events=[InflowStep(5400, 5400, 50.0, 0.60)]),
                 instruments=InstrumentConfig(noisy=False))
    t2 = None
    peak = 0.0
    for _ in range(6 * 3600):
        st.step()
        tr = st.truth
        peak = max(peak, tr.water_in_oil)
        if t2 is None and tr.water_in_oil > 0.02:
            t2 = tr.t
    assert st.plant.water_valve.position < 0.6           # recovered after the surge
    assert t2 is not None and 1.6 * 3600 < t2 < 2.5 * 3600
    assert 0.05 < peak < 0.3
    # total level stays controlled the whole time (the board looks fine)
    assert abs(st.truth.h_l - P.level_sp) < 0.05
