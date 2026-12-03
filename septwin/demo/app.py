"""FastAPI app for the SepTwin demo (offline, read-only advisory screens).

Each visitor gets their own DemoSession, keyed by a cookie (or an optional
header or query id). The laptop script enables a single-session fallback so a
local curl after opening the page still steps the same board.
"""
from __future__ import annotations

import os
import re
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field
from html import escape as html_escape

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
REPO = Path(__file__).resolve().parents[2]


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


@app.post("/api/what-if/prefetch")
def what_if_prefetch(body: WhatIfBody, request: Request, response: Response):
    """Start the what-if in the background so a later /api/what-if can return at once."""
    session = resolve_session(request, response)
    session.prefetch_whatif(
        horizon_s=body.horizon_s, choke_frac=body.choke_frac,
        interface_sp=body.interface_sp, dt=body.dt)
    st = session.whatif_precompute_state()
    return {"ok": True, "simulated": True, "session_id": session.sid,
            "cached": st["cached"], "inflight": st["inflight"], "t": st["t"]}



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


@app.get("/api/addons")
def addons_status():
    """Optional additions status. Present even in the plain demo (values are null)."""
    cur = getattr(app.state, "addons", None) or {}
    opc = cur.get("opcua") if isinstance(cur, dict) else None
    ts = cur.get("timeseries") if isinstance(cur, dict) else None
    return {
        "simulated": True,
        "opcua": opc.stats() if opc is not None else None,
        "timeseries": ts.stats() if ts is not None else None,
    }


def _md_inline(text: str) -> str:
    """Render inline markdown: code spans and bold. Text is HTML-escaped first."""
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if len(part) >= 2 and part.startswith("`") and part.endswith("`"):
            out.append("<code>" + html_escape(part[1:-1]) + "</code>")
        else:
            s = html_escape(part)
            s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
            out.append(s)
    return "".join(out)


def _md_table_sep(line: str) -> bool:
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if not cells or not line.strip():
        return False
    return all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells)


def _md_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _md_list_marker(line: str):
    m = re.match(r"^(\s*)(?:[-*]|\d+\.)\s+(.*)$", line)
    if not m:
        return None
    indent = len(m.group(1).expandtabs(4))
    kind = "ol" if re.match(r"^\s*\d+\.", line) else "ul"
    return indent, kind, m.group(2)


def _md_to_html(src: str) -> str:
    """Small built-in converter: headings, bold, lists, tables, code spans and fences."""
    lines = src.replace("\r\n", "\n").split("\n")
    html: list[str] = []
    i = 0
    n = len(lines)

    def starts_table(idx: int) -> bool:
        return idx + 1 < n and "|" in lines[idx] and _md_table_sep(lines[idx + 1])

    def is_new_block(idx: int) -> bool:
        if idx >= n:
            return True
        nxt = lines[idx]
        if not nxt.strip():
            return True
        if nxt.lstrip().startswith("#") or nxt.strip().startswith("```") or starts_table(idx):
            return True
        return False

    def parse_list(min_indent: int) -> str:
        nonlocal i
        marker = _md_list_marker(lines[i])
        if marker is None:
            return ""
        base_indent, kind, _ = marker
        items: list[str] = []
        while i < n:
            marker = _md_list_marker(lines[i])
            if marker is None or marker[0] < min_indent:
                break
            indent, item_kind, text = marker
            if indent > base_indent:
                if items:
                    items[-1] += parse_list(indent)
                else:
                    break
                continue
            if indent < base_indent or item_kind != kind:
                break
            i += 1
            cont = []
            while i < n and lines[i].strip() and _md_list_marker(lines[i]) is None and not is_new_block(i):
                # wrapped continuation of this item (usually indented)
                cont.append(lines[i].strip())
                i += 1
            item = _md_inline(text if not cont else text + " " + " ".join(cont))
            if i < n and _md_list_marker(lines[i]) is not None and _md_list_marker(lines[i])[0] > indent:
                item += parse_list(_md_list_marker(lines[i])[0])
            items.append(item)
        tag = kind
        return f"<{tag}>" + "".join(f"<li>{it}</li>" for it in items) + f"</{tag}>"

    while i < n:
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            if i < n:
                i += 1
            html.append("<pre>" + html_escape("\n".join(buf)) + "</pre>")
            continue
        heading = re.match(r"^(#{1,4})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            html.append(f"<h{level}>{_md_inline(heading.group(2))}</h{level}>")
            i += 1
            continue
        if starts_table(i):
            header = _md_row(line)
            i += 2
            body_rows = []
            while i < n and "|" in lines[i] and lines[i].strip() and not _md_table_sep(lines[i]):
                body_rows.append(_md_row(lines[i]))
                i += 1
            thead = "<thead><tr>" + "".join(f"<th>{_md_inline(c)}</th>" for c in header) + "</tr></thead>"
            tbody = "<tbody>" + "".join(
                "<tr>" + "".join(f"<td>{_md_inline(c)}</td>" for c in row) + "</tr>"
                for row in body_rows
            ) + "</tbody>"
            html.append("<table>" + thead + tbody + "</table>")
            continue
        if _md_list_marker(line) is not None:
            html.append(parse_list(_md_list_marker(line)[0]))
            continue
        if not stripped:
            i += 1
            continue
        para = [line]
        i += 1
        while i < n and lines[i].strip() and _md_list_marker(lines[i]) is None and not is_new_block(i):
            if lines[i].lstrip().startswith("#"):
                break
            para.append(lines[i])
            i += 1
        html.append("<p>" + _md_inline(" ".join(para)) + "</p>")
    return "\n".join(html)


def _evidence_html(title: str, inner_html: str) -> HTMLResponse:
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html_escape(title)}</title>
<style>
html, body {{ margin: 0; padding: 0; background: #d2d2d2; color: #1a1a1a;
  font-family: "Liberation Sans", "Noto Sans", "DejaVu Sans", Arial, sans-serif;
  font-size: 18px; line-height: 1.4; overflow-x: hidden; }}
