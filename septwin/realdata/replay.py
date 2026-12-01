"""Replay a real slug waveform (from Petrobras 3W) as an inflow disturbance.

The existing InflowProfile only knows InflowStep and the synthetic half-sine Slugging.
TemplateSlug adds a periodic disturbance whose period and waveform come from a real
3W trace. ReplayInflow and ReplayStation are subclasses used only by the real-input
evaluation; the demo and the existing scenarios are untouched.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..field.faults import Emulsion, GorChange, SensorDrift, SensorFreeze  # noqa: F401  (re-export for callers)
from ..field.inflow import InflowProfile, InflowStep
from ..field.instruments import InstrumentConfig
from ..field.station import Station
from ..scenarios import Scenario, H
from .threew import SlugTemplate, N_SHAPE


@dataclass
class TemplateSlug:
    """Periodic inflow excess: dq_peak_m3h x template shape (0 to 1) at the template period.

    gas_frac: during a liquid slug the gas-oil ratio is lowered by gas_frac x shape (a liquid
    slug is gas-poor; gas arrives between slugs). 0 disables the gas variant."""
    start_s: float
    template: SlugTemplate
    dq_peak_m3h: float
    end_s: float | None = None
    gas_frac: float = 0.0
    phase0: float = 0.0           # cycle starts here (fraction of the template)

    def shape(self, t: float) -> float:
        if t < self.start_s or (self.end_s is not None and t >= self.end_s):
            return 0.0
        ph = ((t - self.start_s) / self.template.period_s + self.phase0) % 1.0
        return self.template.value(ph)


def quiet_phase(template: SlugTemplate) -> float:
    """Phase (0 to 1) of the lowest part of the cycle, so a run starts in the quiet part."""
    import numpy as np
    k = int(np.argmin(np.convolve(np.r_[template.shape, template.shape[:8]], np.ones(9) / 9, mode="valid")[:N_SHAPE]))
    return k / N_SHAPE


class ReplayInflow(InflowProfile):
    def step(self, t: float, dt: float):
        q, wc = super().step(t, dt)
        for ev in self.events:
            if isinstance(ev, TemplateSlug):
                q += ev.dq_peak_m3h * ev.shape(t)
        return max(q, 0.0), wc


class ReplayStation(Station):
    def _apply_faults(self, t: float):
        super()._apply_faults(t)
        g = self.plant.gor_factor
        for ev in self.inflow.events:
            if isinstance(ev, TemplateSlug) and ev.gas_frac:
                g *= 1.0 - ev.gas_frac * ev.shape(t)
        self.plant.gor_factor = g


@dataclass
class RealScenario(Scenario):
    """Scenario that builds a ReplayStation (so TemplateSlug events work)."""
    meta: dict = field(default_factory=dict)

    def station(self, dp_fitted: bool = True, seed: int = 0, noisy: bool = True,
                sight_glass_period_s: float | None = None) -> Station:
        inflow = ReplayInflow(self.base_q_m3h, self.base_wc, variation=self.variation,
                              events=list(self.events), seed=seed)
        cfg = InstrumentConfig(dp_fitted=dp_fitted, noisy=noisy, seed=seed,
                               sight_glass_period_s=sight_glass_period_s or self.sight_glass_period_s,
                               sight_glass_offset_s=self.sight_glass_offset_s,
                               sight_glass_on_request=self.sight_glass_on_request)
        return ReplayStation(inflow, list(self.faults), cfg)


def amp_tag(a: float) -> str:
    return f"{a:g}"


def slug_only(tpl: SlugTemplate, amp_m3h: float, gas_frac: float = 0.0, n_cycles: int = 4,
              start_s: float = 1.0 * H) -> RealScenario:
    dur = max(3 * H, start_s + n_cycles * tpl.period_s + 0.5 * H)
    name = f"3w_{tpl.name}_slug_a{amp_tag(amp_m3h)}" + ("_gas" if gas_frac else "")
    ev = TemplateSlug(start_s, tpl, amp_m3h, None, gas_frac, quiet_phase(tpl))
    return RealScenario(name, f"Real 3W slug waveform ({tpl.source}), period {tpl.period_s:.0f} s, "
                        f"peak +{amp_m3h:g} m3/h" + (f", gas-oil ratio -{gas_frac:.0%} x shape" if gas_frac else "") + ".",
                        dur, events=[ev], hazard=False,
                        meta=dict(kind="3w_slug", template=tpl.name, amp=amp_m3h, gas=gas_frac))


def slug_with_hazard(tpl: SlugTemplate, amp_m3h: float, hazard: str) -> RealScenario:
    """The proposal's two hidden hazards with a real slug waveform running underneath."""
    from ..field.faults import DumpValveStuck
    ph = quiet_phase(tpl)
    if hazard == "surge":
        ev = [InflowStep(1.5 * H, 1.5 * H, dq_m3h=50.0, wc_to=0.60)]
        faults, dur = [], 6 * H
    elif hazard == "stuck":
        ev = [InflowStep(1.0 * H, None, wc_to=0.52, ramp_s=1800.0)]
        faults, dur = [DumpValveStuck(0.5 * H)], 4 * H
    else:
        raise ValueError(hazard)
    slug = TemplateSlug(0.25 * H, tpl, amp_m3h, None, 0.0, ph)
    return RealScenario(f"3w_{tpl.name}_{hazard}_a{amp_tag(amp_m3h)}",
                        f"{hazard} hazard with real 3W slug waveform ({tpl.source}) running from 0.25 h, peak +{amp_m3h:g} m3/h.",
                        dur, events=[slug] + ev, faults=faults, hazard=True,
                        meta=dict(kind="3w_hazard", template=tpl.name, amp=amp_m3h, hazard=hazard))
