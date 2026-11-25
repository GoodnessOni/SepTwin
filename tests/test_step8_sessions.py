"""Per-visitor demo sessions: isolation, cap and idle expiry."""
import os
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import pytest
from fastapi.testclient import TestClient

from septwin.demo.app import app
from septwin.demo.session import COOKIE_NAME, SESSION_HEADER, SessionLimitError, SessionRegistry


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _sid_of(response) -> str:
    return response.cookies.get(COOKIE_NAME)


def _state(client, sid, **kwargs):
    return client.get("/api/state", cookies={COOKIE_NAME: sid}, **kwargs)


def _post(client, path, sid, json=None):
    return client.post(path, json=json, cookies={COOKIE_NAME: sid})


def test_two_clients_are_isolated(client):
    client.cookies.clear()
    a = client.get("/api/state")
    sid_a = _sid_of(a)
    client.cookies.clear()
    b = client.get("/api/state")
    sid_b = _sid_of(b)
    assert sid_a and sid_b and sid_a != sid_b

    ra = _post(client, "/api/session", sid_a, {"scenario": "quiet", "seed": 0})
    assert ra.status_code == 200
    _post(client, "/api/session/step", sid_a, {"seconds": 600})
    # acknowledgements and speed on A must not appear on B
    _post(client, "/api/session/speed", sid_a, {"speed": 10})

    rb = _post(client, "/api/session", sid_b, {"scenario": "surge", "seed": 2})
    assert rb.status_code == 200
    assert rb.json()["t"] < 5

    sa = _state(client, sid_a).json()
    sb = _state(client, sid_b).json()
    assert sa["session_id"] == sid_a
    assert sb["session_id"] == sid_b
    assert sa["scenario"] == "quiet"
    assert sb["scenario"] == "surge"
    assert sa["t"] >= 600
    assert sb["t"] < 5
    assert sa["speed"] == 10
    assert sb["speed"] == 60


def test_header_and_query_select_the_same_session(client):
    client.cookies.clear()
    r = client.get("/api/state")
    sid = _sid_of(r)
    client.cookies.clear()
    stepped = client.post(
        "/api/session/step",
        json={"seconds": 120},
        headers={SESSION_HEADER: sid},
    )
    assert stepped.status_code == 200
    assert stepped.json()["t"] >= 120
    via_query = client.get("/api/state", params={"sid": sid})
    assert via_query.status_code == 200
    assert via_query.json()["session_id"] == sid
    assert via_query.json()["t"] >= 120


def test_idle_expiry_does_not_affect_the_other_visitor(client):
    registry = client.app.state.registry
    client.cookies.clear()
    a = client.get("/api/state")
    sid_a = _sid_of(a)
    _post(client, "/api/session", sid_a, {"scenario": "quiet", "seed": 1})
    _post(client, "/api/session/step", sid_a, {"seconds": 300})
    client.cookies.clear()
    b = client.get("/api/state")
    sid_b = _sid_of(b)
    _post(client, "/api/session", sid_b, {"scenario": "foaming", "seed": 3})

    sess_a = registry.get(sid_a)
    assert sess_a is not None
    sess_a.last_used = time.monotonic() - (registry.idle_s + 1)

    # A has expired: the same cookie gets a fresh board, B is untouched.
    client.cookies.clear()
    again = client.get("/api/state", cookies={COOKIE_NAME: sid_a})
    assert again.status_code == 200
    sid_new = again.json()["session_id"]
    assert sid_new != sid_a
    assert again.json()["t"] < 5
    assert registry.get(sid_a) is None

    sb = _state(client, sid_b).json()
    assert sb["session_id"] == sid_b
    assert sb["scenario"] == "foaming"


def test_visitor_cap_message_on_third_session(client):
    registry = client.app.state.registry
    old_cap = registry.cap
    # Do not call close_all (it stops the sweeper). Shrink the cap after two visits.
    client.cookies.clear()
    sids = []
    for _ in range(2):
        client.cookies.clear()
        r = client.get("/api/state")
        assert r.status_code == 200
        sids.append(_sid_of(r))
    # If the module already had leftover sessions from earlier tests in this
    # function-scoped app... this fixture is function-scoped, so only these.
    assert len(set(sids)) == 2
    registry.cap = 2
    try:
        client.cookies.clear()
        r = client.get("/api/state")
        assert r.status_code == 503
        detail = r.json()["detail"]
        assert "visitor limit" in detail
        assert "2 sessions" in detail
    finally:
        registry.cap = old_cap


def test_registry_evicts_idle_sessions_directly():
    reg = SessionRegistry(cap=5, idle_s=0.2, fallback=False)
    try:
        a = reg.resolve(None)
        b = reg.resolve(None)
        assert a.sid != b.sid
        assert reg.count() == 2
        a.last_used = time.monotonic() - 1.0
        dropped = reg.evict_expired()
        assert a.sid in dropped
        assert reg.count() == 1
        assert reg.get(b.sid) is b
        with pytest.raises(SessionLimitError) as exc:
            # fill to cap (b still live, create 4 more would be cap 5; set cap 1)
            reg.cap = 1
            reg.resolve(None)
        assert "visitor limit" in exc.value.message
        assert "1 sessions" in exc.value.message
    finally:
        reg.close_all()


def test_fallback_lets_a_cookieless_request_join_the_only_session(client):
    registry = client.app.state.registry
    old = registry.fallback
    registry.fallback = True
    try:
        client.cookies.clear()
        first = client.get("/api/state")
        sid = _sid_of(first)
        _post(client, "/api/session/step", sid, {"seconds": 90})
        client.cookies.clear()
        # No cookie, exactly one session: this is the laptop curl path.
        joined = client.post("/api/session/step", json={"seconds": 10})
        assert joined.status_code == 200
        assert joined.json()["session_id"] == sid
        assert joined.json()["t"] >= 100
    finally:
        registry.fallback = old