main {{ max-width: min(1100px, 100%); margin: 0 auto; padding: 16px 18px 32px;
  overflow-x: hidden; overflow-wrap: anywhere; word-break: break-word; }}
h1 {{ font-size: 28px; margin: 0 0 12px; overflow-wrap: anywhere; }}
h2 {{ font-size: 24px; margin: 18px 0 8px; overflow-wrap: anywhere; }}
h3 {{ font-size: 20px; margin: 16px 0 8px; overflow-wrap: anywhere; }}
h4 {{ font-size: 18px; margin: 14px 0 8px; overflow-wrap: anywhere; }}
p, li {{ font-size: 18px; margin: 0 0 10px; overflow-wrap: anywhere; }}
p.note {{ font-size: 18px; margin: 0 0 16px; }}
ul, ol {{ margin: 0 0 12px; padding-left: 1.3em; }}
table {{ width: 100%; border-collapse: collapse; margin: 8px 0 14px; table-layout: auto; }}
th, td {{ border: 1px solid #737373; padding: 6px 8px; text-align: left; vertical-align: top;
  font-size: 18px; overflow-wrap: anywhere; word-break: break-word; }}
th {{ background: #ececec; font-weight: 700; }}
code {{ font-size: 17px; overflow-wrap: anywhere; word-break: break-word; }}
pre {{ font-size: 16px; line-height: 1.35; white-space: pre-wrap; overflow-wrap: anywhere;
  word-break: break-word; background: #ececec; border: 1px solid #737373; padding: 14px;
  max-width: 100%; overflow-x: hidden; margin: 0 0 14px; }}
</style>
</head>
<body>
<main>
<h1>{html_escape(title)}</h1>
<p class="note">This is a read-only evidence page. It does not change the demo session. Close this tab to return to the demo.</p>
{inner_html}
</main>
</body>
</html>
"""
    return HTMLResponse(page)


@app.get("/evidence/dwsim")
def evidence_dwsim():
    path = REPO / "results" / "dwsim_crosscheck.md"
    if not path.is_file():
        raise HTTPException(404, "DWSIM cross-check report is not in this copy of the repo")
    return _evidence_html(
        "DWSIM cross-check report (read only)",
        _md_to_html(path.read_text(encoding="utf-8")),
    )


def _python_excerpt(path: Path, def_name: str) -> str:
    """Return a def or async def block from a Python file, including its docstring."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = None
    indent = None
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith(f"def {def_name}(") or stripped.startswith(f"async def {def_name}("):
            start = i
            indent = len(line) - len(stripped)
            break
    if start is None:
        return f"(Could not find {def_name} in {path.name})"
    chunk = [lines[start]]
    for line in lines[start + 1:]:
        if not line.strip():
            chunk.append(line)
            continue
        cur = len(line) - len(line.lstrip())
        if cur <= indent and (line.lstrip().startswith("def ") or line.lstrip().startswith("async def ") or line.lstrip().startswith("class ")):
            break
        chunk.append(line)
    while chunk and not chunk[-1].strip():
        chunk.pop()
    return "\n".join(chunk)


@app.get("/evidence/opcua")
def evidence_opcua():
    link_path = REPO / "septwin" / "addons" / "opcua" / "link.py"
    client_path = REPO / "septwin" / "addons" / "opcua" / "client.py"
    inner = (
        "<p>Open Platform Communications Unified Architecture (OPC UA) is the standard "
        "way plant systems publish readings. SepTwin only publishes a packet, then reads "
        "it back. There is no write call.</p>"
        f"<p>From <code>{html_escape(str(link_path.relative_to(REPO)))}</code> (lock-step transfer):</p>"
        f"<pre>{html_escape(_python_excerpt(link_path, 'transfer'))}</pre>"
        f"<p>From <code>{html_escape(str(client_path.relative_to(REPO)))}</code> (the Read service call):</p>"
        f"<pre>{html_escape(_python_excerpt(client_path, 'read_packet'))}</pre>"
    )
    return _evidence_html(
        "Open Platform Communications Unified Architecture (OPC UA) read path (read only)",
        inner,
    )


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
