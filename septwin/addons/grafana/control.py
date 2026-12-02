"""Optional Grafana/InfluxDB view for the laptop demo.

The plain demo must never hang or fail because of this module. Health checks are
short, starting the stack is fire-and-forget, and a missing stack is a status
value, not an exception for the caller.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
GRAFANA_DIR = REPO / "addons" / "grafana"
SAVED_VIEW = REPO / "results" / "grafana_dashboard.png"
DASHBOARD_UID = "septwin-v101"
DASHBOARD_SLUG = "septwin-v101-simulated"
WAIT_S = 90.0
GRAFANA_BASE = os.environ.get("SEPTWIN_GRAFANA_URL", "http://127.0.0.1:3000").rstrip("/")
INFLUX_URL = os.environ.get("SEPTWIN_INFLUX_URL", "http://127.0.0.1:8086").rstrip("/")

_lock = threading.Lock()
_phase = "idle"          # idle, starting, ready, failed, unavailable
_started_mono: float | None = None
_error: str | None = None
_sink = None
_procs: list = []


def dashboard_url() -> str:
    return f"{GRAFANA_BASE}/d/{DASHBOARD_UID}/{DASHBOARD_SLUG}"


def saved_view_path() -> Path:
    return SAVED_VIEW


def _port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.3) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def grafana_healthy(timeout: float = 1.0) -> bool:
    try:
        with urllib.request.urlopen(GRAFANA_BASE + "/api/health", timeout=timeout) as r:
            if r.status != 200:
                return False
            body = json.loads(r.read().decode())
        return body.get("database") == "ok"
    except (urllib.error.URLError, OSError, ValueError, TimeoutError, json.JSONDecodeError):
        return False


def influx_up(timeout: float = 1.0) -> bool:
    try:
        with urllib.request.urlopen(INFLUX_URL + "/ping", timeout=timeout) as r:
            return r.status in (204, 200)
    except (urllib.error.URLError, OSError, TimeoutError, ValueError):
        return False


def _tools_roots() -> list[Path]:
    roots: list[Path] = []
    for key in ("SEPTWIN_TOOLS", "SEPTWIN_TOOLS_DIR"):
        raw = os.environ.get(key)
        if raw:
            roots.append(Path(raw))
    roots.extend((
        Path("/workspace/septwin-tools"),
        Path(r"C:\septwin-tools"),
        REPO.parent / "septwin-tools",
    ))
    home = os.environ.get("GRAFANA_HOME")
    if home:
        roots.append(Path(home).resolve())
        roots.append(Path(home).resolve().parent)
    out = []
    for p in roots:
        try:
            if p.is_dir() and p not in out:
                out.append(p)
        except OSError:
            continue
    return out


def _is_exec(path: Path) -> bool:
    if not path.is_file():
        return False
    if path.suffix.lower() == ".exe":
        return True
    return os.access(path, os.X_OK)


def find_influxd() -> Path | None:
    env = os.environ.get("INFLUXD")
    if env and Path(env).is_file():
        return Path(env)
    names = ("influxd.exe", "influxd")
    for root in _tools_roots():
        for name in names:
            for hit in root.rglob(name):
                if _is_exec(hit):
                    return hit
    return None


def find_grafana() -> tuple[Path, Path] | None:
    """Return (grafana binary, Grafana home directory) or None."""
    env = os.environ.get("GRAFANA_HOME")
    names = ("grafana.exe", "grafana")
    if env:
        home = Path(env)
        for name in names:
            cand = home / "bin" / name
            if cand.is_file():
                return cand, home
    for root in _tools_roots():
        for name in names:
            for hit in root.rglob(name):
                if _is_exec(hit) and hit.parent.name == "bin":
                    return hit, hit.parent.parent
    return None


def _compose_cmd() -> list[str] | None:
    """docker compose or docker-compose, if present. Never waits on a pull."""
    yml = GRAFANA_DIR / "docker-compose.yml"
    if not yml.is_file():
        return None
    docker = shutil.which("docker")
    if docker:
        return [docker, "compose", "-f", str(yml), "up", "-d"]
    compose = shutil.which("docker-compose")
    if compose:
        return [compose, "-f", str(yml), "up", "-d"]
    return None


def _data_dir() -> Path:
    if sys.platform.startswith("win"):
        tools = Path(os.environ.get("SEPTWIN_TOOLS") or r"C:\septwin-tools")
        d = tools / "septwin-data"
    else:
        d = Path(os.environ.get("SEPTWIN_TS_DATA") or (GRAFANA_DIR / "data"))
    (d / "influx").mkdir(parents=True, exist_ok=True)
    (d / "grafana").mkdir(parents=True, exist_ok=True)
    return d


def _spawn(cmd: list[str], env: dict, cwd: Path, log: Path) -> subprocess.Popen:
    log.parent.mkdir(parents=True, exist_ok=True)
    fh = open(log, "ab")
    return subprocess.Popen(
        cmd, cwd=str(cwd), env=env, stdout=fh, stderr=fh,
        start_new_session=True,
    )


def _write_pid(path: Path, pid: int) -> None:
    try:
        path.write_text(str(pid))
    except OSError:
        pass


def _start_missing() -> str | None:
    """Start InfluxDB and/or Grafana if they are down. Return an error string or None."""
    env = os.environ.copy()
    data = _data_dir()
    need_influx = not influx_up()
    need_grafana = (not grafana_healthy()) and (not _port_open(3000))
    started_influx = started_grafana = False
    if need_influx:
        influxd = find_influxd()
        if influxd is not None:
            env.update({
                "INFLUXDB_META_DIR": str(data / "influx" / "meta"),
                "INFLUXDB_DATA_DIR": str(data / "influx" / "data"),
                "INFLUXDB_DATA_WAL_DIR": str(data / "influx" / "wal"),
                "INFLUXDB_HTTP_BIND_ADDRESS": "127.0.0.1:8086",
                "INFLUXDB_BIND_ADDRESS": "127.0.0.1:8088",
                "INFLUXDB_REPORTING_DISABLED": "true",
                "INFLUXDB_HTTP_LOG_ENABLED": "false",
                "INFLUXDB_DATA_QUERY_LOG_ENABLED": "false",
            })
            proc = _spawn([str(influxd)], env, influxd.parent, data / "influxd.log")
            _procs.append(proc)
            _write_pid(data / "influxd.pid", proc.pid)
            started_influx = True
    if need_grafana:
        found = find_grafana()
        if found is not None:
            binary, home = found
            env.update({
                "SEPTWIN_INFLUX_URL": INFLUX_URL,
                "SEPTWIN_GRAFANA_DASHBOARDS": str(GRAFANA_DIR / "dashboards"),
                "GF_PATHS_PROVISIONING": str(GRAFANA_DIR / "provisioning"),
                "GF_PATHS_DATA": str(data / "grafana"),
                "GF_PATHS_LOGS": str(data / "grafana"),
            })
            cmd = [str(binary), "server", "--homepath", str(home),
                   "--config", str(GRAFANA_DIR / "grafana.ini")]
            proc = _spawn(cmd, env, home, data / "grafana.log")
            _procs.append(proc)
            _write_pid(data / "grafana.pid", proc.pid)
            started_grafana = True
    still_need = (need_influx and not started_influx) or (need_grafana and not started_grafana)
    if still_need and need_influx and need_grafana and not started_influx and not started_grafana:
        # Both were down and local binaries were missing. Try the repo compose file.
        cmd = _compose_cmd()
        if cmd is not None:
            try:
                _spawn(cmd, env, GRAFANA_DIR, data / "compose.log")
                return None
            except Exception as exc:
                return f"Could not start docker compose: {exc}"[:200]
    if need_influx and not started_influx:
        return "InfluxDB is not running and influxd was not found (set INFLUXD, unpack it under septwin-tools, or install Docker to use addons/grafana/docker-compose.yml)."
    if need_grafana and not started_grafana:
        return "Grafana is not running and the Grafana binary was not found (set GRAFANA_HOME, unpack it under septwin-tools, or install Docker to use addons/grafana/docker-compose.yml)."
    return None


def attach_sink_if_influx_up():
    """Start the Influx sink if InfluxDB is reachable. Safe to call repeatedly."""
    global _sink
    if not influx_up():
        return None
    from septwin.addons.grafana.influx_sink import InfluxSink
    from septwin.demo import session as demo_session
    with _lock:
        if _sink is None:
            _sink = InfluxSink(url=INFLUX_URL)
        demo_session.set_timeseries_sink(_sink)
        return _sink


def close_sink():
    global _sink
    from septwin.demo import session as demo_session
    with _lock:
        sink, _sink = _sink, None
        demo_session.set_timeseries_sink(None)
    if sink is not None:
        try:
            sink.close()
        except Exception:
            pass


def _watch_until_ready():
    global _phase, _error
    deadline = time.monotonic() + WAIT_S
    while time.monotonic() < deadline:
        if grafana_healthy() and influx_up():
            try:
                attach_sink_if_influx_up()
            except Exception as exc:
                with _lock:
                    _phase = "failed"
                    _error = str(exc)[:200]
                return
            with _lock:
                _phase = "ready"
                _error = None
            return
        time.sleep(1.0)
    with _lock:
        if _phase == "starting":
            _phase = "failed"
            _error = "Grafana did not become ready within 90 seconds."


def request_start() -> dict:
    """If the stack is down, start it in the background. Always returns immediately."""
    global _phase, _started_mono, _error
    if grafana_healthy() and influx_up():
        try:
            attach_sink_if_influx_up()
        except Exception as exc:
            return status() | {"error": str(exc)[:200]}
        with _lock:
            _phase = "ready"
            _error = None
        return status()
    with _lock:
        if _phase == "starting":
            return status()
        _phase = "starting"
        _started_mono = time.monotonic()
        _error = None
    try:
        err = _start_missing()
    except Exception as exc:
        err = str(exc)[:200]
    if err:
        with _lock:
            _phase = "unavailable"
            _error = err
        return status()
    threading.Thread(target=_watch_until_ready, name="septwin-grafana-wait", daemon=True).start()
    return status()


def status() -> dict:
    healthy = grafana_healthy()
    influx = influx_up()
    with _lock:
        phase = _phase
        err = _error
        started = _started_mono
        sink = _sink
    if healthy and influx:
        phase = "ready"
        try:
            attach_sink_if_influx_up()
            sink = _sink
        except Exception as exc:
            err = err or str(exc)[:200]
    waited = None if started is None else max(0.0, time.monotonic() - started)
    return {
        "simulated": True,
        "phase": phase,
        "grafana_healthy": healthy,
        "influx_up": influx,
        "dashboard_url": dashboard_url(),
        "saved_view": "/api/grafana/saved-view",
        "wait_s": WAIT_S,
        "waited_s": None if waited is None else round(waited, 1),
        "error": err,
        "sink": None if sink is None else sink.stats(),
        "saved_view_exists": SAVED_VIEW.is_file(),
    }
