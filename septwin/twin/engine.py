"""SepTwin engine: one call per published measurement packet (1 s).

Read-only advisory: this module receives Measurement-like objects (t, values,
stamps, quality) and returns estimates and advisories. It has no write path.
"""
from dataclasses import dataclass, field
import math

from .. import physics as ph
from .model import TwinConfig, twin_vessel
from .ekf import SeparatorEKF
from .residuals import Residuals, DataQuality, Ewma
from .foam import FoamDetector
from .emulsion import EmulsionMonitor
from .carryunder import CarryUnderMonitor

RHO_W_SIGMA = 10.0        # assumed 1-sigma uncertainty of produced water density, kg/m3
OFFSPEC_WIO = 0.02        # assumed off-spec limit, testing only


@dataclass
class TwinOutput:
    t: float
    h_l: float
    h_i: float
    h_i_band: float               # +/- 2 sigma, including density uncertainty
    interface_available: bool     # False in configuration A
    q_in_m3h: float
    wc: float
    rate_hi_m_per_min: float
    time_to_limit_min: float      # to the interface height where water in oil reaches 2%
    time_to_limit_at_capacity_min: float   # same, if the dump valve stays at full capacity
    h_i_limit: float
    water_in_oil_phys: float
    water_in_oil_ml: float | None
    water_in_oil: float           # selected index
    oil_in_water: float
    blowby: float
    q_oil_m3h: float
    q_water_m3h: float
    gas_sm3h: float
    lic_op: float
    residuals: dict
    tag_status: dict
    confidence: str               # "normal" or "low"
    confidence_reasons: list = field(default_factory=list)
    alarms: list = field(default_factory=list)
    ml_status: str = "off"        # "active", "degraded" (fall back to physics), or "off"
    soft_sensor_source: str = "physics"   # "ml" or "physics" for the selected water-in-oil index
    lt_bias_m: float = 0.0        # estimated LT-101 offset (foam or drift), m
    dp_bias_pa: float = 0.0       # estimated DPT-101 zero offset, Pa
    foam_suspected: bool = False
    emulsion_m: float = 0.0       # estimated emulsion band thickness (phi assumed 0.65)
    emulsion_range_m: tuple = (0.0, 0.0)   # for phi 0.5 to 0.8
    emulsion_delta_m: float = 0.0  # drop of the DP interface below its normal position
    carryunder_m3h: float = 0.0   # oil leaving through the water line (gas vs oil line balance)
    oiw_carryunder: float = 0.0   # oil in water implied by it, fraction
    carryunder_ready: bool = False
    dump_valve_gap: float = 0.0   # FT-101W minus what LIC-102.OP asks for, fraction of capacity
    dump_valve_fault: bool = False
    dump_valve_checked: bool = False   # LIC-102.OP available and the check warmed up
    sg_verdict: str = "none"      # last operator interface check: which instrument is wrong
    sg_age_s: float = float("inf")   # time since the last operator interface check
    sg_dp_drift: bool = False        # last check said DPT-101 is drifting, or a rate is in use
    dp_loop_gap_m: float = 0.0    # twin interface minus setpoint while the dump loop is calm
    gor_change: bool = False      # gas moved without the liquid: gas-oil ratio change
    carryunder_consistent: bool = False   # water line shows the same carry-under as the gas balance


