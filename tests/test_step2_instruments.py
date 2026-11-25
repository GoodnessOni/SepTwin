"""Step 2: instrument layer and injected faults (all results simulated)."""
import statistics as stats

import pytest

from septwin.params import VESSEL as P, NOISE
from septwin import scenarios as sc
from septwin.field.instruments import BASIC_TAGS

HIDDEN = ("interface", "h_i", "wc", "water_cut", "q_in", "carry", "water_in_oil", "foam")


def _run(st, seconds, every=None):
    out = []
    for k in range(int(seconds)):
        m = st.step()
        if every and k % every == 0:
            out.append((m, st.truth))
    return out


def test_published_tags_are_incomplete_and_hide_truth():
    st_b = sc.quiet(1).station(dp_fitted=True)
    st_a = sc.quiet(1).station(dp_fitted=False, sight_glass_period_s=4 * 3600)
    mb, ma = st_b.step(), st_a.step()
    assert set(mb.values) == set(BASIC_TAGS) | {"DPT-101"}
    assert set(ma.values) == set(BASIC_TAGS) | {"LG-101"}
    for m in (ma, mb):
        for tag in m.values:
            assert not any(h in tag.lower() for h in HIDDEN)


def test_sight_glass_only_every_four_hours():
    st = sc.quiet(9).station(dp_fitted=False, sight_glass_period_s=4 * 3600)
    stamps = {m.stamps["LG-101"] for m, _ in _run(st, 9 * 3600, every=60)}
    assert len(stamps) == 3     # readings at 0 h, 4 h and 8 h


def test_noise_levels_match_appendix_a():
    s = sc.quiet(2)
    s.variation = False
    rows = _run(s.station(seed=7), 2 * 3600, every=10)
    lt = [m.values["LT-101"] - tr.h_l for m, tr in rows]
    dp_err = [m.values["DPT-101"] - 9.81 * (P.rho_water * tr.h_i + P.rho_oil * (tr.h_l - tr.h_i))
              for m, tr in rows]
    fo = [m.values["FT-101O"] / tr.q_oil_m3h - 1 for m, tr in rows]
    assert stats.pstdev(lt) == pytest.approx(NOISE.level_m, rel=0.15)
    assert stats.pstdev(dp_err) == pytest.approx(NOISE.dp_pa, rel=0.15)
    assert stats.pstdev(fo) == pytest.approx(NOISE.flow_frac, rel=0.15)


def test_level_drift_moves_true_level_but_board_looks_steady():
    rows = _run(sc.level_drift().station(), 4 * 3600, every=60)
    m, tr = rows[-1]
    # 3 h at +0.10 m/h: LIC holds the drifted reading, so the true level falls about 0.30 m
    assert tr.h_l == pytest.approx(P.level_sp - 0.30, abs=0.05)
    assert abs(m.values["LT-101"] - P.level_sp) < 0.05


def test_dp_drift_changes_only_the_reading():
    rows = _run(sc.dp_drift().station(seed=2), 4 * 3600, every=60)
    m, tr = rows[-1]
    true_dp = 9.81 * (P.rho_water * tr.h_i + P.rho_oil * (tr.h_l - tr.h_i))
    assert m.values["DPT-101"] - true_dp == pytest.approx(900.0, abs=150.0)
    assert abs(tr.h_i - P.interface_sp) < 0.05


def test_stuck_dump_valve_hides_a_rising_interface():
    st = sc.stuck_dump_valve().station(seed=1)
    rows = _run(st, 4 * 3600, every=60)
    pos = [tr.u_water for m, tr in rows if m.t > 0.5 * 3600 + 60]
    assert max(pos) - min(pos) < 1e-9                     # frozen
    m, tr = rows[-1]
    assert tr.h_i > 0.95                                  # true interface climbed
    assert tr.water_in_oil > 0.02                         # off-spec oil
    assert abs(m.values["LT-101"] - P.level_sp) < 0.05    # board still steady
    assert abs(m.values["FT-101W"] - rows[20][0].values["FT-101W"]) < 6.0


def test_sluggish_dump_valve_lags_its_command():
    st = sc.sluggish_dump_valve().station(seed=1)
    gap_fault = 0.0
    for _ in range(4 * 3600):
        st.step()
        wv = st.plant.water_valve
        if st.t > 3600:
            gap_fault = max(gap_fault, abs(wv.command - wv.position))
    healthy = sc.Scenario("h", "", 4 * 3600, events=sc.sluggish_dump_valve().events).station(seed=1)
    gap_ok = 0.0
    for _ in range(4 * 3600):
        healthy.step()
        wv = healthy.plant.water_valve
        if healthy.t > 3600:
            gap_ok = max(gap_ok, abs(wv.command - wv.position))
    assert gap_fault > 3 * gap_ok
    assert st.plant.water_valve.mode == "sluggish"


def test_foaming_raises_carry_over_and_fools_the_level_transmitter():
    rows = _run(sc.foaming().station(seed=4), 3 * 3600, every=60)
    m, tr = rows[-1]
    base = rows[50][1]                                    # before foam
    assert tr.foam == pytest.approx(1.0)
    assert tr.water_in_oil > 3 * base.water_in_oil
    assert tr.q_lco_m3h > 2.0
    assert tr.h_l == pytest.approx(P.level_sp - 0.15, abs=0.04)
    assert m.values["LT-101"] == pytest.approx(P.level_sp, abs=0.05)


def test_slugging_makes_level_and_flows_swing():
    st = sc.slugging_flow().station(seed=5)
    rows = _run(st, 4 * 3600, every=10)
    before = [tr.q_in_m3h for m, tr in rows if m.t < 3600]
    during = [tr.q_in_m3h for m, tr in rows if m.t > 3600]
    oil_during = [m.values["FT-101O"] for m, tr in rows if m.t > 3600]
    assert max(during) - min(during) > 50.0 > max(before) - min(before)
    assert max(oil_during) - min(oil_during) > 30.0
    err = st.plant.balance_errors()
    assert abs(err["liquid_m3"]) < 1e-6 and err["clamp"] == 0.0


def test_outage_freezes_published_values_but_local_loops_run():
    st = sc.outage().station(seed=6)
    rows = _run(st, 3 * 3600, every=30)
    frozen = [m for m, tr in rows if 3600 + 30 < m.t < 3600 + 1200]
    assert len({m.values["LT-101"] for m in frozen}) == 1
    assert all(m.t - m.stamps["LT-101"] > 25 for m in frozen)
    after = [m for m, tr in rows if m.t > 3600 + 1300]
    assert after[-1].t - after[-1].stamps["LT-101"] == 0
    # the plant kept running normally under its local loops
    assert abs(rows[-1][1].h_l - P.level_sp) < 0.05
