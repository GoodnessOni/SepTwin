"""Live demo session: one simulated station plus a read-only twin.

The session can be stepped from the API (for tests and rehearsals) or by a
background clock at 1x, 10x or 60x plant time. Acknowledge, Hold and Dismiss
change only the twin's advisory states. A what-if run deep-copies the plant and
steps the copy; it never writes back to the live station.
"""
from __future__ import annotations

import copy
import math
import os
import secrets
import threading
import time
from dataclasses import dataclass, field

from septwin import scenarios as sc
from septwin.params import VESSEL
from septwin.twin import ml
from septwin.twin.alarms import AlarmEngine, RATIONALISATION
from septwin.twin.engine import SepTwin
from septwin.twin.model import TwinConfig

# Required demo catalogue (config B, ML on). Keys are API ids.
SCENARIOS = {
    "quiet": "Quiet operation",
    "surge": "Inflow surge",
    "stuck_dump_valve": "Stuck dump valve",
    "foaming": "Foaming",
    "level_drift": "LT drift",
    "dp_drift": "DP drift",
    "slugging": "Slugging",
    "outage": "Comms freeze",
    "trust_drift": "Trust drift then surge",
}

SPEEDS = (1, 10, 60)
DEFAULT_SCENARIO = "surge"
DEFAULT_SEED = 2
DEFAULT_SPEED = 60
HISTORY_EVERY_S = 10.0
# Same request the demo What-if button sends.
WHATIF_DEFAULTS = dict(horizon_s=3 * 3600.0, choke_frac=0.20, interface_sp=0.45, dt=5.0)
HEALTH_LIMIT = 1.0
DUMP_CAP = VESSEL.dump_capacity_m3h
OFFSPEC = 0.02

# Optional time-series copy for Grafana/InfluxDB. None unless the Grafana view
# attaches a sink, or the additions path provides one. The demo never waits on it.
_timeseries_sink = None


def set_timeseries_sink(sink) -> None:
    global _timeseries_sink
    _timeseries_sink = sink


def _active_timeseries_sink(session):
    class_sink = getattr(type(session), "sink", None)
    return class_sink if class_sink is not None else _timeseries_sink


def _timeseries_new_run(session) -> None:
    sink = _active_timeseries_sink(session)
    if sink is None:
        return
    try:
        sink.new_run(session.scenario, session.seed)
    except Exception:
        pass


def _emit_timeseries(session) -> None:
    sink = _active_timeseries_sink(session)
    if sink is None or session.meas is None or session.out is None:
        return
    try:
        if not sink.due(session.meas.t):
            return
        truth = getattr(session.station, "truth", None)
        if truth is None:
            return
        alarms = session.twin.alarms.visible() if session.twin.alarms is not None else []
        sink.record(session.meas, session.out, truth, alarms)
    except Exception:
        pass



def _make_scenario(name: str):
    if name == "quiet":
        return sc.quiet(24)
    if name == "surge":
        return sc.surge()
    if name == "stuck_dump_valve":
        return sc.stuck_dump_valve()
    if name == "foaming":
        return sc.foaming()
    if name == "level_drift":
        return sc.level_drift()
    if name == "slugging":
        return sc.slugging_flow()
    if name == "outage":
        return sc.outage()
    if name == "dp_drift":
        return sc.dp_drift()
    if name == "trust_drift":
        return sc.trust_drift()
    raise ValueError("Unknown scenario: " + name)