class SepTwin:
    def __init__(self, cfg: TwinConfig = TwinConfig(), ml=None):
        self.cfg = cfg
        self.p = twin_vessel(cfg)
        self.ekf = SeparatorEKF(self.p, cfg.dp_fitted, cfg.wc_well_test,
                                lt_bias=cfg.lt_bias, dp_bias=cfg.dp_bias, gas_meas=cfg.gas_meas,
                                gas_rel_sigma=cfg.gas_rel_sigma, lt_bias_rw=cfg.lt_bias_rw,
                                dp_bias_rw=cfg.dp_bias_rw, gas_scale=cfg.gas_scale,
                                gas_scale_rw=cfg.gas_scale_rw)
        # Foam detector: jitter of LT-101 sample-to-sample, relative to clean noise.
        self.lt_jitter = Ewma(120.0, 1.0)
        self._lt_prev = None
        # Version 2 (default): self-learned baseline, persistence, inlet-flow excuse.
        self.foam_det = FoamDetector(thr_on=cfg.foam_thr_on, thr_off=cfg.foam_thr_off,
                                     persist_on_s=cfg.foam_persist_s, persist_off_s=cfg.foam_persist_s,
                                     floor=0.01, max_step=0.2)
        self.foam_det.flow_floor = [100.0]
        self.emul = EmulsionMonitor(self.p.interface_sp, self.p.dump_capacity_m3h)
        self.cu = CarryUnderMonitor()
        self._gr = dict(gf=None, gs=None, lf=None, ls=None, of=None, os=None,
                        gf2=None, gs2=None, lf2=None, ls2=None, of2=None, os2=None, until=-1.0, n=0, last=-1e9)
        # operator interface checks (sight glass / try-cocks, LG-101) in configuration B
        self._sg = dict(t_last=None, rate=0.0, n=0, verdict="none", last_resid=0.0, t_corr_last=None)
        self._dv = dict(op=None, qw=None, k=1.0, gap=0.0, t_bad=0.0, fault=False, age=0.0)
        self._hl_s = None
        self._hl_rate = 0.0
        self._foam_prev = False
        self._foam_change_t = None
        self._prov = False
        self._ltdp_f = None
        self._ltdp_base = None
        self._ltdp_above = 0.0
        self._lt_s = self._sc_f = self._sc_b = None
        self._sc_ratio = 1.0
        self._ltdp_rel = 0.0
        self._sc_age = 0.0
        self.lt_dp_disagree_m = 0.0
        self._prov_start = None
        self.res = Residuals()
        self.dq = DataQuality(cfg.max_tag_age_s, cfg.flatline_samples)
        self.rate = Ewma(120.0)
        self.ml = ml
        self._ml_next = 0.0
        self._ml_val = (None, None)
        self._inputs = None
        self._t_last = None
        self._lg_stamp = None
        self.h_lim = ph.interface_at_fraction(OFFSPEC_WIO, self.p)
        self.alarms = None        # attached by septwin.twin.alarms.AlarmEngine

    def step(self, m) -> TwinOutput:
        status = self.dq.check(m)
        ok = lambda tag: status.get(tag) == "good"
        v = m.values
        dt = 1.0 if self._t_last is None else max(m.t - self._t_last, 1e-3)
        self._t_last = m.t
        if ok("FT-101O") and ok("FT-101W"):
            self._inputs = (v["FT-101O"], v["FT-101W"])
        if self.ekf.x is None:
            self.ekf.initialise(v["LT-101"], v["FT-101O"], v["FT-101W"],
                                v.get("DPT-101") if self.cfg.dp_fitted else None, self.p.interface_sp)
            self._inputs = (v["FT-101O"], v["FT-101W"])
        qo, qw = self._inputs
        if ok("LT-101"):
            if self._lt_prev is not None:
                d = v["LT-101"] - self._lt_prev
                self.lt_jitter.update(min(d * d / (2 * 0.01 ** 2), 400.0), dt)
            self._lt_prev = v["LT-101"]
        jitter = math.sqrt(max(self.lt_jitter.x, 0.0))
        if self.cfg.foam_detector == "v2":
            gas = v.get("FT-101G") if ok("FT-101G") else float("nan")
            self.foam_det.update(v["LT-101"] if ok("LT-101") else float("nan"), dt, [gas])
        # Foam (or a failing LT) shows as extra sample-to-sample scatter on LT-101.
        if self.cfg.foam_detector == "v2":
            # second, independent evidence: LT-101 against the level implied by DPT-101 with the
            # interface at its setpoint (the dump loop holds it there). Foam lifts LT-101 but
            # adds almost no weight, so LT-101 reads above the DP level.
            self._lt_dp_update(v, ok, dt)
            path_b = self._ltdp_above >= 300.0 and self._sc_ratio > 1.4
            self.foam_suspected = self.cfg.lt_bias and (self.foam_det.suspected or path_b)
            jitter = max(1.0, self.foam_det.ratio)
            if self.foam_det.excused and self._ltdp_rel > 0.03:
                jitter = max(jitter, self._sc_ratio)
        else:
            self.foam_suspected = self.cfg.lt_bias and jitter > 1.8
        # The LT-101 bias is only learnable while foam is building up or collapsing,
        # because that is when the oil valve moves and the mass balance shows whether
        # the liquid really moved. Open the bias random walk for a window after each
        # change of foam state, then hold it.
        if self.foam_suspected != self._foam_prev:
            if self.foam_suspected:
                self.ekf.freeze_gas_scale()
            self._foam_change_t = m.t
            if self.foam_suspected and self._prov_start is not None:
                self._foam_change_t = self._prov_start   # window counts from the provisional start
            self._foam_prev = self.foam_suspected
        learning = (self._foam_change_t is not None
                    and m.t - self._foam_change_t < self.cfg.foam_window_s)
        if self.cfg.foam_detector == "v2" and self.cfg.lt_bias:
            # Provisional learning while the scatter is high but not yet confirmed as foam
            # (persistence timer running). Opening the bias early limits how far the
            # interface estimate is pushed before confirmation; nothing is alarmed yet.
            prov = (not self.foam_det.suspected and not self.foam_det.excused
                    and (self.foam_det.ratio > self.foam_det.thr_on
                         or (self._prov and self.foam_det.ratio > self.foam_det.thr_off)))
            # while the scatter path is excused (inlet flow changing), LT-101 above the DP level
            # together with raised scatter opens provisional learning instead
            prov = prov or (not self.foam_suspected and self.foam_det.excused
                            and self._ltdp_rel > 0.03 and self._sc_ratio > 1.4)
            if prov and not self._prov:
                self.ekf.freeze_gas_scale()
                self._prov_start = m.t
            if not prov and not self.foam_suspected and self.foam_det.ratio < self.foam_det.thr_off:
                self._prov_start = None
            self._prov = prov
            learning = learning or prov
        if self.ekf.foam_suspected and not learning:
            self.ekf.freeze_lt_bias()
        self.ekf.foam_suspected = learning
        self.ekf.hold_lt_bias = self.foam_suspected and not learning
        self.ekf.predict(qo, qw, dt)
        for tag in ("LT-101", "DPT-101"):
            if tag == "DPT-101" and not self.cfg.dp_fitted:
                continue
            if ok(tag):
                rs = max(1.0, jitter ** 2) if (tag == "LT-101" and self.cfg.lt_bias) else 1.0
                nu, s = self.ekf.update(tag, v[tag], r_scale=rs)
                self.res.add_innovation(tag, nu, s, dt)
        if self.ekf.gas_meas and ok("FT-101G"):
            self.ekf.update("FT-101G", v["FT-101G"])
        if "LG-101" in v and v["LG-101"] is not None and m.stamps["LG-101"] != self._lg_stamp:
            self._lg_stamp = m.stamps["LG-101"]
            if self.cfg.dp_fitted:
                self._sight_glass_check(float(v["LG-101"]), m.t, v, ok)
            else:
                self.ekf.update("LG-101", v["LG-101"])
        if self.cfg.dp_fitted and self._sg["rate"] != 0.0 and self.ekf.x is not None:
            self.ekf.x[5] += self._sg["rate"] * dt      # learned DPT-101 zero drift rate
        x = self.ekf.x
        if ok("FT-101G"):
            self.res.add_gas(v["FT-101G"], x[2], x[3], self.p.gor_sm3_per_m3 * (1.0 + float(x[6])), dt)

        hl, hi, qin, wc = (float(a) for a in x[:4])
        lt_bias_m, dp_bias_pa = float(x[4]), float(x[5])
        rate = self.rate.update(self.ekf.rate_hi, dt)
        if hi >= self.h_lim:
            ttl = 0.0
        elif rate > 1e-6:
            ttl = (self.h_lim - hi) / rate / 60.0
        else:
            ttl = math.inf
        # projection with the dump valve held at its design capacity (used when it is saturated)
        ai = self.p.length * max(ph.chord_width(hi, self.p.radius), 0.3)
        rate_cap = (wc * qin - self.p.dump_capacity_m3h - ph.water_in_oil(hi, self.p) * qo) / 3600.0 / ai
        ttl_cap = 0.0 if hi >= self.h_lim else (
            (self.h_lim - hi) / rate_cap / 60.0 if rate_cap > 1e-6 else math.inf)
        s_param = hi * RHO_W_SIGMA / (self.p.rho_water - self.p.rho_oil)
        band = 2.0 * math.sqrt(self.ekf.P[1, 1] + s_param ** 2)
        if m.t < self._sg.get("emul_hold_until", -1.0):
            self.emul.base = None
            self.emul.delta = 0.0
        if self.cfg.dp_fitted and self.cfg.emulsion_monitor:
            self.emul.update(hi, rate * 60.0, qw, ok("DPT-101") and not self.foam_suspected, dt)
        rv = self.res.values()
        emul_ok = (self.cfg.emulsion_monitor and not self.foam_suspected
                   and all(abs(rv.get(k, 0.0)) < 0.25 for k in ("LT-101", "DPT-101")))
        emul_l = self.emul.thickness_m if emul_ok else 0.0
        delta = max(self.emul.delta, 0.0) if emul_ok else 0.0
        # with a band: oil outlet sees the band top, water outlet the free-water top
        wio_phys = ph.water_in_oil(hi + delta, self.p)
        oiw = ph.oil_in_water(max(hi - self.emul.phi * emul_l, 0.0), self.p)

        # data-driven layer, evaluated every ml_period_s
        if self.ml is not None and m.t >= self._ml_next:
            self._ml_next = m.t + self.cfg.ml_period_s
            self._ml_val = self.ml.predict(self.features(hl, hi, qin, wc, qo, qw, rate))
        wio_ml, oiw_ml = self._ml_val

        reasons = []
        stale = [k for k, s in status.items() if s in ("stale", "flatline", "bad")]
        if stale:
            reasons.append("Data not updating or bad: " + ", ".join(sorted(stale)))
        for k in self.res.unhealthy():
            reasons.append(f"Model and {k} disagree for more than 15 min (residual "
                           f"{self.res.values()[k]:+.1f})")
        if self.cfg.dp_fitted and (wc <= 0.001 or wc >= 0.979 or hi <= 0.021):
            reasons.append("Estimate pinned at a physical limit: LT-101 and DPT-101 no longer fit the model "
                           "(possible foam or transmitter fault)")
        low = bool(reasons)
        if self.ml is None:
            ml_status = "off"
        elif low:
            ml_status = "degraded"
        else:
            ml_status = "active"
        # When confidence is low the ML layer is marked degraded and the physics
        # correlation is used. The ML value is still logged for evaluation.
        use_ml_wio = (ml_status == "active" and self.ml.use_for("water_in_oil") and wio_ml is not None)
        use_ml_oiw = (ml_status == "active" and self.ml.use_for("oil_in_water") and oiw_ml is not None)
        wio = wio_ml if use_ml_wio else wio_phys
        if use_ml_oiw:
            oiw = oiw_ml
        self._dump_valve_check(v, ok, dt)
        self._gor_check(v, ok, dt, m.t)
        # oil carry-under from the gas / oil-line balance (works with any interface sensor)
        if self._hl_s is not None:
            self._hl_rate += min(1.0, dt / 300.0) * ((hl - self._hl_s) / dt - self._hl_rate)
        self._hl_s = hl
        if self.cfg.carryunder_monitor and ok("FT-101G") and ok("FT-101O") and ok("FT-101W"):
            # not gated on the twin's interface rate: carry-under itself upsets the water balance
            gate = (not self.foam_suspected and not self._prov and abs(self._hl_rate) * 60.0 < 0.005
                    and not low)
            self.cu.update(v["FT-101G"], v["FT-101O"], v["FT-101W"], wio, dt, gate, freeze=delta > 0.025)
            if self.cu.ready and self.cu.oiw > 0.02 and self.cu.consistent:
                oiw = max(oiw, self.cu.oiw)
        out = TwinOutput(
            t=m.t, h_l=hl, h_i=hi, h_i_band=band, interface_available=self.cfg.dp_fitted,
            q_in_m3h=qin, wc=wc, rate_hi_m_per_min=rate * 60.0, time_to_limit_min=ttl,
            time_to_limit_at_capacity_min=ttl_cap,
            h_i_limit=self.h_lim, water_in_oil_phys=wio_phys, water_in_oil_ml=wio_ml,
            water_in_oil=wio, oil_in_water=oiw, blowby=ph.blowby_index(hl, self.p),
            q_oil_m3h=qo, q_water_m3h=qw, gas_sm3h=v.get("FT-101G", float("nan")),
            lic_op=v.get("LIC-101.OP", float("nan")),
            residuals=self.res.values(), tag_status=status,
            confidence="low" if low else "normal", confidence_reasons=reasons,
            ml_status=ml_status, soft_sensor_source="ml" if use_ml_wio else "physics",
            lt_bias_m=lt_bias_m, dp_bias_pa=dp_bias_pa, foam_suspected=bool(self.foam_suspected or self._prov),
            emulsion_m=emul_l, emulsion_range_m=self.emul.thickness_range_m(),
            emulsion_delta_m=self.emul.delta if emul_ok else 0.0,
            carryunder_m3h=self.cu.carry_m3h, oiw_carryunder=self.cu.oiw, carryunder_ready=self.cu.ready,
            dump_valve_gap=self._dv["gap"], dump_valve_fault=self._dv["fault"],
            dump_valve_checked=self._dv["age"] > 600.0,
            sg_verdict=self._sg["verdict"],
            sg_dp_drift=bool(self._sg.get("rate", 0.0) or self._sg.get("verdict")=="DPT-101 wrong"),
            sg_age_s=(m.t - self._sg["t_last"]) if self._sg["t_last"] is not None else float("inf"),
            dp_loop_gap_m=(hi - self.p.interface_sp) if (self._dv["age"] > 600.0 and not self._dv["fault"]) else 0.0,
            gor_change=bool(getattr(self, "gor_change", False)), carryunder_consistent=self.cu.consistent)
        if self.alarms is not None:
            out.alarms = self.alarms.evaluate(out)
        return out

    SG_SIGMA_M = 0.05     # assumed manual reading error, 1 sigma (no published figure found)

    def _sight_glass_check(self, z: float, t: float, v, ok):
        """One operator reading of the interface. Decide which instrument is wrong and
        re-zero DPT-101 if it is the DP cell.

        Three views of the interface: the reading z, the twin's DP-based estimate hi, and the
        local interface loop, which (when the dump valve follows LIC-102 and is not saturated)
        holds its own transmitter at the setpoint. If z agrees with the setpoint but not with
        hi, DPT-101 is wrong. If z agrees with hi but not with the setpoint, the local interface
        transmitter is wrong. Otherwise nothing is concluded."""
        d = self._sg
        p = self.p
        hi = float(self.ekf.x[1])
        sp = p.interface_sp
        r = z - hi
        k3 = 2.5 * self.SG_SIGMA_M
        loop_ok = (self._dv["age"] > 600.0 and not self._dv["fault"]
                   and ok("FT-101W") and 0.05 * p.dump_capacity_m3h < v["FT-101W"] < 0.90 * p.dump_capacity_m3h)
        # the reading is closer to the setpoint the dump loop is holding than to the DP estimate:
        # DPT-101 is the one that is wrong, even if the gap is only a little over reading noise
        if loop_ok and abs(z - sp) < abs(hi - sp) - 0.02 and abs(r) > self.SG_SIGMA_M:
            d["verdict"] = "DPT-101 wrong"
        elif abs(r) <= 1.5 * self.SG_SIGMA_M:
            d["verdict"] = "agree"
        elif loop_ok and abs(z - sp) <= k3:
            d["verdict"] = "DPT-101 wrong"
        elif abs(z - sp) > k3:
            d["verdict"] = "local interface transmitter wrong" if loop_ok else "interface really away from setpoint"
        else:
            d["verdict"] = "unclear"
        if d["verdict"] in ("agree", "DPT-101 wrong", "unclear"):
            # weighted correction of the interface; the DP zero takes the same correction
            var = float(self.ekf.P[1, 1])
            w = var / (var + self.SG_SIGMA_M ** 2)
            if abs(r) > self.SG_SIGMA_M:
                w = max(w, 0.5)       # the filter is over-confident about a slow drift
            if d["verdict"] == "DPT-101 wrong":
                w = max(w, 0.8)
            dh = w * r
            db = -(p.rho_water - p.rho_oil) * 9.81 * dh
            self.ekf.x[1] += dh
            self.ekf.x[5] += db
            # the emulsion monitor re-learns its normal position after a correction (the DP
            # interface it watches has just been moved)
            if abs(dh) > 0.01:
                d["emul_hold_until"] = t + 6 * 3600.0   # let the filter and any learned drift rate settle
            # repeated corrections in the same direction mean a steady drift: learn its rate
            # (integral action with gain 0.5, from the time of the previous check)
            if d["t_corr_last"] is not None and t - d["t_corr_last"] > 3 * 3600.0:
                d["rate"] += 0.7 * db / (t - d["t_corr_last"])
            d["t_corr_last"] = t
        d["t_last"], d["n"], d["last_resid"] = t, d["n"] + 1, r

    def _gor_check(self, v, ok, dt, t):
        """Gas-oil ratio change detector: FT-101G moves by more than 5% against its 30 min
        average while the liquid total and the oil line stay within 3%. Then the GOR
        correction is reopened and the carry-under ratio re-learned."""
        if not (ok("FT-101G") and ok("FT-101O") and ok("FT-101W")):
            return
        d = self._gr
        ws = v.get("WELL-SEL")
        if ws is not None:
            if d.get("well") is not None and ws != d["well"]:
                # announced well switch: gas-oil ratio and water cut may both change; let the
                # GOR correction move, re-learn the carry-under ratio, and hold carry-over
                # trend advisories briefly while the estimates settle
                d["last"] = t
                d["n"] += 1
                d["until"] = t + 3 * 3600.0
                d["well_t"] = t
                self.ekf.reopen_gas_scale(0.2)
                self.cu.rebase()
            d["well"] = ws
        def ew(k, x, tau):
            d[k] = x if d[k] is None else d[k] + min(1.0, dt / tau) * (x - d[k])
        g, qo, qw = v["FT-101G"], v["FT-101O"], v["FT-101W"]
        ew("gf", g, 600.0); ew("gs", g, 3600.0)
        ew("lf", qo + qw, 600.0); ew("ls", qo + qw, 3600.0)
        ew("of", qo, 600.0); ew("os", qo, 3600.0)
        ew("gf2", g, 120.0); ew("gs2", g, 1800.0)
        ew("lf2", qo + qw, 120.0); ew("ls2", qo + qw, 1800.0)
        ew("of2", qo, 120.0); ew("os2", qo, 1800.0)
        rel = lambda a, b: abs(a / max(b, 1e-6) - 1.0)
        # fast path for a clear step (well switch): ratio jump over 10% within minutes
        jump = (abs((d["gf2"] / max(d["gs2"], 1e-6) - 1.0) - (d["of2"] / max(d["os2"], 1e-6) - 1.0)) > 0.10
                and rel(d["lf2"], d["ls2"]) < 0.15 and abs(self._hl_rate) * 60.0 < 0.005)
        # gas moved by more than the oil line explains: the oil-to-gas ratio itself jumped
        dg = d["gf"] / max(d["gs"], 1e-6) - 1.0
        do = d["of"] / max(d["os"], 1e-6) - 1.0
        # level steady and no large liquid swing (surges and slugs move gas and oil with
        # different lags and would look like a ratio change)
        calm = abs(self._hl_rate) * 60.0 < 0.005 and rel(d["lf"], d["ls"]) < 0.15
        step = (abs(dg - do) > 0.05 and calm and not self.foam_suspected and not self._prov and t > 3600.0)
        d["t_on"] = d.get("t_on", 0.0) + dt if step else 0.0
        d["t_jump"] = d.get("t_jump", 0.0) + dt if (jump and not self.foam_suspected and not self._prov
                                                    and t > 1800.0) else 0.0
        # a real carry-under moves flow from the oil line to the water line; if that pattern is
        # present, a gas wobble is not allowed to re-learn it away
        cu_real = self.cu.consistent and self.cu.oiw > 0.02
        if (d["t_on"] >= 900.0 or d["t_jump"] >= 120.0) and t - d["last"] > 1800.0 and not cu_real:
            d["last"] = t
            d["n"] += 1
            d["until"] = t + 3 * 3600.0
            self.ekf.reopen_gas_scale(0.2)
            self.cu.rebase()
            d["gs"], d["os"], d["ls"] = d["gf"], d["of"], d["lf"]   # new normal from here
            d["gs2"], d["os2"], d["ls2"] = d["gf2"], d["of2"], d["lf2"]
            d["t_on"] = d["t_jump"] = 0.0
        self.gor_change = t < d["until"]

    def _dump_valve_check(self, v, ok, dt):
        """Dump valve against its own controller: FT-101W should follow LIC-102.OP x capacity.

        The ratio k (valve characteristic, meter scaling) is learned slowly while they agree.
        A gap above 10% of capacity for 300 s means the valve is not doing what the
        interface controller asks (stuck, sluggish, or a failed positioner)."""
        d = self._dv
        if not (ok("FT-101W") and "LIC-102.OP" in v and v["LIC-102.OP"] is not None):
            return
        cap = self.p.dump_capacity_m3h
        op, qw = float(v["LIC-102.OP"]), v["FT-101W"] / cap
        a = min(1.0, dt / 60.0)
        d["op"] = op if d["op"] is None else d["op"] + a * (op - d["op"])
        d["qw"] = qw if d["qw"] is None else d["qw"] + a * (qw - d["qw"])
        d["age"] += dt
        d["gap"] = d["qw"] - d["k"] * d["op"]
        if abs(d["gap"]) < 0.03 and d["op"] > 0.05 and not d["fault"]:
            d["k"] += min(1.0, dt / 7200.0) * (d["qw"] / max(d["op"], 1e-3) - d["k"])
        bad = abs(d["gap"]) > (0.06 if d["fault"] else 0.10)
        d["t_bad"] = d["t_bad"] + dt if bad else 0.0
        if not d["fault"] and d["t_bad"] >= 300.0 and d["age"] > 600.0:
            d["fault"] = True
        d["t_good"] = d.get("t_good", 0.0) + dt if not bad else 0.0
        if d["fault"] and d["t_good"] >= 600.0:
            d["fault"] = False

    def _lt_dp_update(self, v, ok, dt):
        if not (self.cfg.dp_fitted and ok("LT-101") and ok("DPT-101") and ok("FT-101W")):
            return
        p = self.p
        in_ctrl = 0.05 * p.dump_capacity_m3h < v["FT-101W"] < 0.90 * p.dump_capacity_m3h
        h_dp = ((v["DPT-101"] - float(self.ekf.x[5])) / 9.81 - (p.rho_water - p.rho_oil) * p.interface_sp) / p.rho_oil
        d = v["LT-101"] - h_dp
        # own LT-101 scatter, with a baseline that only learns while LT-101 and DP agree
        lt = v["LT-101"]
        e = 0.0 if self._lt_s is None else abs(lt - self._lt_s)   # sample-to-sample step: blind to slow drift
        self._lt_s = lt
        self._sc_f = e if self._sc_f is None else self._sc_f + min(1.0, dt / 300.0) * (e - self._sc_f)
        if self._sc_b is None:
            self._sc_b = max(self._sc_f, 1e-4)
        self._ltdp_f = d if self._ltdp_f is None else self._ltdp_f + min(1.0, dt / 120.0) * (d - self._ltdp_f)
        if self._ltdp_base is None:
            self._ltdp_base = self._ltdp_f
        rel = self._ltdp_f - self._ltdp_base
        self.lt_dp_disagree_m = rel
        self._ltdp_rel = rel
        if rel < 0.03 and not getattr(self, "foam_suspected", False):
            self._sc_age += dt
            tau_b = 300.0 if self._sc_age < 1800.0 else 14400.0     # fast warm-up, then slow
            self._sc_b += min(1.0, dt / tau_b) * (max(self._sc_f, 1e-4) - self._sc_b)
        self._sc_ratio = self._sc_f / self._sc_b if self._sc_age >= 1800.0 else 1.0
        if in_ctrl and rel < 0.03 and not getattr(self, "foam_suspected", False):
            self._ltdp_base += min(1.0, dt / 14400.0) * (self._ltdp_f - self._ltdp_base)
        self._ltdp_above = self._ltdp_above + dt if (in_ctrl and rel > 0.05) else 0.0

    def features(self, hl, hi, qin, wc, qo, qw, rate):
        r = self.res.values()
        return [hi, hl, qin, wc, qo, qw, rate * 3600.0, math.sqrt(self.ekf.P[1, 1]),
                r["LT-101"], r["DPT-101"], r["lt_noise_ratio"], r["gas_consistency"]]


FEATURE_NAMES = ["h_i_est", "h_l_est", "q_in_est", "wc_est", "q_oil_meas", "q_water_meas",
                 "rate_hi_m_per_h", "sigma_hi", "resid_lt", "resid_dp", "lt_noise_ratio",
                 "gas_consistency"]
