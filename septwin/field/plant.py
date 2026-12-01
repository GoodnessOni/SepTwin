"""Physics plant: horizontal three-phase separator V-101 (simulated truth).

States: total liquid volume, water volume, moles of gas, and the three valve positions.
Explicit 1 s update with flows evaluated at the start of the step, so the discrete
mass balance closes exactly; cumulative totals are kept to prove it.
"""
from dataclasses import dataclass, asdict
import math

from ..params import VesselParams, VESSEL, R_GAS, SM3_PER_KMOL
from .. import physics as ph
from .controllers import Valve


@dataclass
class Truth:
    t: float
    h_l: float
    h_i: float
    p_kpa: float
    q_in_m3h: float
    wc: float
    q_oil_m3h: float        # total flow through the oil outlet line
    q_water_m3h: float      # dump valve flow
    q_lco_m3h: float        # liquid carried into the gas line
    gas_sm3h: float
    water_in_oil: float     # fraction
    oil_in_water: float     # fraction
    blowby: float           # 0..1 index
    foam: float
    u_oil: float
    u_water: float
    u_gas: float
    h_w: float = 0.0        # top of free water (bottom of any emulsion band)
    h_e: float = 0.0        # top of the emulsion band (= h_i when there is none)
    emul_l: float = 0.0     # emulsion band thickness, m
    emul_phi: float = 0.0   # water fraction in the band

    def as_dict(self):
        return asdict(self)


