"""Round 4: gas-oil ratio change is not carry-under; one advisory per event; stuck valve is not emulsion."""
from septwin import scenarios as sc
from septwin.runner import run
from septwin.evaluate import chatter_counts
from septwin.twin import ml


def _raises(log, aid):
    return [e for e in log.events if e.get("event") == "raise" and e.get("id") == aid]


def test_gor_step_and_ramp_raise_no_carry_under_or_carry_over():
    for f in (sc.gor_step, sc.gor_ramp, sc.gor_step_down):
        log = run(f(), seed=0, ml=ml.load(), log_every=10)
        assert not _raises(log, "ADV-109"), f().name
        assert not _raises(log, "ADV-102"), f().name


def test_displacer_emulsion_still_caught_once():
    log = run(sc.emulsion_displacer(), seed=0, ml=ml.load(), log_every=10)
    assert len(_raises(log, "ADV-109")) == 1
    assert chatter_counts(log.events) == (0, 0)


def test_stuck_dump_valve_is_not_called_emulsion():
    log = run(sc.stuck_dump_valve(), seed=0, ml=ml.load(), log_every=10)
    assert not _raises(log, "ADV-108")
    r103 = _raises(log, "ADV-103")
    assert r103 and r103[0]["t"] < 1.0 * 3600     # valve stuck at 0.5 h, seen within 30 min


def test_chatter_counter():
    ev = [{"id": "ADV-109", "event": "raise", "t": 0}, {"id": "ADV-109", "event": "clear", "t": 100},
          {"id": "ADV-109", "event": "raise", "t": 400}]
    assert chatter_counts(ev) == (1, 1)


def test_operator_checks_close_dp_drift_gap():
    from septwin.runner import interface_errors
    before = run(sc.dp_drift_slow(), seed=0, ml=ml.load(), log_every=10)
    after = run(sc.dp_drift_with_checks(), seed=0, ml=ml.load(), log_every=10)
    assert interface_errors(after)[0] < 0.5 * interface_errors(before)[0]
    for aid in ("ADV-101", "ADV-102", "ADV-108"):
        assert not _raises(after, aid), aid
    assert _raises(after, "ADV-110")      # the twin asked for the check


def test_adv110_at_most_once_per_eight_hours_and_silent_in_gor():
    after = run(sc.dp_drift_with_checks(), seed=0, ml=ml.load(), log_every=10)
    t110 = [e["t"] for e in after.events if e.get("event") == "raise" and e.get("id") == "ADV-110"]
    assert t110, "still asks for a check"
    assert len(t110) <= 3
    for a, b in zip(t110, t110[1:]):
        assert b - a >= 1800, (a, b)
    log = run(sc.gor_step(), seed=0, ml=ml.load(), log_every=10)
    assert not _raises(log, "ADV-110")
