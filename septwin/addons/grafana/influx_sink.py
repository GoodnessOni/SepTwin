"""Copy SepTwin's tags, estimates and advisories into InfluxDB 1.x for Grafana.

Fire and forget: a background thread batches line-protocol points and posts them to
/write. If InfluxDB is not running the points are dropped and counted; the demo never waits
for it and never fails because of it. Timestamps are plant time on 3 Dec 2026 (UTC), so the
Grafana x axis reads plant time directly (00:00 = start of the run). All values simulated.
"""
from __future__ import annotations

import math
import os
import queue
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from septwin.twin.alarms import RATIONALISATION

PLANT_EPOCH_S = 1796256000          # 2026-12-03T00:00:00Z, same epoch as the OPC UA source timestamps
DEFAULT_URL = "http://127.0.0.1:8086"
DEFAULT_DB = "septwin"


def _esc_tag(v: str) -> str:
    return str(v).replace("\\", "\\\\").replace(",", "\\,").replace("=", "\\=").replace(" ", "\\ ")


def _esc_str(v: str) -> str:
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def _fields(d: dict) -> str:
    out = []
    for k, v in d.items():
        if v is None:
            continue
        key = _esc_tag(k)
        if isinstance(v, bool):
            out.append(f"{key}={'true' if v else 'false'}")
        elif isinstance(v, int):
            out.append(f"{key}={v}i")
        elif isinstance(v, float):
            if math.isfinite(v):
                out.append(f"{key}={v!r}")
        else:
            out.append(f"{key}={_esc_str(v)}")
    return ",".join(out)


def line(measurement: str, tags: dict, fields: dict, ts: int) -> str | None:
    f = _fields(fields)
    if not f:
        return None
    t = "".join(f",{_esc_tag(k)}={_esc_tag(v)}" for k, v in tags.items())
    return f"{measurement}{t} {f} {ts}"