class SeparatorPlant:
    def __init__(self, p: VesselParams = VESSEL, q_in_m3h: float = 100.0, wc: float = 0.40):
        self.p = p
        r, L = p.radius, p.length
        self.v_total = math.pi * r * r * L
        self.v_l = ph.volume_from_level(p.level_sp, r, L)
        self.v_w = ph.volume_from_level(p.interface_sp, r, L)
        p_kpa = p.pressure_sp_kpa
        self.n_gas = p_kpa * (self.v_total - self.v_l) / (R_GAS * p.temperature_k)
        self.t = 0.0
        self.foam = 0.0
        self.emul_l, self.emul_phi = 0.0, 0.6
        # steady valve positions
        wio = ph.water_in_oil(p.interface_sp, p)
        q_w = wc * q_in_m3h
        for _ in range(20):
            q_o = q_in_m3h - q_w
            q_w = wc * q_in_m3h - wio * q_o
        q_o = q_in_m3h - q_w
        n_in = self._gas_in(q_in_m3h, wc)
        u_g = n_in / (p.gas_valve_cg * math.sqrt(p_kpa * (p_kpa - p.downstream_kpa)))
        self.oil_valve = Valve(q_o / p.oil_valve_capacity_m3h, p.valve_tau_s)
        self.water_valve = Valve(q_w / p.dump_capacity_m3h, p.valve_tau_s)
        self.gas_valve = Valve(u_g, p.valve_tau_s)
        # cumulative totals (m3, kmol) for balance checks
        self.tot = dict(liq_in=0.0, oil_line=0.0, water_line=0.0, lco=0.0,
                        water_in=0.0, water_out=0.0, gas_in=0.0, gas_out=0.0, clamp=0.0)
        self.v_l0, self.v_w0, self.n0 = self.v_l, self.v_w, self.n_gas
        self.last = None
        self._snapshot(q_in_m3h, wc, q_o / 3600, q_w / 3600, 0.0, n_in, wio,
                       ph.oil_in_water(p.interface_sp, p), 0.0)

    # ---- helpers -------------------------------------------------------
    def _gas_in(self, q_in_m3h, wc):
        return (self.p.gor_sm3_per_m3 * getattr(self, "gor_factor", 1.0)
                * q_in_m3h * (1 - wc) / 3600.0 / SM3_PER_KMOL)

    @property
    def h_l(self):
        return ph.level_from_volume(self.v_l, self.p.radius, self.p.length)

    @property
    def h_i(self):
        return ph.level_from_volume(self.v_w, self.p.radius, self.p.length)

    def layers(self, h_i=None):
        """(h_w, h_e): free-water top and emulsion top. h_i is the mass-equivalent interface
        (all water, free and emulsified, as one layer): the DP transmitter sees this one."""
        h_i = self.h_i if h_i is None else h_i
        L, phi = self.emul_l, self.emul_phi
        return max(h_i - phi * L, 0.0), h_i + (1.0 - phi) * L

    @property
    def pressure_kpa(self):
        return self.n_gas * R_GAS * self.p.temperature_k / (self.v_total - self.v_l)

    # ---- dynamics ------------------------------------------------------
    def step(self, dt: float, q_in_m3h: float, wc: float) -> Truth:
        p = self.p
        h_l, h_i, pk = self.h_l, self.h_i, self.pressure_kpa
        foam = self.foam
        q_in = q_in_m3h / 3600.0
        q_oil = self.oil_valve.position * p.oil_valve_capacity_m3h / 3600.0
        q_w = self.water_valve.position * p.dump_capacity_m3h / 3600.0
        if self.v_w < 0.05:
            q_w = 0.0
        if self.v_l - self.v_w < 0.05:
            q_oil = 0.0
        # gravity settling versus residence time scales the base carry-over
        drho = p.rho_water - p.rho_oil
        v_o = ph.stokes_velocity(p.droplet_water_in_oil_m, drho, p.mu_oil_pa_s)
        t_res_o = (self.v_l - self.v_w) / max(q_oil, 1e-6)
        settle_o = min(max(((h_l - h_i) / v_o) / t_res_o, 0.2), 5.0)
        v_w_rise = ph.stokes_velocity(p.droplet_oil_in_water_m, drho, p.mu_water_pa_s)
        t_res_w = self.v_w / max(q_w, 1e-6)
        settle_w = min(max((h_i / v_w_rise) / t_res_w, 0.2), 5.0)
        h_w, h_e = self.layers(h_i)
        # an emulsion band lifts the effective interface seen by the oil outlet (top of band)
        # and thins the free water seen by the water outlet (bottom of band)
        wio = ph.water_in_oil(h_e, p, shift=0.15 * foam, settle_factor=settle_o * (1 + 4 * foam))
        oiw = ph.oil_in_water(h_w, p, settle_factor=settle_w)
        q_lco = (ph.liquid_to_gas_index(h_l, p) * p.lco_max_m3h + 3.0 * foam) / 3600.0
        bb = ph.blowby_index(h_l, p)
        n_in = self._gas_in(q_in_m3h, wc)
        n_out = p.gas_valve_cg * self.gas_valve.position * math.sqrt(max(pk * (pk - p.downstream_kpa), 0.0))
        n_bb = bb * p.bb_gas_kmol_s

        dv_l = q_in - q_oil - q_w - q_lco
        # the water line carries oil droplets (oil in water); that oil leaves the oil inventory,
        # so in steady state the oil line flow drops by the same amount (carry-under)
        water_out = q_w * (1.0 - oiw) + wio * (q_oil + q_lco)
        dv_w = wc * q_in - water_out
        self.v_l += dt * dv_l
        self.v_w += dt * dv_w
        self.n_gas += dt * (n_in - n_out - n_bb)
        # physical limits (should never act in normal runs; tracked for the balance test)
        for name, lo, hi in (("v_w", 0.0, self.v_l), ("v_l", 0.0, 0.98 * self.v_total)):
            v = getattr(self, name)
            c = min(max(v, lo), hi)
            if c != v:
                self.tot["clamp"] += abs(c - v)
                setattr(self, name, c)
        T = self.tot
        T["liq_in"] += dt * q_in
        T["oil_line"] += dt * q_oil
        T["water_line"] += dt * q_w
        T["lco"] += dt * q_lco
        T["water_in"] += dt * wc * q_in
        T["water_out"] += dt * water_out
        T["gas_in"] += dt * n_in
        T["gas_out"] += dt * (n_out + n_bb)
        self.t += dt
        for v in (self.oil_valve, self.water_valve, self.gas_valve):
            v.step(dt)
        return self._snapshot(q_in_m3h, wc, q_oil, q_w, q_lco, n_out, wio, oiw, bb)

    def _snapshot(self, q_in_m3h, wc, q_oil, q_w, q_lco, n_out, wio, oiw, bb) -> Truth:
        self.last = Truth(
            t=self.t, h_l=self.h_l, h_i=self.h_i, p_kpa=self.pressure_kpa,
            q_in_m3h=q_in_m3h, wc=wc, q_oil_m3h=q_oil * 3600, q_water_m3h=q_w * 3600,
            q_lco_m3h=q_lco * 3600, gas_sm3h=n_out * SM3_PER_KMOL * 3600,
            water_in_oil=wio, oil_in_water=oiw, blowby=bb, foam=self.foam,
            u_oil=self.oil_valve.position, u_water=self.water_valve.position,
            u_gas=self.gas_valve.position)
        self.last.h_w, self.last.h_e = self.layers()
        self.last.emul_l, self.last.emul_phi = self.emul_l, (self.emul_phi if self.emul_l > 0 else 0.0)
        return self.last

    def balance_errors(self) -> dict:
        """Absolute closure errors of the liquid, water and gas balances."""
        T = self.tot
        liq = (self.v_l - self.v_l0) - (T["liq_in"] - T["oil_line"] - T["water_line"] - T["lco"])
        wat = (self.v_w - self.v_w0) - (T["water_in"] - T["water_out"])
        gas = (self.n_gas - self.n0) - (T["gas_in"] - T["gas_out"])
        return dict(liquid_m3=liq, water_m3=wat, gas_kmol=gas, clamp=T["clamp"])