def format_plant_time(t_s: float) -> str:
    t = max(0, int(round(t_s)))
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _finite(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def _ttl_shown(out) -> float | None:
    """The time-to-limit the alarm logic would show (capacity-aware when saturated)."""
    if out.alarms:
        for a in out.alarms:
            if a["id"] == "ADV-102" and a.get("time_to_limit_min") is not None:
                return a["time_to_limit_min"]
    ttl = out.time_to_limit_min
    cap = out.time_to_limit_at_capacity_min
    # if the dump is clearly at capacity, prefer the capacity projection
    if out.q_water_m3h >= 0.95 * DUMP_CAP and _finite(cap):
        return min(ttl, cap) if _finite(ttl) else cap
    return ttl if _finite(ttl) else None


def _ttl_text(ttl) -> str:
    if ttl is None or not _finite(ttl):
        return "not projected"
    if ttl <= 0:
        return "now"
    return f"in about {ttl:.0f} min"


class ScaledInflow:
    """What-if wrapper: scale the inlet flow of a forked profile. Not used live."""

    def __init__(self, inner, q_scale: float):
        self._inner = inner
        self.q_scale = q_scale
        self.base_q_m3h = inner.base_q_m3h
        self.base_wc = inner.base_wc

    def step(self, t: float, dt: float):
        q, wc = self._inner.step(t, dt)
        return max(q * self.q_scale, 0.0), wc



_SHARED_ML = None
_SHARED_ML_LOCK = threading.Lock()


def shared_ml():
    """Load the carry-over model once and reuse it across visitor sessions."""
    global _SHARED_ML
    with _SHARED_ML_LOCK:
        if _SHARED_ML is None:
            _SHARED_ML = ml.load()
        return _SHARED_ML


@dataclass
class DemoSession:
    scenario: str = DEFAULT_SCENARIO
    seed: int = DEFAULT_SEED
    speed: int = DEFAULT_SPEED
    running: bool = False
    lock: threading.RLock = field(default_factory=threading.RLock)
    _listeners: list = field(default_factory=list)

    # Optional overrides used by the session registry.
    sid: str | None = field(default=None, repr=False, compare=False)
    last_used: float = field(default_factory=time.monotonic, repr=False, compare=False)
    ml_model: object | None = field(default=None, repr=False, compare=False)
    _wf_cache_key: object = field(default=None, repr=False, compare=False)
    _wf_cache_result: dict | None = field(default=None, repr=False, compare=False)
    _wf_job: dict | None = field(default=None, repr=False, compare=False)
    _wf_gen: int = field(default=0, repr=False, compare=False)

    def __post_init__(self):
        self._ml = self.ml_model if self.ml_model is not None else shared_ml()
        self._stop = threading.Event()
        self._thread = None
        self.touch()
        self.reset(self.scenario, self.seed)

    def touch(self) -> None:
        self.last_used = time.monotonic()

    # ---- lifecycle -----------------------------------------------------
    def start_clock(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._ticker, name="septwin-clock", daemon=True)
        self._thread.start()

    def stop_clock(self):
        self._stop.set()
        self.running = False
        t = self._thread
        if t is not None:
            t.join(timeout=1.0)
        self._thread = None

    def subscribe(self, fn):
        self._listeners.append(fn)

    def unsubscribe(self, fn):
        self._listeners = [f for f in self._listeners if f is not fn]

    def _notify(self):
        snap = None
        for fn in list(self._listeners):
            try:
                if snap is None:
                    snap = self.snapshot()
                fn(snap)
            except Exception:
                pass

    def _ticker(self):
        last = time.monotonic()
        carry = 0.0
        while not self._stop.is_set():
            if not self.running:
                time.sleep(0.05)
                last = time.monotonic()
                carry = 0.0
                continue
            now = time.monotonic()
            carry += (now - last) * self.speed
            last = now
            n = int(carry)
            carry -= n
            if n <= 0:
                time.sleep(0.01)
                continue
            with self.lock:
                if self.running:
                    self._step_n(min(n, 250))
            self._notify()

    # ---- controls ------------------------------------------------------
    def reset(self, scenario: str | None = None, seed: int | None = None):
        with self.lock:
            self._invalidate_whatif()
            if scenario is not None:
                if scenario not in SCENARIOS:
                    raise ValueError("Unknown scenario: " + str(scenario))
                self.scenario = scenario
            if seed is not None:
                self.seed = int(seed)
            self.running = False
            self._spec = _make_scenario(self.scenario)
            self.station = self._spec.station(dp_fitted=True, seed=self.seed)
            self.twin = SepTwin(TwinConfig(dp_fitted=True), ml=self._ml)
            self.twin.alarms = AlarmEngine(self.twin)
            self.meas = None
            self.out = None
            self.history = {k: [] for k in (
                "t", "lt", "hi", "lo", "hi_b", "wio", "bb", "qin", "wc",
                "ftw", "fto", "rlt", "rdp", "rgas")}
            self._hist_t = -1e9
            self.events = []
            # take the first measurement so the board is not empty
            _timeseries_new_run(self)
            self._step_n(1)

    def play(self):
        with self.lock:
            self.running = True
        self.start_clock()

    def pause(self):
        with self.lock:
            self.running = False
        self.prefetch_whatif()

    def set_speed(self, speed: int):
        if int(speed) not in SPEEDS:
            raise ValueError("Speed must be one of " + ", ".join(str(s) for s in SPEEDS))
        with self.lock:
            self.speed = int(speed)

    def step(self, seconds: int = 1) -> dict:
        with self.lock:
            self._step_n(max(0, int(seconds)))
            return self.snapshot()

    def _step_n(self, n: int):
        if n > 0:
            self._invalidate_whatif()
        st, tw = self.station, self.twin
        end = st.t + n
        dur = self._spec.duration_s
        for _ in range(n):
            if st.t >= dur:
                self.running = False
                break
            self.meas = st.step()
            self.out = tw.step(self.meas)
            if tw.alarms is not None:
                self.events.extend(tw.alarms.drain_events())
                if len(self.events) > 200:
                    self.events = self.events[-200:]
            t = self.meas.t
            if t - self._hist_t >= HISTORY_EVERY_S - 1e-9:
                self._hist_t = t
                o, m = self.out, self.meas
                band = o.h_i_band if _finite(o.h_i_band) else 0.0
                self.history["t"].append(round(t / 3600.0, 4))
                self.history["lt"].append(round(m.values.get("LT-101", float("nan")), 3))
                self.history["hi"].append(round(o.h_i, 3))
                self.history["lo"].append(round(o.h_i - band, 3))
                self.history["hi_b"].append(round(o.h_i + band, 3))
                self.history["wio"].append(round(100.0 * o.water_in_oil, 3))
                self.history["bb"].append(round(o.blowby, 3))
                self.history["qin"].append(round(o.q_in_m3h, 1))
                self.history["wc"].append(round(100.0 * o.wc, 1))
                self.history["ftw"].append(round(m.values.get("FT-101W", float("nan")), 1))
                self.history["fto"].append(round(m.values.get("FT-101O", float("nan")), 1))
                r = o.residuals
                self.history["rlt"].append(round(float(r.get("LT-101", 0.0)), 3))
                self.history["rdp"].append(round(float(r.get("DPT-101", 0.0)), 3))
                self.history["rgas"].append(round(float(r.get("gas_consistency", 0.0)), 3))
            _emit_timeseries(self)
        _ = end  # kept for readability

    # ---- operator actions (advisory only) ------------------------------
    def acknowledge(self, aid: str):
        with self.lock:
            self._require_alarm(aid)
            before = self._plant_fingerprint()
            self.twin.alarms.acknowledge(aid)
            self.events.extend(self.twin.alarms.drain_events())
            after = self._plant_fingerprint()
            if after != before:
                raise RuntimeError("Acknowledge changed the plant; that is not allowed")
            return self.snapshot()

    def hold(self, aid: str, minutes: float = 30.0):
        with self.lock:
            self._require_alarm(aid)
            before = self._plant_fingerprint()
            self.twin.alarms.hold(aid, minutes=minutes)
            self.events.extend(self.twin.alarms.drain_events())
            after = self._plant_fingerprint()
            if after != before:
                raise RuntimeError("Hold changed the plant; that is not allowed")
            return self.snapshot()

    def dismiss(self, aid: str):
        with self.lock:
            self._require_alarm(aid)
            before = self._plant_fingerprint()
            self.twin.alarms.dismiss(aid)
            self.events.extend(self.twin.alarms.drain_events())
            after = self._plant_fingerprint()
            if after != before:
                raise RuntimeError("Dismiss changed the plant; that is not allowed")
            return self.snapshot()

    def _require_alarm(self, aid: str):
        if aid not in RATIONALISATION:
            raise ValueError("Unknown advisory: " + str(aid))
        if self.twin.alarms is None:
            raise RuntimeError("Alarm engine is not attached")

    def _plant_fingerprint(self):
        st = self.station
        pl = st.plant
        return (
            pl.t, pl.v_l, pl.v_w, pl.n_gas,
            pl.oil_valve.position, pl.oil_valve.command,
            pl.water_valve.position, pl.water_valve.command,
            pl.gas_valve.position, pl.gas_valve.command,
            st.lic.output, st.lic.integral, st.lic.sp,
            st.pic.output, st.pic.integral, st.pic.sp,
            st.lc_int.output, st.lc_int.integral, st.lc_int.sp,
            st.inflow._q_dev, st.inflow._wc_dev,
        )

    # ---- what-if (forked plant, read-only on the live station) ---------
    def _invalidate_whatif(self) -> None:
        """Drop a cached or in-flight result when plant time is about to change."""
        self._wf_gen += 1
        self._wf_cache_key = None
        self._wf_cache_result = None

    def _clip_whatif(self, horizon_s, choke_frac, interface_sp, dt):
        t0 = self.station.t
        remaining = max(0.0, self._spec.duration_s - t0)
        horizon_s = min(float(horizon_s), remaining if remaining > 0 else float(horizon_s))
        return (t0, float(horizon_s), float(choke_frac), float(interface_sp), float(dt))

    def _whatif_key(self, t0, horizon_s, choke_frac, interface_sp, dt):
        return (round(t0, 3), round(horizon_s, 3), round(choke_frac, 5),
                round(interface_sp, 5), round(dt, 5))

    def _whatif_payload(self, t0, horizon_s, choke_frac, interface_sp, dt, cols) -> dict:
        return {
            "simulated": True,
            "from_t": t0,
            "from_t_label": format_plant_time(t0),
            "horizon_s": horizon_s,
            "dt_s": dt,
            "choke_frac": choke_frac,
            "interface_sp": interface_sp,
            "columns": cols,
            "note": ("All figures are simulated. The do-nothing column continues this run. "
                     "The other columns are a forked copy of the plant; they do not write "
                     "to the live station, the safety system, or any setpoint."),
        }

    def whatif_precompute_state(self) -> dict:
        """Test helper: whether a what-if result is cached or still running."""
        with self.lock:
            job = self._wf_job
            inflight = bool(job) and not job["event"].is_set()
            return {
                "t": self.station.t,
                "cached": self._wf_cache_result is not None,
                "inflight": inflight,
                "gen": self._wf_gen,
                "key": self._wf_cache_key if self._wf_cache_result is not None else (
                    job["key"] if job is not None else None),
            }

    def wait_whatif_precompute(self, timeout: float = 60.0) -> bool:
        job = self._wf_job
        if self._wf_cache_result is not None:
            return True
        if job is None:
            return False
        return bool(job["event"].wait(timeout=timeout))

    def prefetch_whatif(self, horizon_s: float | None = None, choke_frac: float | None = None,
                        interface_sp: float | None = None, dt: float | None = None) -> None:
        """Start the default (or given) what-if in the background. Does not block."""
        p = WHATIF_DEFAULTS
        self._ensure_whatif_job(
            p["horizon_s"] if horizon_s is None else horizon_s,
            p["choke_frac"] if choke_frac is None else choke_frac,
            p["interface_sp"] if interface_sp is None else interface_sp,
            p["dt"] if dt is None else dt,
        )

    def whatif(self, horizon_s: float = 3 * 3600.0, choke_frac: float = 0.20,
               interface_sp: float = 0.45, dt: float = 5.0) -> dict:
        # Wait for a matching cache or in-flight job; start one if needed.
        for _ in range(3):
            status, key, payload = self._ensure_whatif_job(
                horizon_s, choke_frac, interface_sp, dt)
            if status == "cache":
                return copy.deepcopy(payload)
            job = payload
            job["event"].wait()
            if job["error"] is not None:
                raise job["error"]
            result = job["result"]
            if result is not None and job["key"] == key:
                return copy.deepcopy(result)
        raise RuntimeError("What-if precompute did not produce a result for this plant time")

    def _ensure_whatif_job(self, horizon_s, choke_frac, interface_sp, dt):
        with self.lock:
            t0, horizon_s, choke_frac, interface_sp, dt = self._clip_whatif(
                horizon_s, choke_frac, interface_sp, dt)
            key = self._whatif_key(t0, horizon_s, choke_frac, interface_sp, dt)
            if self._wf_cache_key == key and self._wf_cache_result is not None:
                return "cache", key, self._wf_cache_result
            job = self._wf_job
            if job is not None and job["key"] == key:
                return "wait", key, job
            live = self._plant_fingerprint()
            saved_ml = self.twin.ml
            self.twin.ml = None
            try:
                station0 = copy.deepcopy(self.station)
                twin0 = copy.deepcopy(self.twin)
            finally:
                self.twin.ml = saved_ml
            twin0.ml = saved_ml
            if twin0.alarms is not None:
                twin0.alarms.twin = twin0
            gen = self._wf_gen
            job = {
                "key": key,
                "event": threading.Event(),
                "result": None,
                "error": None,
                "gen": gen,
            }
            self._wf_job = job

        def run():
            try:
                cols = self._run_forks(
                    station0, twin0, horizon_s, dt, choke_frac, interface_sp,
                    stale=lambda: self._wf_gen != gen)
                if cols is None:
                    return
                result = self._whatif_payload(
                    t0, horizon_s, choke_frac, interface_sp, dt, cols)
                with self.lock:
                    if self._wf_gen != gen:
                        return
                    now = self._plant_fingerprint()
                    # If the live clock did not step, every plant field must be unchanged.
                    if now[0] == live[0] and now != live:
                        raise RuntimeError("What-if changed the live plant; that is not allowed")
                    self._wf_cache_key = key
                    self._wf_cache_result = result
                job["result"] = result
            except Exception as exc:
                job["error"] = exc
            finally:
                job["event"].set()

        threading.Thread(target=run, name="septwin-whatif", daemon=True).start()
        return "wait", key, job

    def _run_forks(self, station0, twin0, horizon_s, dt, choke_frac, interface_sp, stale=None):
        # Copy the plant and twin without the shared ML model, then reattach it.
        saved_ml = twin0.ml
        twin0.ml = None
        try:
            copies = [(copy.deepcopy(station0), copy.deepcopy(twin0)) for _ in range(3)]
        finally:
            twin0.ml = saved_ml
        for _st, tw in copies:
            tw.ml = saved_ml
        specs = (
            ("do_nothing", copies[0][0], copies[0][1], None, None),
            ("choke", copies[1][0], copies[1][1], choke_frac, None),
            ("lower_sp", copies[2][0], copies[2][1], None, interface_sp),
        )
        # Sequential: the three forks are CPU-bound Python, so threads were slower
        # (GIL). Precompute-on-pause is what makes the button feel instant.
        cols = {}
        for name, st, tw, cf, isp in specs:
            if stale is not None and stale():
                return None
            cols[name] = self._run_fork(st, tw, horizon_s, dt, cf, isp, stale)
        if stale is not None and stale():
            return None
        if any(v is None for v in cols.values()):
            return None
        return cols

    def _run_fork(self, station, twin, horizon_s, dt, choke_frac, interface_sp, stale=None):
        if choke_frac:
            station.inflow = ScaledInflow(station.inflow, 1.0 - float(choke_frac))
        if interface_sp is not None:
            station.lc_int.sp = float(interface_sp)
        # do not attach a live write; twin already has no write path
        t0 = station.t
        end = t0 + horizon_s
        peak_hi = -1e9
        peak_wio = -1e9
        above = 0.0
        sat = 0.0
        last = t0
        # rebind alarms on the forked twin so evaluate does not touch the live engine
        twin.alarms = None
        steps = 0
        while station.t < end - 1e-9:
            if stale is not None and steps % 20 == 0 and stale():
                return None
            steps += 1
            step_dt = min(dt, end - station.t)
            # Station.step uses p.dt by default; plant.step accepts dt, but
            # controllers and inflow also use the same dt. Call with explicit dt.
            m = station.step(dt=step_dt)
            out = twin.step(m)
            dt_used = station.t - last
            last = station.t
            if out.h_i > peak_hi:
                peak_hi = out.h_i
            if out.water_in_oil > peak_wio:
                peak_wio = out.water_in_oil
            if out.water_in_oil > OFFSPEC:
                above += dt_used
            if m.values.get("FT-101W", 0.0) >= 0.95 * DUMP_CAP:
                sat += dt_used
        return {
            "peak_interface_m": round(peak_hi, 3) if peak_hi > -1e8 else None,
            "minutes_above_2pct": round(above / 60.0, 1),
            "minutes_dump_at_limit": round(sat / 60.0, 1),
            "peak_water_in_oil_pct": round(100.0 * peak_wio, 2) if peak_wio > -1e8 else None,
        }

    # ---- snapshot for the screens --------------------------------------
    def snapshot(self) -> dict:
        with self.lock:
            m, o = self.meas, self.out
            if m is None or o is None:
                return {"ready": False, "scenario": self.scenario, "simulated": True}
            ttl = _ttl_shown(o)
            meas = {}
            for k, v in m.values.items():
                meas[k] = None if (isinstance(v, float) and not math.isfinite(v)) else v
            ages = {k: m.t - m.stamps[k] for k in m.stamps}
            residuals = {k: float(v) for k, v in o.residuals.items()}
            alarms = self.twin.alarms.visible() if self.twin.alarms is not None else list(o.alarms)
            self.out.alarms = alarms
            dump_at_limit = (meas.get("FT-101W") or 0.0) >= 0.95 * DUMP_CAP or any(
                a["id"] == "ADV-103" for a in alarms)
            return {
                "ready": True,
                "simulated": True,
                "scenario": self.scenario,
                "scenario_title": SCENARIOS[self.scenario],
                "seed": self.seed,
                "config": "B",
                "running": self.running,
                "speed": self.speed,
                "t": m.t,
                "t_label": format_plant_time(m.t),
                "t_h": m.t / 3600.0,
                "duration_s": self._spec.duration_s,
                "meas": meas,
                "ages": ages,
                "quality": dict(m.quality),
                "tag_status": dict(o.tag_status),
                "twin": {
                    "h_l": o.h_l,
                    "h_i": o.h_i,
                    "h_i_band": o.h_i_band,
                    "interface_available": o.interface_available,
                    "q_in_m3h": o.q_in_m3h,
                    "wc": o.wc,
                    "rate_hi_m_per_min": o.rate_hi_m_per_min,
                    "time_to_limit_min": o.time_to_limit_min if _finite(o.time_to_limit_min) else None,
                    "time_to_limit_at_capacity_min": (
                        o.time_to_limit_at_capacity_min if _finite(o.time_to_limit_at_capacity_min) else None),
                    "time_to_limit_shown": ttl,
                    "time_to_limit_text": _ttl_text(ttl),
                    "h_i_limit": o.h_i_limit,
                    "water_in_oil": o.water_in_oil,
                    "water_in_oil_phys": o.water_in_oil_phys,
                    "oil_in_water": o.oil_in_water,
                    "blowby": o.blowby,
                    "q_oil_m3h": o.q_oil_m3h,
                    "q_water_m3h": o.q_water_m3h,
                    "gas_sm3h": o.gas_sm3h,
                    "lic_op": o.lic_op,
                    "residuals": residuals,
                    "confidence": o.confidence,
                    "confidence_reasons": list(o.confidence_reasons),
                    "ml_status": o.ml_status,
                    "soft_sensor_source": o.soft_sensor_source,
                },
                "alarms": alarms,
                "events": list(self.events[-20:]),
                "dump_at_limit": dump_at_limit,
                "setpoints": {
                    "level_m": VESSEL.level_sp,
                    "interface_m": VESSEL.interface_sp,
                    "pressure_kpa": VESSEL.pressure_sp_kpa,
                    "dump_capacity_m3h": DUMP_CAP,
                    "hi_limit_m": o.h_i_limit,
                },
                "history": {k: list(v) for k, v in self.history.items()},
            }


# ---------------------------------------------------------------------------
# Per-visitor session registry
# ---------------------------------------------------------------------------

COOKIE_NAME = "septwin_sid"
SESSION_HEADER = "X-SepTwin-Session"
DEFAULT_CAP = 20
DEFAULT_IDLE_S = 15 * 60
LIMIT_MESSAGE = (
    "SepTwin is at its visitor limit right now ({cap} sessions). "
    "Please try again in a few minutes, after someone has finished."
)
AMBIGUOUS_MESSAGE = (
    "More than one visitor session is open. Open the dashboard in a browser, "
    "or pass the septwin_sid cookie (or the X-SepTwin-Session header) for the "
    "session you want to control."
)


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    return int(raw)


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    return float(raw)


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    return raw in ("1", "true", "yes", "on")


class SessionLimitError(Exception):
    def __init__(self, cap: int):
        self.cap = cap
        self.message = LIMIT_MESSAGE.format(cap=cap)
        super().__init__(self.message)


class AmbiguousSessionError(Exception):
    def __init__(self):
        self.message = AMBIGUOUS_MESSAGE
        super().__init__(self.message)


class SessionRegistry:
    """Keep one DemoSession per visitor, with a cap and idle expiry.

    When fallback is enabled (scripts/run_demo.sh sets SEPTWIN_SESSION_FALLBACK=1),
    a request with no session id attaches to the only live session. That is how
    a local curl after opening the laptop page steps the same board. Fallback is
    off by default, so a public host gives each visitor their own session.
    """

    def __init__(self, cap: int | None = None, idle_s: float | None = None,
                 fallback: bool | None = None):
        self.cap = DEFAULT_CAP if cap is None else int(cap)
        if cap is None:
            self.cap = _env_int("SEPTWIN_SESSION_CAP", DEFAULT_CAP)
        self.idle_s = DEFAULT_IDLE_S if idle_s is None else float(idle_s)
        if idle_s is None:
            self.idle_s = _env_float("SEPTWIN_SESSION_IDLE_S", DEFAULT_IDLE_S)
        self.fallback = _env_flag("SEPTWIN_SESSION_FALLBACK", False) if fallback is None else bool(fallback)
        self._lock = threading.RLock()
        self._sessions: dict[str, DemoSession] = {}
        self._ml = None
        self._stop = threading.Event()
        self._sweeper = threading.Thread(
            target=self._sweep_loop, name="septwin-session-sweep", daemon=True)
        self._sweeper.start()

    def _ml_model(self):
        if self._ml is None:
            self._ml = shared_ml()
        return self._ml

    def evict_expired(self) -> list[str]:
        now = time.monotonic()
        dropped = []
        with self._lock:
            for sid, sess in list(self._sessions.items()):
                if now - sess.last_used > self.idle_s:
                    self._drop_locked(sid)
                    dropped.append(sid)
        return dropped

    def _sweep_loop(self):
        while not self._stop.wait(30.0):
            self.evict_expired()

    def _drop_locked(self, sid: str) -> None:
        sess = self._sessions.pop(sid, None)
        if sess is not None:
            sess.stop_clock()

    def close_all(self) -> None:
        self._stop.set()
        with self._lock:
            for sid in list(self._sessions):
                self._drop_locked(sid)

    def count(self) -> int:
        with self._lock:
            return len(self._sessions)

    def get(self, sid: str) -> DemoSession | None:
        with self._lock:
            return self._sessions.get(sid)

    def resolve(self, sid: str | None, *, allow_fallback: bool | None = None
                ) -> DemoSession:
        """Return the visitor's session, creating one if needed.

        `sid` is a cookie, header or query value. Unknown or expired ids get a
        fresh session. Cookie-less requests create a new session, unless
        fallback is on and exactly one session is live.
        """
        use_fallback = self.fallback if allow_fallback is None else allow_fallback
        sid = (sid or "").strip() or None
        with self._lock:
            self._evict_expired_locked()
            if sid and sid in self._sessions:
                sess = self._sessions[sid]
                sess.touch()
                return sess
            if not sid and use_fallback:
                if len(self._sessions) == 1:
                    sess = next(iter(self._sessions.values()))
                    sess.touch()
                    return sess
                if len(self._sessions) > 1:
                    raise AmbiguousSessionError()
            if len(self._sessions) >= self.cap:
                raise SessionLimitError(self.cap)
            return self._create_locked()

    def _evict_expired_locked(self) -> None:
        now = time.monotonic()
        for sid, sess in list(self._sessions.items()):
            if now - sess.last_used > self.idle_s:
                self._drop_locked(sid)

    def _create_locked(self) -> DemoSession:
        sid = secrets.token_urlsafe(16)
        # Extremely unlikely, but do not collide with a live id.
        while sid in self._sessions:
            sid = secrets.token_urlsafe(16)
        sess = DemoSession(ml_model=self._ml_model())
        sess.sid = sid
        sess.touch()
        sess.start_clock()
        self._sessions[sid] = sess
        return sess