class InfluxSink:
    def __init__(self, url: str | None = None, db: str | None = None, every_s: float = 10.0,
                 timeout_s: float = 2.0):
        self.url = (url or os.environ.get("SEPTWIN_INFLUX_URL") or DEFAULT_URL).rstrip("/")
        self.db = db or os.environ.get("SEPTWIN_INFLUX_DB") or DEFAULT_DB
        self.every_s = float(every_s)
        self.timeout_s = timeout_s
        self._q: queue.Queue = queue.Queue(maxsize=200000)
        self._last_t = -1e18
        self._shown: dict[str, dict] = {}
        self.points = self.dropped = self.errors = 0
        self.last_error: str | None = None
        self._stop = threading.Event()
        self._db_ready = False
        self._thread = threading.Thread(target=self._worker, name="septwin-influx", daemon=True)
        self._thread.start()

    # ---- producer side (demo thread) ----------------------------------
    def new_run(self, scenario: str, seed: int):
        self._last_t = -1e18
        self._shown = {}
        self._put(("drop", None))
        self._put(("line", line("run", {}, {"scenario": scenario, "seed": int(seed),
                                             "note": "all values simulated"}, PLANT_EPOCH_S)))

    def due(self, t: float) -> bool:
        return t - self._last_t >= self.every_s - 1e-9

    def record(self, m, out, truth, alarms: list):
        t = m.t
        self._last_t = t
        ts = PLANT_EPOCH_S + int(round(t))
        lines = [line("tags", {}, {k: float(v) for k, v in m.values.items()}, ts)]
        band = out.h_i_band if math.isfinite(out.h_i_band) else 0.0
        ttl = out.time_to_limit_min
        lines.append(line("twin", {}, {
            "h_l": out.h_l, "h_i": out.h_i, "h_i_lo": out.h_i - band, "h_i_hi": out.h_i + band,
            "h_i_limit": out.h_i_limit, "q_in_m3h": out.q_in_m3h, "wc_pct": 100.0 * out.wc,
            "wio_pct": 100.0 * out.water_in_oil, "wio_phys_pct": 100.0 * out.water_in_oil_phys,
            "oiw_pct": 100.0 * out.oil_in_water, "blowby": out.blowby,
            "ttl_min": float(ttl) if math.isfinite(ttl) else None,
            "confidence_low": 1 if out.confidence == "low" else 0,
            "interface_available": 1 if out.interface_available else 0,
            "soft_sensor": out.soft_sensor_source,
        }, ts))
        lines.append(line("truth", {}, {
            "h_l": truth.h_l, "h_i": truth.h_i, "wio_pct": 100.0 * truth.water_in_oil,
            "wc_pct": 100.0 * truth.wc, "q_in_m3h": truth.q_in_m3h,
        }, ts))
        shown = {a["id"]: a for a in alarms}
        for aid, d in RATIONALISATION.items():
            a = shown.get(aid)
            lines.append(line("advisory", {"id": aid, "priority": d.priority},
                              {"active": 1 if a else 0, "state": a["state"] if a else "normal"}, ts))
        for aid, a in shown.items():
            if aid not in self._shown:
                lines.append(line("event", {"id": aid, "priority": a["priority"]},
                                  {"text": f"{aid} {a['title']} raised. {a.get('cause') or ''}".strip(),
                                   "kind": "raised"}, ts))
        for aid in self._shown:
            if aid not in shown:
                lines.append(line("event", {"id": aid}, {"text": f"{aid} cleared", "kind": "cleared"}, ts))
        self._shown = shown
        for ln in lines:
            if ln:
                self._put(("line", ln))

    def _put(self, item):
        try:
            self._q.put_nowait(item)
        except queue.Full:
            self.dropped += 1

    def stats(self) -> dict:
        return {"url": self.url, "db": self.db, "points_written": self.points, "dropped": self.dropped,
                "errors": self.errors, "last_error": self.last_error}

    def flush(self, timeout_s: float = 10.0) -> bool:
        end = time.monotonic() + timeout_s
        while time.monotonic() < end:
            if self._q.unfinished_tasks == 0:
                return True
            time.sleep(0.05)
        return False

    def close(self):
        self.flush(3.0)
        self._stop.set()
        self._thread.join(timeout=3.0)

    # ---- consumer side (background thread) ----------------------------
    def _post(self, path: str, data: bytes, params: dict) -> None:
        url = f"{self.url}{path}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, data=data, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
            r.read()

    def _query(self, q: str) -> None:
        self._post("/query", urllib.parse.urlencode({"q": q}).encode(),
                   {"db": self.db} if not q.upper().startswith("CREATE DATABASE") else {})

    def _ensure_db(self) -> bool:
        if not self._db_ready:
            self._query(f'CREATE DATABASE "{self.db}"')
            self._db_ready = True
        return True

    def _worker(self):
        while not self._stop.is_set():
            try:
                item = self._q.get(timeout=0.25)
            except queue.Empty:
                continue
            batch, n_items, cmd = [], 1, None
            if item[0] == "line":
                batch.append(item[1])
                while len(batch) < 5000:
                    try:
                        nxt = self._q.get_nowait()
                    except queue.Empty:
                        break
                    n_items += 1
                    if nxt[0] != "line":
                        cmd = nxt
                        break
                    batch.append(nxt[1])
            else:
                cmd, n_items = item, 1
                item = None
            try:
                self._ensure_db()
                if batch:
                    self._post("/write", "\n".join(batch).encode(),
                               {"db": self.db, "precision": "s"})
                    self.points += len(batch)
                if cmd is not None and cmd[0] == "drop":
                    self._query("DROP SERIES FROM /.*/")
            except (urllib.error.URLError, OSError, ValueError) as exc:
                self.errors += 1
                self.dropped += len(batch)
                self.last_error = str(exc)[:200]
                self._db_ready = False
            finally:
                for _ in range(n_items):
                    self._q.task_done()
