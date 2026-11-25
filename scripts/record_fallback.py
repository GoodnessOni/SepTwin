#!/usr/bin/env python3
"""Record a fallback walkthrough of the live SepTwin screens.

The recording follows demo/REHEARSAL.md on the inflow-surge scenario (seed 2),
then a short comms-freeze close. Output: demo/septwin-fallback.mp4

Usage (from the repo root, offline):
  OMP_NUM_THREADS=1 .venv/bin/python scripts/record_fallback.py
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import time
import urllib.request
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "demo" / "septwin-fallback.mp4"
DISPLAY = os.environ.get("SEPTWIN_RECORD_DISPLAY", ":93")
HOST = "127.0.0.1"
PORT = int(os.environ.get("SEPTWIN_RECORD_PORT", "8010"))
DEBUG_PORT = int(os.environ.get("SEPTWIN_CDP_PORT", "9223"))
# Match the approved screen mockups in design/.
WIDTH, HEIGHT = 1920, 1080
BASE = f"http://{HOST}:{PORT}"
PROCS: list[subprocess.Popen] = []


def log(msg: str) -> None:
    print(msg, flush=True)


def kill_all() -> None:
    for p in reversed(PROCS):
        if p.poll() is None:
            p.send_signal(signal.SIGTERM)
    time.sleep(0.4)
    for p in reversed(PROCS):
        if p.poll() is None:
            p.kill()


def spawn(args, extra_env=None, out=None) -> subprocess.Popen:
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    p = subprocess.Popen(
        args, env=env, stdout=out or subprocess.DEVNULL,
        stderr=out or subprocess.DEVNULL, cwd=str(ROOT),
    )
    PROCS.append(p)
    return p


def http_json(method: str, path: str, body=None, timeout: float = 30.0):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"content-type": "application/json"} if data else {},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def wait_http(timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            http_json("GET", "/api/scenarios")
            return
        except Exception as e:
            last = e
            time.sleep(0.2)
    raise RuntimeError(f"demo server did not start: {last}")


def wait_until(pred, timeout: float, message: str):
    deadline = time.time() + timeout
    snap = None
    while time.time() < deadline:
        snap = http_json("GET", "/api/state")
        if pred(snap):
            return snap
        time.sleep(0.15)
    raise RuntimeError(message + f" (last t={None if snap is None else snap.get('t_label')})")


class CDP:
    def __init__(self, url: str):
        from websockets.sync.client import connect
        self._ws = connect(url, open_timeout=10, max_size=2 ** 24, legacy=True)
        self._n = 0

    def call(self, method: str, params=None, timeout: float = 10.0):
        self._n += 1
        mid = self._n
        self._ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        deadline = time.time() + timeout
        while time.time() < deadline:
            raw = self._ws.recv(timeout=max(0.1, deadline - time.time()))
            msg = json.loads(raw)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method}: {msg['error']}")
                return msg.get("result", {})
        raise TimeoutError(method)

    def js(self, expression: str, timeout: float = 10.0):
        res = self.call("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": False,
        }, timeout=timeout)
        if res.get("exceptionDetails"):
            raise RuntimeError(f"JS error: {res['exceptionDetails']}")
        return (res.get("result") or {}).get("value")

    def click(self, selector: str) -> None:
        ok = self.js(
            "(() => { const el = document.querySelector(" + json.dumps(selector) + ");"
            " if (!el) return false; el.click(); return true; })()"
        )
        if not ok:
            raise RuntimeError("no element for " + selector)

    def hide_cursor(self) -> None:
        self.js(
            "document.documentElement.style.cursor='none';"
            "document.body.style.cursor='none';"
            "const s=document.createElement('style');"
            "s.textContent='* { cursor: none !important; }';"
            "document.head.appendChild(s);"
        )

    def close(self) -> None:
        try:
            self._ws.close()
        except Exception:
            pass


def wait_cdp(timeout: float = 30.0) -> CDP:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{DEBUG_PORT}/json/list", timeout=2) as r:
                tabs = json.loads(r.read().decode())
            pages = [t for t in tabs if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
            if pages:
                pages.sort(key=lambda t: (0 if str(PORT) in (t.get("url") or "") else 1))
                return CDP(pages[0]["webSocketDebuggerUrl"])
        except Exception as e:
            last = e
        time.sleep(0.25)
    raise RuntimeError(f"Chrome CDP not ready: {last}")


def start_stack() -> None:
    if shutil.which("Xvfb") is None or shutil.which("ffmpeg") is None:
        raise RuntimeError("Xvfb and ffmpeg are required to record the fallback")
    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
    if not chrome:
        raise RuntimeError("Google Chrome is required to record the fallback")

    spawn(["Xvfb", DISPLAY, "-screen", "0", f"{WIDTH}x{HEIGHT}x24", "-ac",
           "+extension", "RANDR", "-nolisten", "tcp"])
    time.sleep(0.5)
    env = {"DISPLAY": DISPLAY, "OMP_NUM_THREADS": "1"}

    py = str(ROOT / ".venv" / "bin" / "python")
    spawn([py, "-m", "uvicorn", "septwin.demo.app:app", "--host", HOST, "--port", str(PORT)],
          extra_env={"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
                     "SEPTWIN_SESSION_FALLBACK": "1"})
    wait_http()

    profile = Path("/tmp/septwin-chrome-record")
    if profile.exists():
        shutil.rmtree(profile, ignore_errors=True)
    profile.mkdir(parents=True)
    spawn([
        chrome,
        f"--user-data-dir={profile}",
        "--no-first-run", "--no-default-browser-check",
        "--disable-sync", "--disable-extensions", "--disable-translate",
        "--disable-features=Translate,MediaRouter",
        "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
        f"--remote-debugging-port={DEBUG_PORT}",
        f"--window-size={WIDTH},{HEIGHT}", "--window-position=0,0",
        "--kiosk", "--force-device-scale-factor=1",
        f"http://{HOST}:{PORT}/",
    ], extra_env=env)
    time.sleep(2.0)


def start_ffmpeg() -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    logf = open("/tmp/septwin-record-ffmpeg.log", "w")
    spawn([
        "ffmpeg", "-y",
        "-f", "x11grab", "-video_size", f"{WIDTH}x{HEIGHT}",
        "-framerate", "25", "-i", f"{DISPLAY}.0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "veryfast", "-crf", "20",
        "-movflags", "+faststart",
        str(OUT),
    ], extra_env={"DISPLAY": DISPLAY}, out=logf)
    time.sleep(0.6)
    if PROCS[-1].poll() is not None:
        raise RuntimeError("ffmpeg failed to start; see /tmp/septwin-record-ffmpeg.log")
    return OUT


def step_to(seconds: int) -> dict:
    remaining = int(seconds)
    snap = http_json("GET", "/api/state")
    already = int(round(snap.get("t") or 0))
    remaining = max(0, remaining - already)
    while remaining > 0:
        n = min(remaining, 300)
        snap = http_json("POST", "/api/session/step", {"seconds": n}, timeout=60)
        remaining -= n
    return snap


def pause_now() -> dict:
    http_json("POST", "/api/session/pause")
    snap = None
    for _ in range(12):
        snap = http_json("GET", "/api/state")
        if not snap.get("running"):
            break
        http_json("POST", "/api/session/pause")
        time.sleep(0.2)
    return snap


def play_until(cdp: CDP, t_s: float, timeout: float = 90.0) -> dict:
    """Run the live clock at the current speed until plant time t_s, then pause."""
    http_json("POST", "/api/session/start")
    try:
        cdp.click("#btn-start")
    except Exception:
        pass
    wait_until(lambda s: s.get("t", 0) >= t_s, timeout, f"did not reach plant time {t_s}")
    snap = pause_now()
    try:
        cdp.click("#btn-pause")
    except Exception:
        pass
    log(f"  paused at {snap['t_label']} (running={snap.get('running')})")
    time.sleep(0.3)
    return snap


def restore_advisory_moment() -> dict:
    """Reload the surge and jump to just after ADV-102, still before the 2% limit."""
    http_json("POST", "/api/session", {"scenario": "surge", "seed": 2})
    http_json("POST", "/api/session/speed", {"speed": 60})
    snap = step_to(int(1.67 * 3600))
    pause_now()
    return snap


def main() -> int:
    log("Recording SepTwin fallback walkthrough (all values simulated)")
    start_stack()
    cdp = wait_cdp()
    cdp.call("Page.enable")
    time.sleep(0.8)

    http_json("POST", "/api/session", {"scenario": "surge", "seed": 2})
    http_json("POST", "/api/session/speed", {"speed": 60})
    log("Advancing to 01:20:00 (pre-roll, not recorded) ...")
    snap = step_to(4800)
    pause_now()
    log(f"  plant time {snap['t_label']}")
    cdp.js("document.querySelector('.tab[data-screen=\"overview\"]').click()")
    cdp.hide_cursor()
    time.sleep(0.8)

    log("Starting ffmpeg ...")
    start_ffmpeg()
    t0 = time.time()

    def elapsed():
        return time.time() - t0

    # Overview at 01:20, paused
    time.sleep(20)
    cdp.click('.tab[data-screen="separator"]')
    time.sleep(30)

    log(f"  {elapsed():.0f}s wall: starting 60x to 01:36")
    play_until(cdp, 1.60 * 3600, timeout=40)
    time.sleep(16)

    log(f"  {elapsed():.0f}s wall: starting 60x until ADV-102")
    play_until(cdp, 1.66 * 3600, timeout=40)
    snap = http_json("GET", "/api/state")
    if snap.get("t", 0) > 1.90 * 3600:
        log("  overshot the 2% limit; restoring 01:40")
        snap = restore_advisory_moment()
        log(f"  restored to {snap['t_label']}")
    time.sleep(4)
    cdp.click('.tab[data-screen="why-it-flagged"]')
    time.sleep(22)

    try:
        cdp.click("#btn-ack")
    except Exception as e:
        log(f"  acknowledge click: {e}")
    time.sleep(10)
    snap = http_json("GET", "/api/state")
    log(f"  after ack: t={snap['t_label']} running={snap.get('running')} "
        f"alarms={[a['id'] + ':' + a['state'] for a in snap.get('alarms', [])]}")

    cdp.click('.tab[data-screen="trends"]')
    time.sleep(26)

    log(f"  {elapsed():.0f}s wall: what-if")
    cdp.click('.tab[data-screen="what-if"]')
    time.sleep(5)
    cdp.click("#btn-whatif")
    deadline = time.time() + 50
    filled = False
    while time.time() < deadline:
        val = cdp.js(
            "document.getElementById('wf-hi-0') && document.getElementById('wf-hi-0').textContent"
        )
        if val and val not in ("-", "", None):
            log(f"  what-if ready: do-nothing peak interface {val}")
            filled = True
            break
        time.sleep(0.3)
    if not filled:
        log("  what-if did not fill the table in time")
    time.sleep(24)

    log(f"  {elapsed():.0f}s wall: comms freeze close")
    http_json("POST", "/api/session", {"scenario": "outage", "seed": 1})
    step_to(3620)
    pause_now()
    time.sleep(0.6)
    cdp.click('.tab[data-screen="diagnostics"]')
    time.sleep(22)
    cdp.click('.tab[data-screen="separator"]')
    time.sleep(10)

    wall = elapsed()
    log(f"Stopping recorder at {wall:.1f} s wall time")
    ff = PROCS[-1]
    ff.send_signal(signal.SIGINT)
    try:
        ff.wait(timeout=15)
    except subprocess.TimeoutExpired:
        ff.kill()
    cdp.close()
    kill_all()

    if not OUT.is_file() or OUT.stat().st_size < 100_000:
        raise RuntimeError(f"fallback video missing or too small: {OUT}")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(OUT)],
        capture_output=True, text=True, check=False,
    )
    dur = float(probe.stdout.strip() or 0)
    log(f"Wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB, {dur:.1f} s)")
    if dur < 180 or dur > 360:
        log(f"Warning: target was 3 to 5 minutes; recorded {dur:.1f} s")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        kill_all()
        raise SystemExit(130)
    except Exception:
        kill_all()
        raise
