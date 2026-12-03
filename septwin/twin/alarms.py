"""Advisory alarm logic in the style of ISA-18.2 (rationalised, few, explained).

Every advisory has a rationalisation record: cause, consequence, operator action,
priority and maximum time to respond, plus an on-delay and a deadband. Advisories
are separate from any plant trip and never act on the plant. When the twin's own
confidence is low, model-based advisories are withheld (designed suppression) and
a single low-confidence advisory explains why.

States follow ISA-18.2: NORMAL, UNACK, ACKED, RTN_UNACK, SHELVED (operator Hold),
SUPPRESSED (designed suppression or operator Dismiss until return to normal).

Consequential alarm grouping (3 Dec 2026, ISA-18.2 logical suppression, EEMUA 191 6.3.2 style):
while ADV-102 is active, ADV-101, ADV-103 and ADV-105 are shown under it as related
conditions of one root problem (see apply_grouping). Presentation only: raise and clear
times and the event log are unchanged. SEPTWIN_ALARM_GROUPING=0 turns it off.
"""
from dataclasses import dataclass
from collections import deque
import math
import os

NORMAL, UNACK, ACKED, RTN_UNACK, SHELVED, SUPPRESSED = (
    "NORMAL", "UNACK", "ACKED", "RTN_UNACK", "SHELVED", "SUPPRESSED")


@dataclass(frozen=True)
class AlarmDef:
    id: str
    title: str
    priority: str                 # high, medium, low
    consequence: str
    action: str
    max_response_min: int
    on_delay_s: float
    off_delay_s: float
    model_based: bool             # withheld when the twin's confidence is low
    needs_interface: bool         # only in configuration B
    min_active_s: float = 0.0     # minimum latch time once active (anti-chatter)
    consequential_of: str = ""    # ISA-18.2 consequential alarm: shown under this root advisory


RATIONALISATION = {
    "ADV-101": AlarmDef(
        "ADV-101", "Estimated interface high", "medium",
        "Less settling time for water in the oil layer; carry-over follows if it keeps rising.",
        "Check water dump valve position and FT-101W; confirm with a sight glass or grab sample.",
        30, 60, 30, True, True, consequential_of="ADV-102"),
    "ADV-102": AlarmDef(
        "ADV-102", "Water carry-over predicted", "high",
        "Water in the oil outlet above 2% (assumed off-spec limit): off-spec crude to storage and export.",
        "Take a BS&W grab sample now; check the dump valve; consider choking back inflow by about 20%.",
        15, 60, 60, True, True),
    "ADV-103": AlarmDef(
        "ADV-103", "Water dump valve at limit or not responding", "medium",
        "Water arriving faster than it can leave; the interface rises and carry-over can follow.",
        "Check the dump valve locally (stroke, air supply, positioner); reduce inflow if it stays at limit.",
        20, 120, 900, False, False, consequential_of="ADV-102"),
    "ADV-104": AlarmDef(
        "ADV-104", "Gas blow-by risk", "high",
        "Gas can enter the oil line and overpressure downstream tanks.",
        "Check LIC-101 and the oil valve; confirm level locally; be ready to close in the oil outlet.",
        5, 30, 30, False, False),
    "ADV-105": AlarmDef(
        "ADV-105", "Inflow surge", "low",
        "Shorter residence time; dump and oil valves may run out of capacity.",
        "Check which well or header changed; watch the dump valve and interface advisories.",
        30, 60, 300, False, False, consequential_of="ADV-102"),
    "ADV-106": AlarmDef(
        "ADV-106", "Twin estimates low confidence", "low",
        "Interface and carry-over estimates may be wrong; model-based advisories are withheld.",
        "Check the listed tags and the data link; rely on grab samples and local readings until cleared.",
        60, 10, 60, False, False),
    "ADV-107": AlarmDef(
        "ADV-107", "LT-101 reading offset (foam or transmitter drift)", "medium",
        "LT-101 and LIC-101 see a level that is not there: the real liquid level is lower than displayed, "
        "so residence time is shorter and gas blow-by margin is smaller than the screen suggests.",
        "Check for foam (sight glass, gas line liquid, antifoam injection) or a drifting LT-101; "
        "consider lowering the LIC-101 setpoint by the estimated offset until LT-101 is checked.",
        30, 120, 300, False, True),
    "ADV-108": AlarmDef(
        "ADV-108", "Emulsion band suspected between oil and water", "medium",
        "The dump loop holds the top of an emulsion band at setpoint while free water underneath thins: "
        "oil in the produced water rises; if the band keeps growing it reaches the oil outlet and water carry-over follows.",
        "Check the band with try-cocks or sample points at several heights; check demulsifier injection and inlet "
        "temperature; if confirmed, lower the interface setpoint. Rule out a DPT-101 zero shift.",
        60, 600, 600, True, True),
    "ADV-109": AlarmDef(
        "ADV-109", "Oil leaving with the produced water (carry-under) suspected", "medium",
        "Less oil leaves through the oil line than the gas flow says is coming in, at steady level: the difference "
        "is leaving through the water line. Typical cause: an emulsion band at the water outlet, which a displacer "
        "or DP interface reading cannot see.",
        "Take a produced-water sample (oil in water) and check the interface with try-cocks; check demulsifier "
        "injection and inlet temperature; consider lowering the interface setpoint. Rule out a well change that "
        "altered the gas-oil ratio.",
        60, 600, 1800, True, True, 3600.0),
    "ADV-110": AlarmDef(
        "ADV-110", "Interface check requested (sight glass or try-cocks)", "low",
        "The DP-based interface estimate and the local interface loop disagree: one of DPT-101 or the local "
        "interface transmitter is wrong, and carry-over advisories may be false or missed until it is checked.",
        "Read the interface on the sight glass or try-cocks and enter it as LG-101; the twin then re-zeroes "
        "DPT-101 or reports the local interface transmitter as faulty.",
        60, 1800, 1800, False, True, 3600.0),
}

