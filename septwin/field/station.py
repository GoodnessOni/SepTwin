"""Flow station: plant truth + local loops + instruments + faults, stepped at 1 s."""
from dataclasses import dataclass, field

from ..params import VesselParams, VESSEL, ControllerTuning, TUNING
from .controllers import PI
from .faults import (SensorDrift, SensorFreeze, DumpValveStuck, DumpValveSluggish, Foaming, Emulsion,
                     GorChange)
from .inflow import InflowProfile
from .instruments import Instruments, InstrumentConfig, Measurement
from .plant import SeparatorPlant


class Station:
    def __init__(self, inflow: InflowProfile | None = None, faults: list | None = None,
                 instruments: InstrumentConfig | None = None,
                 p: VesselParams = VESSEL, tuning: ControllerTuning = TUNING):
        self.p = p
        self.inflow = inflow or InflowProfile()
        self.faults = faults or []
        q0, wc0 = self.inflow.base_q_m3h, self.inflow.base_wc
        self.plant = SeparatorPlant(p, q0, wc0)
        self.inst = Instruments(
            instruments or InstrumentConfig(), p,
            drifts=[f for f in self.faults if isinstance(f, SensorDrift)],
            freezes=[f for f in self.faults if isinstance(f, SensorFreeze)])
        pl = self.plant
        self.lic = PI(tuning.lic_kc, tuning.lic_ti, p.level_sp, pl.oil_valve.position)
        self.lc_int = PI(tuning.lc_int_kc, tuning.lc_int_ti, p.interface_sp, pl.water_valve.position)
        self.pic = PI(tuning.pic_kc, tuning.pic_ti, p.pressure_sp_kpa, pl.gas_valve.position)
        self.t = 0.0
        self.truth = pl.last

    def _apply_faults(self, t: float):
        foam = 0.0
        wv = self.plant.water_valve
        for f in self.faults:
            if isinstance(f, Foaming):
                foam = max(foam, f.level(t))
            elif isinstance(f, DumpValveStuck) and t >= f.start_s:
                wv.mode = "stuck"
            elif isinstance(f, DumpValveSluggish) and t >= f.start_s and wv.mode != "stuck":
                wv.mode, wv.sluggish_tau_s, wv.stiction = "sluggish", f.tau_s, f.stiction
        self.plant.foam = foam
        g = 1.0
        for f in self.faults:
            if isinstance(f, GorChange):
                g *= f.factor(t)
        self.plant.gor_factor = g
        em = [f for f in self.faults if isinstance(f, Emulsion)]
        if em:
            self.plant.emul_l, self.plant.emul_phi = em[0].thickness(t), em[0].phi(t)
            self.inst.interface_reads = em[0].sensor_reads

    def _well_tag(self) -> dict:
        """Manifold / well selection status as the DCS would show it (only when announced)."""
        ws = [f for f in self.faults if isinstance(f, GorChange) and f.announced]
        if not ws:
            return {}
        return {"WELL-SEL": float(1 + sum(1 for f in ws if self.t >= f.start_s))}

    def step(self, dt: float | None = None) -> Measurement:
        dt = dt or self.p.dt
        q_in, wc = self.inflow.step(self.t, dt)
        self._apply_faults(self.t)
        truth = self.plant.step(dt, q_in, wc)
        self.t = self.plant.t
        raw = self.inst.sense(truth, self.t)
        # local loops act on their own transmitters
        self.plant.oil_valve.command = self.lic.update(raw["LT-101"], dt)
        self.plant.gas_valve.command = self.pic.update(raw["PT-101"], dt)
        self.plant.water_valve.command = self.lc_int.update(self.inst.local_interface(truth), dt)
        self.truth = truth
        return self.inst.publish(raw, {"LIC-101.OP": self.lic.output, "PIC-101.OP": self.pic.output,
                                       "LIC-102.OP": self.lc_int.output, **self._well_tag()},
                                 truth, self.t)
