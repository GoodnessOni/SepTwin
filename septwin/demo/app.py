"""FastAPI app for the SepTwin demo (offline, read-only advisory screens).

Each visitor gets their own DemoSession, keyed by a cookie (or an optional
header or query id). The laptop script enables a single-session fallback so a
local curl after opening the page still steps the same board.
"""
from __future__ import annotations

import os
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from septwin.demo.session import (
    COOKIE_NAME,
    DEFAULT_SCENARIO,
    DEFAULT_SEED,
    SCENARIOS,
    SESSION_HEADER,
    SPEEDS,
    AmbiguousSessionError,
    SessionLimitError,
    SessionRegistry,
)

STATIC = Path(__file__).resolve().parent / "static"


class SessionNew(BaseModel):
    scenario: str = DEFAULT_SCENARIO
    seed: int = DEFAULT_SEED


class SpeedBody(BaseModel):
    speed: int


class StepBody(BaseModel):
    seconds: int = Field(1, ge=0, le=24 * 3600)


class HoldBody(BaseModel):
    minutes: float = Field(30.0, gt=0, le=24 * 60)


class WhatIfBody(BaseModel):
    horizon_s: float = Field(3 * 3600.0, gt=0, le=24 * 3600)
    choke_frac: float = Field(0.20, ge=0.0, lt=0.9)
    interface_sp: float = Field(0.45, gt=0.05, lt=2.0)
    dt: float = Field(5.0, ge=1.0, le=30.0)


def _sid_from_request(request: Request) -> str | None:
    header = request.headers.get(SESSION_HEADER)
    if header and header.strip():
        return header.strip()
    query = request.query_params.get("sid")
    if query and query.strip():
        return query.strip()
    cookie = request.cookies.get(COOKIE_NAME)
    if cookie and cookie.strip():
        return cookie.strip()
    return None


def _set_cookie(response: Response, session, registry: SessionRegistry) -> None:
    # Idle expiry is the real lifetime; the cookie outlives it by a short margin
    # so a returning visitor gets a clean new board instead of a missing cookie.
    max_age = max(60, int(registry.idle_s) + 60)
    response.set_cookie(
        COOKIE_NAME,
        session.sid,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        path="/",
    )


def _http_error(exc: SessionLimitError | AmbiguousSessionError) -> HTTPException:
    code = 503 if isinstance(exc, SessionLimitError) else 409
    return HTTPException(status_code=code, detail=exc.message)


def resolve_session(request: Request, response: Response):
    registry: SessionRegistry | None = getattr(request.app.state, "registry", None)
    if registry is None:
        raise HTTPException(503, "Demo sessions are not ready")
    try:
        session = registry.resolve(_sid_from_request(request))
    except (SessionLimitError, AmbiguousSessionError) as exc:
        raise _http_error(exc) from exc
    _set_cookie(response, session, registry)
    return session


def _snapshot(session) -> dict:
    snap = session.snapshot()
    snap["session_id"] = session.sid
    return snap


@asynccontextmanager
async def lifespan(app: FastAPI):
    registry = SessionRegistry()
    # Load the model at start-up so the first visitor is not paying the cost.
    registry._ml_model()
    app.state.registry = registry
    auto = os.environ.get("SEPTWIN_GRAFANA_AUTO", "").strip().lower()
    if auto in ("1", "true", "yes"):
        try:
            from septwin.addons.grafana.control import attach_sink_if_influx_up
            attach_sink_if_influx_up()
        except Exception:
            pass
    yield
    registry.close_all()
    app.state.registry = None
    try:
        from septwin.addons.grafana.control import close_sink
        close_sink()
    except Exception:
        pass