GROUPING_ENV = "SEPTWIN_ALARM_GROUPING"


def grouping_enabled() -> bool:
    """Consequential alarm grouping (ISA-18.2 logical suppression, EEMUA 191 6.3.2 style).

    On by default. Set SEPTWIN_ALARM_GROUPING=0 (or false, no, off) to show every advisory
    as its own top-level item again. Grouping is presentation only: it never changes
    when an advisory is raised, cleared or logged.
    """
    return os.environ.get(GROUPING_ENV, "1").strip().lower() not in ("0", "false", "no", "off")


def apply_grouping(items: list) -> list:
    """Mark consequential advisories in a list of shown advisories (same list, same order).

    While a root advisory (ADV-102) is active (UNACK or ACKED), the advisories whose
    rationalisation record names it in consequential_of (ADV-101, ADV-103, ADV-105) get
    grouped_under = root, and the root gets related = [their ids]. All advisories stay in
    the list (they are still evaluated and logged with their own timestamps). Anything not
    active, or active before the root clears, is top level again. With grouping off every
    item has grouped_under = None and related = [].
    """
    for it in items:
        it["grouped_under"] = None
        it["related"] = []
    if not grouping_enabled():
        return items
    by_id = {it["id"]: it for it in items}
    for root_id in {d.consequential_of for d in RATIONALISATION.values() if d.consequential_of}:
        root = by_id.get(root_id)
        if root is None or root["state"] not in (UNACK, ACKED):
            continue
        for it in items:
            d = RATIONALISATION[it["id"]]
            if d.consequential_of == root_id and it["state"] in (UNACK, ACKED):
                it["grouped_under"] = root_id
                root["related"].append(it["id"])
        root["related"].sort()
    return items


# thresholds (set, clear); clear is the deadband edge
INTERFACE_HIGH = (0.85, 0.80)
CARRY_HI_MIN = (0.75, 0.72)
CARRY_TTL_MIN = (35.0, 50.0)
CARRY_WIO = (0.010, 0.007)
DUMP_SAT_FRAC = (0.95, 0.90)
BLOWBY_LEVEL = (0.70, 0.75)
INFLOW_HIGH = (125.0, 118.0)
LT_OFFSET_M = (0.05, 0.03)
EMULSION_DELTA_M = (0.04, 0.025)   # drop of the DP interface below normal (assumed)
CARRYUNDER_OIW = (0.05, 0.02)
LOOP_GAP_M = (0.10, 0.06)          # 10 cm; 30 min on-delay filters quiet wander


