"""FastAPI app for the SepTwin laptop demo (offline, read-only advisory screens)."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from septwin.demo.session import (
    DEFAULT_SCENARIO, DEFAULT_SEED, SCENARIOS, SPEEDS, DemoSession)

STATIC = Path(__file__).resolve().parent / "static"
SESSION: DemoSession | None = None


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


def get_session() -> DemoSession:
    if SESSION is None:
        raise HTTPException(503, "Demo session is not ready")
    return SESSION


@asynccontextmanager
async def lifespan(app: FastAPI):
    global SESSION
    SESSION = DemoSession()
    SESSION.start_clock()
    yield
    SESSION.stop_clock()
    SESSION = None


app = FastAPI(title="SepTwin demo", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/scenarios")
def list_scenarios():
    return {"scenarios": [{"id": k, "title": v} for k, v in SCENARIOS.items()],
            "speeds": list(SPEEDS)}


@app.get("/api/state")
def state():
    return get_session().snapshot()


@app.post("/api/session")
def new_session(body: SessionNew):
    try:
        get_session().reset(body.scenario, body.seed)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return get_session().snapshot()


@app.post("/api/session/start")
def start_session():
    get_session().play()
    return get_session().snapshot()


@app.post("/api/session/pause")
def pause_session():
    get_session().pause()
    return get_session().snapshot()


@app.post("/api/session/reset")
def reset_session():
    s = get_session()
    s.reset(s.scenario, s.seed)
    return s.snapshot()


@app.post("/api/session/speed")
def set_speed(body: SpeedBody):
    try:
        get_session().set_speed(body.speed)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return get_session().snapshot()


@app.post("/api/session/step")
def step_session(body: StepBody):
    """Advance plant time by a number of seconds. Used by tests and rehearsals."""
    return get_session().step(body.seconds)


@app.post("/api/alarms/{aid}/acknowledge")
def ack_alarm(aid: str):
    try:
        return get_session().acknowledge(aid)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.post("/api/alarms/{aid}/hold")
def hold_alarm(aid: str, body: HoldBody | None = None):
    minutes = body.minutes if body is not None else 30.0
    try:
        return get_session().hold(aid, minutes=minutes)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.post("/api/alarms/{aid}/dismiss")
def dismiss_alarm(aid: str):
    try:
        return get_session().dismiss(aid)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.post("/api/what-if")
def what_if(body: WhatIfBody):
    """Fork the plant and compare do-nothing against operator options. Read only."""
    try:
        return get_session().whatif(
            horizon_s=body.horizon_s, choke_frac=body.choke_frac,
            interface_sp=body.interface_sp, dt=body.dt)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.websocket("/ws")
async def ws_state(ws: WebSocket):
    await ws.accept()
    session = get_session()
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
    try:
        await ws.send_json(session.snapshot())
        while True:
            try:
                snap = await asyncio.wait_for(queue.get(), timeout=2.0)
                await ws.send_json(snap)
            except asyncio.TimeoutError:
                # heartbeat so a quiet board still looks live, and polling-free clients stay in sync
                await ws.send_json(session.snapshot())
    except WebSocketDisconnect:
        pass
    finally:
        session.unsubscribe(push)