app = FastAPI(title="SepTwin demo", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.get("/")
def index(request: Request):
    response = FileResponse(STATIC / "index.html")
    registry: SessionRegistry | None = getattr(request.app.state, "registry", None)
    if registry is None:
        return response
    try:
        session = registry.resolve(_sid_from_request(request))
        _set_cookie(response, session, registry)
    except (SessionLimitError, AmbiguousSessionError):
        # Serve the page anyway; the API calls show a friendly message.
        pass
    return response


@app.get("/api/scenarios")
def list_scenarios():
    return {"scenarios": [{"id": k, "title": v} for k, v in SCENARIOS.items()],
            "speeds": list(SPEEDS)}


@app.get("/api/state")
def state(request: Request, response: Response):
    return _snapshot(resolve_session(request, response))


@app.post("/api/session")
def new_session(body: SessionNew, request: Request, response: Response):
    session = resolve_session(request, response)
    try:
        session.reset(body.scenario, body.seed)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return _snapshot(session)


@app.post("/api/session/start")
def start_session(request: Request, response: Response):
    session = resolve_session(request, response)
    session.play()
    return _snapshot(session)


@app.post("/api/session/pause")
def pause_session(request: Request, response: Response):
    session = resolve_session(request, response)
    session.pause()
    return _snapshot(session)


@app.post("/api/session/reset")
def reset_session(request: Request, response: Response):
    session = resolve_session(request, response)
    session.reset(session.scenario, session.seed)
    return _snapshot(session)


@app.post("/api/session/speed")
def set_speed(body: SpeedBody, request: Request, response: Response):
    session = resolve_session(request, response)
    try:
        session.set_speed(body.speed)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return _snapshot(session)


@app.post("/api/session/step")
def step_session(body: StepBody, request: Request, response: Response):
    """Advance plant time by a number of seconds. Used by tests and rehearsals."""
    session = resolve_session(request, response)
    snap = session.step(body.seconds)
    snap["session_id"] = session.sid
    return snap


@app.post("/api/alarms/{aid}/acknowledge")
def ack_alarm(aid: str, request: Request, response: Response):
    session = resolve_session(request, response)
    try:
        snap = session.acknowledge(aid)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    snap["session_id"] = session.sid
    return snap


@app.post("/api/alarms/{aid}/hold")
def hold_alarm(aid: str, request: Request, response: Response, body: HoldBody | None = None):
    session = resolve_session(request, response)
    minutes = body.minutes if body is not None else 30.0
    try:
        snap = session.hold(aid, minutes=minutes)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    snap["session_id"] = session.sid
    return snap


@app.post("/api/alarms/{aid}/dismiss")
def dismiss_alarm(aid: str, request: Request, response: Response):
    session = resolve_session(request, response)
    try:
        snap = session.dismiss(aid)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    snap["session_id"] = session.sid
    return snap


@app.post("/api/what-if")
def what_if(body: WhatIfBody, request: Request, response: Response):
    """Fork the plant and compare do-nothing against operator options. Read only."""
    session = resolve_session(request, response)
    try:
        result = session.whatif(
            horizon_s=body.horizon_s, choke_frac=body.choke_frac,
            interface_sp=body.interface_sp, dt=body.dt)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    result["session_id"] = session.sid
    return result



def _grafana_status_payload():
    from septwin.addons.grafana.control import status as grafana_status
    return grafana_status()


@app.get("/api/grafana/status")
def grafana_status_endpoint():
    try:
        return _grafana_status_payload()
    except Exception as exc:
        return {"simulated": True, "phase": "failed", "grafana_healthy": False,
                "influx_up": False, "dashboard_url": "http://127.0.0.1:3000",
                "saved_view": "/api/grafana/saved-view", "wait_s": 90,
                "error": str(exc)[:200], "saved_view_exists": True}


@app.post("/api/grafana/start")
def grafana_start_endpoint():
    """Start the optional Grafana stack in the background. Never blocks the demo."""
    try:
        from septwin.addons.grafana.control import request_start
        return request_start()
    except Exception as exc:
        return {"simulated": True, "phase": "failed", "grafana_healthy": False,
                "influx_up": False, "dashboard_url": "http://127.0.0.1:3000",
                "saved_view": "/api/grafana/saved-view", "wait_s": 90,
                "error": str(exc)[:200], "saved_view_exists": True}


@app.get("/api/grafana/saved-view")
def grafana_saved_view():
    from septwin.addons.grafana.control import saved_view_path
    path = saved_view_path()
    if not path.is_file():
        raise HTTPException(404, "Saved Grafana view is not in this copy of the repo")
    return FileResponse(path, media_type="image/png", filename="grafana_dashboard.png")


@app.websocket("/ws")
async def ws_state(ws: WebSocket):
    registry: SessionRegistry | None = getattr(ws.app.state, "registry", None)
    sid = (
        (ws.query_params.get("sid") or "").strip()
        or (ws.cookies.get(COOKIE_NAME) or "").strip()
        or (ws.headers.get(SESSION_HEADER.lower()) or "").strip()
        or None
    )
    try:
        if registry is None:
            await ws.close(code=1013)
            return
        session = registry.resolve(sid)
    except (SessionLimitError, AmbiguousSessionError) as exc:
        await ws.accept()
        await ws.send_json({"error": exc.message, "ready": False})
        await ws.close(code=1008)
        return

    await ws.accept()
    queue: asyncio.Queue = asyncio.Queue(maxsize=2)
    loop = asyncio.get_running_loop()

    def push(snap: dict):
        def _put():
            if queue.full():
                try:
                    queue.get_nowait()
                except Exception:
                    pass
            try:
                queue.put_nowait(snap)
            except Exception:
                pass
        loop.call_soon_threadsafe(_put)

    session.subscribe(push)
    session.touch()
    try:
        await ws.send_json(_snapshot(session))
        while True:
            try:
                snap = await asyncio.wait_for(queue.get(), timeout=2.0)
                session.touch()
                if "session_id" not in snap:
                    snap = dict(snap)
                    snap["session_id"] = session.sid
                await ws.send_json(snap)
            except asyncio.TimeoutError:
                # heartbeat so a quiet board still looks live, and polling-free clients stay in sync
                session.touch()
                await ws.send_json(_snapshot(session))
    except WebSocketDisconnect:
        pass
    finally:
        session.unsubscribe(push)