class _Alarm:
    def __init__(self, d: AlarmDef):
        self.d = d
        self.state = NORMAL
        self.cond = False          # latched condition after deadband
        self.on_timer = 0.0
        self.off_timer = 0.0
        self.active = False        # condition true after delays
        self.shelved_until = None
        self.dismissed = False
        self.cause = ""
        self.raised_at = None
        self.active_since = None


class AlarmEngine:
    def __init__(self, twin, dump_capacity_m3h: float = 80.0):
        self.twin = twin
        self.dump_cap = dump_capacity_m3h
        self.alarms = {k: _Alarm(d) for k, d in RATIONALISATION.items()}
        self.events = []
        self._qw_hist = deque(maxlen=601)     # 10 min of smoothed water flow
        self._qw_f = None
        self._qin_hist = deque(maxlen=600)    # 10 min boxcar of estimated inflow
        self._qin_f = None
        self._t = None

    # ---- operator actions (all logged; none reach the plant) ----------
    def acknowledge(self, aid: str):
        a = self.alarms[aid]
        if a.state == UNACK:
            a.state = ACKED
        elif a.state == RTN_UNACK:
            a.state = NORMAL
        self._log(aid, "ack")

    def hold(self, aid: str, minutes: float = 30.0):
        a = self.alarms[aid]
        a.shelved_until = (self._t or 0.0) + minutes * 60
        a.state = SHELVED
        self._log(aid, "hold", f"{minutes:.0f} min")

    def dismiss(self, aid: str):
        a = self.alarms[aid]
        a.dismissed = True
        a.state = SUPPRESSED
        self._log(aid, "dismiss", "operator judged not needed; returns when condition clears")

    def drain_events(self) -> list:
        ev, self.events = self.events, []
        return ev

    def _log(self, aid, kind, text=""):
        a = self.alarms[aid]
        self.events.append({"t": self._t, "id": aid, "event": kind, "priority": a.d.priority,
                            "title": a.d.title, "text": text or a.cause})

    # ---- conditions ----------------------------------------------------
    @staticmethod
    def _hyst(prev: bool, high_is_bad: bool, x: float, set_, clear) -> bool:
        if high_is_bad:
            return x > set_ if not prev else x > clear
        return x < set_ if not prev else x < clear

    def _conditions(self, o) -> dict:
        A = self.alarms
        c, cause = {}, {}
        qw = o.q_water_m3h
        self._qw_f = qw if self._qw_f is None else self._qw_f + (qw - self._qw_f) / 60.0
        self._qin_hist.append(o.q_in_m3h)
        self._qin_f = sum(self._qin_hist) / len(self._qin_hist)
        self._qw_hist.append(self._qw_f)
        qw_rise = self._qw_f - self._qw_hist[0] if len(self._qw_hist) > 300 else math.inf
        sat = self._hyst(A["ADV-103"].cond and getattr(self, "_sat", False), True,
                         qw / self.dump_cap, *DUMP_SAT_FRAC)
        self._sat_prev = getattr(self, "_sat", False)
        self._sat = sat
        ttl_v = o.time_to_limit_min
        if self._sat_prev:
            ttl_v = min(ttl_v, o.time_to_limit_at_capacity_min)
        self.time_to_limit_min = ttl_v
        ttl_txt = "now" if ttl_v <= 0 else (
            f"in about {ttl_v:.0f} min" if math.isfinite(ttl_v) else "not projected")
        band = f"{o.h_i:.2f} m (+/- {o.h_i_band:.2f})"
        stuck = False
        if o.interface_available:
            c["ADV-101"] = self._hyst(A["ADV-101"].cond, True, o.h_i, *INTERFACE_HIGH)
            cause["ADV-101"] = f"Estimated interface {band}, setpoint 0.60 m."
            prev_stuck = getattr(self, "_stuck", False)
            if not prev_stuck:
                stuck = (o.h_i > 0.75 and o.rate_hi_m_per_min > 0 and self._qw_f < 0.85 * self.dump_cap
                         and qw_rise < 2.0)
            else:   # deadband: hold while the interface stays high and the flow has not responded
                stuck = o.h_i > 0.70 and self._qw_f < 0.90 * self.dump_cap and qw_rise < 4.0
            # if the dump valve is seen to follow its controller (LIC-102.OP available and no gap),
            # it is not stuck: a high interface estimate with a steady dump is then a model error
            if getattr(o, "dump_valve_checked", False) and not getattr(o, "dump_valve_fault", False):
                stuck = False
            self._stuck = stuck
            # with the dump valve out of authority (saturated or not responding) the rise
            # will not self-correct, so the advisory looks further ahead
            no_authority = sat or stuck
            k = 0 if not A["ADV-102"].cond else 1
            ttl_lim = CARRY_TTL_MIN[k] + (25.0 if no_authority else 0.0)
            hi_min = CARRY_HI_MIN[k] - (0.09 if no_authority else 0.0)
            ttl = min(o.time_to_limit_min, o.time_to_limit_at_capacity_min) if sat else o.time_to_limit_min
            trend = o.h_i > hi_min and ttl < ttl_lim
            c["ADV-102"] = trend or o.water_in_oil > CARRY_WIO[k]
            loop_calm = (getattr(o, "dump_valve_checked", False) and not getattr(o, "dump_valve_fault", False)
                         and qw_rise < 2.0)
            why = ("water dump valve at full capacity" if sat else
                   "water outflow not increasing: dump valve stuck or DPT-101 drifting" if stuck else
                   "the dump loop is NOT opening, so either DPT-101 is drifting or the local interface "
                   "transmitter reads low; check the interface with try-cocks or the sight glass" if loop_calm else
                   "inlet water cut or inflow rising")
            cause["ADV-102"] = (f"Interface {band} rising {100 * o.rate_hi_m_per_min:.1f} cm/min; "
                                f"water in oil {100 * o.water_in_oil:.1f}%, 2% limit {ttl_txt}. Likely cause: {why}.")
        vf = bool(getattr(o, "dump_valve_fault", False))
        c["ADV-103"] = sat or stuck or vf
        cause["ADV-103"] = (f"FT-101W {qw:.0f} m3/h, dump capacity {self.dump_cap:.0f} m3/h." if sat else
                            f"FT-101W does not follow LIC-102 output (gap {100 * getattr(o, 'dump_valve_gap', 0.0):+.0f}% "
                            "of capacity for 5 min): dump valve stuck or slow. Check the valve locally." if vf and not stuck else
                            f"Estimated interface {o.h_i:.2f} m and rising, but FT-101W steady at {self._qw_f:.0f} m3/h: "
                            "dump valve stuck, or DPT-101 drifting. Check the valve locally.")
        c["ADV-104"] = self._hyst(A["ADV-104"].cond, False, o.h_l, *BLOWBY_LEVEL)
        cause["ADV-104"] = f"Total level {o.h_l:.2f} m approaching the oil outlet (blow-by index {o.blowby:.2f})."
        c["ADV-105"] = self._hyst(A["ADV-105"].cond, True, self._qin_f, *INFLOW_HIGH)
        cause["ADV-105"] = (f"Estimated inflow {o.q_in_m3h:.0f} m3/h (10 min average {self._qin_f:.0f}), "
                            "normal about 100 m3/h.")
        if o.interface_available:
            off = getattr(o, "lt_bias_m", 0.0)
            c["ADV-107"] = self._hyst(A["ADV-107"].cond, True, abs(off), *LT_OFFSET_M)
            src = "LT-101 scatter is high: foam likely" if getattr(o, "foam_suspected", False) else \
                "LT-101 scatter normal: transmitter drift or slow foam"
            cause["ADV-107"] = (f"LT-101 reads {off:+.2f} m against the mass balance and DPT-101; "
                                f"estimated real level {o.h_l:.2f} m. {src}.")
        if o.interface_available:
            dlt = getattr(o, "emulsion_delta_m", 0.0)
            # Only when nothing else explains a low interface: no other process advisory in
            # the last 30 min and LT-101 / DPT-101 agree with the model.
            others = [k for k in ("ADV-101", "ADV-102", "ADV-103", "ADV-105", "ADV-106", "ADV-107")
                      if A[k].active]
            if others:
                self._busy_until = o.t + 1800.0
            res = getattr(o, "residuals", {}) or {}
            resid_ok = all(abs(res.get(k, 0.0)) < 0.25 for k in ("LT-101", "DPT-101"))
            # designed suppression: no emulsion verdict in the hour after an operator interface
            # check moved the DP zero (the monitor is re-learning its normal position)
            # designed suppression: a sight-glass check already said DPT-101 is drifting,
            # or a learned DP zero rate is being applied; that is not an emulsion band
            dp_known = bool(getattr(o, "sg_dp_drift", False)
                           or getattr(o, "sg_verdict", "none") == "DPT-101 wrong")
            quiet = ((o.t >= getattr(self, "_busy_until", -1.0)) and resid_ok
                     and getattr(o, "sg_age_s", math.inf) > 3600.0 and not dp_known)
            c["ADV-108"] = quiet and self._hyst(A["ADV-108"].cond, True, dlt, *EMULSION_DELTA_M)
            lo, hi_ = getattr(o, "emulsion_range_m", (0.0, 0.0))
            cause["ADV-108"] = (f"DP interface {100 * dlt:.0f} cm below its normal position while the dump loop "
                                f"is in control: emulsion band about {lo:.2f} to {hi_:.2f} m thick "
                                "(water fraction 0.5 to 0.8 assumed), or a DPT-101 zero shift or denser water."
                                + (f" Oil in produced water about {100 * getattr(o, 'oiw_carryunder', 0.0):.0f}% "
                                   "from the gas / oil-line balance." if getattr(o, "carryunder_ready", False) else ""))
        others9 = [k for k in ("ADV-101", "ADV-102", "ADV-103", "ADV-105", "ADV-106", "ADV-107") if A[k].active]
        if others9:
            self._busy9_until = o.t + 1800.0
        cu = (getattr(o, "oiw_carryunder", 0.0) if (getattr(o, "carryunder_ready", False)
                                                   and getattr(o, "carryunder_consistent", True)
                                                   and not getattr(o, "gor_change", False)) else 0.0)
        # same root cause as ADV-108 (emulsion band): while ADV-108 is active, ADV-109 is not
        # annunciated separately (state-based suppression); ADV-108 carries the oil-in-water figure
        quiet9 = (o.t >= getattr(self, "_busy9_until", -1.0) and not getattr(o, "foam_suspected", False)
                  and not A["ADV-108"].active)
        c["ADV-109"] = quiet9 and self._hyst(A["ADV-109"].cond, True, cu, *CARRYUNDER_OIW)
        cause["ADV-109"] = (f"Oil line {getattr(o, 'carryunder_m3h', 0.0):.1f} m3/h short of the oil implied by FT-101G "
                            f"at steady level: about {100 * cu:.0f}% oil in the produced water "
                            "(gas-oil ratio learned in normal running), or the gas-oil ratio changed.")
        if o.interface_available:
            gap = getattr(o, "dp_loop_gap_m", 0.0)
            recent = getattr(o, "sg_age_s", math.inf) < 7200.0
            calm = getattr(o, "dump_valve_checked", False) and not getattr(o, "dump_valve_fault", False) \
                and qw_rise < 2.0 and not self._sat
            # at most one request per episode: no re-request within 8 h
            last_t = getattr(self, "_110_t", -1e18)
            last_g = getattr(self, "_110_gap", 0.0)
            # 8 h silence after a request, unless the gap has grown by 3 cm (drift still getting worse).
            # At most two requests in 24 h: a first check, then one confirm if the rate is wrong.
            n24 = getattr(self, "_110_n24", 0)
            t0 = getattr(self, "_110_t0", -1e18)
            if o.t - t0 >= 24 * 3600.0:
                n24 = 0
            # a third request is allowed only if the gap is still at least 15 cm: the learned
            # drift rate is not keeping up (needed), not a repeat of a small residual
            capped = n24 >= 2 and abs(gap) < 0.15
            cooldown = capped or ((o.t - last_t) < 8 * 3600.0 and abs(gap) < last_g + 0.03)
            settling = bool(getattr(o, "gor_change", False))
            # quiet wander can sit over 10 cm; a real drift grows. Compare with the gap 2 h ago.
            if not hasattr(self, "_gap_hist"):
                self._gap_hist = deque(maxlen=9000)
            self._gap_hist.append((o.t, abs(gap)))
            old = [g for tt, g in self._gap_hist if 7000.0 <= o.t - tt <= 7400.0]
            old_g = old[0] if old else 0.0
            growing = abs(gap) >= old_g + 0.03 or abs(gap) >= 0.20
            c["ADV-110"] = (calm and not recent and not cooldown and not settling and growing
                            and self._hyst(A["ADV-110"].cond, True, abs(gap), *LOOP_GAP_M))
            cause["ADV-110"] = (f"DP interface estimate {100 * gap:+.0f} cm from setpoint while the dump loop is calm "
                                f"(last check: {getattr(o, 'sg_verdict', 'none')}).")
        c["ADV-106"] = o.confidence == "low"
        cause["ADV-106"] = "; ".join(o.confidence_reasons)
        return c, cause

    # ---- state machine -------------------------------------------------
    def evaluate(self, o) -> list:
        dt = 1.0 if self._t is None else max(o.t - self._t, 1e-3)
        self._t = o.t
        cond, cause = self._conditions(o)
        low_conf = self.alarms["ADV-106"].active
        shown = []
        for aid, a in self.alarms.items():
            if aid not in cond:
                continue
            a.cond = cond[aid]
            a.cause = cause[aid] or a.cause
            if a.cond:
                a.on_timer += dt
                a.off_timer = 0.0
            else:
                a.off_timer += dt
                a.on_timer = 0.0
            was = a.active
            if not was and a.on_timer >= a.d.on_delay_s:
                a.active = True
                a.active_since = o.t
                if aid == "ADV-110":
                    if o.t - getattr(self, "_110_t0", -1e18) >= 24 * 3600.0:
                        self._110_t0, self._110_n24 = o.t, 0
                    if getattr(self, "_110_t0", None) is None or getattr(self, "_110_n24", 0) == 0:
                        self._110_t0 = o.t
                    self._110_n24 = getattr(self, "_110_n24", 0) + 1
                    self._110_t = o.t
                    self._110_gap = abs(getattr(o, "dp_loop_gap_m", 0.0))
            elif (was and a.off_timer >= a.d.off_delay_s
                  and o.t - (a.active_since if a.active_since is not None else -math.inf) >= a.d.min_active_s):
                a.active = False
            withheld = a.d.model_based and low_conf
            if a.state == SHELVED and o.t >= a.shelved_until:
                a.state = UNACK if a.active else NORMAL
                a.shelved_until = None
            if a.active and not was:
                if a.dismissed or a.state == SHELVED:
                    pass
                elif withheld:
                    a.state = SUPPRESSED
                    self._log(aid, "withheld", "low confidence: " + a.cause)
                else:
                    a.state = UNACK
                    a.raised_at = o.t
                    self._log(aid, "raise")
            elif was and not a.active:
                a.dismissed = False
                if a.state == UNACK:
                    a.state = RTN_UNACK
                elif a.state in (ACKED, SUPPRESSED):
                    a.state = NORMAL
                self._log(aid, "clear")
            elif a.active and a.state == SUPPRESSED and not withheld and not a.dismissed:
                a.state = UNACK                 # confidence restored: annunciate now
                a.raised_at = o.t
                self._log(aid, "raise")
            elif a.active and withheld and a.state in (UNACK, ACKED):
                a.state = SUPPRESSED
                self._log(aid, "withheld", "low confidence: " + a.cause)
            if a.state in (UNACK, ACKED, RTN_UNACK):
                shown.append({"id": aid, "title": a.d.title, "priority": a.d.priority,
                              "state": a.state, "cause": a.cause, "consequence": a.d.consequence,
                              "action": a.d.action, "max_response_min": a.d.max_response_min,
                              "time_to_limit_min": self.time_to_limit_min if aid == "ADV-102" else None,
                              "raised_at": a.raised_at})
        order = {"high": 0, "medium": 1, "low": 2}
        shown.sort(key=lambda x: order[x["priority"]])
        return apply_grouping(shown)

    def visible(self) -> list:
        """Current annunciated advisories, without advancing timers."""
        shown = []
        for aid, a in self.alarms.items():
            if a.state in (UNACK, ACKED, RTN_UNACK):
                shown.append({
                    "id": aid, "title": a.d.title, "priority": a.d.priority,
                    "state": a.state, "cause": a.cause, "consequence": a.d.consequence,
                    "action": a.d.action, "max_response_min": a.d.max_response_min,
                    "time_to_limit_min": getattr(self, "time_to_limit_min", None) if aid == "ADV-102" else None,
                    "raised_at": a.raised_at,
                })
        order = {"high": 0, "medium": 1, "low": 2}
        shown.sort(key=lambda x: order[x["priority"]])
        return apply_grouping(shown)
