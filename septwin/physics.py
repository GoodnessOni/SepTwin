"""Shared physics: horizontal vessel geometry and separation correlations.

Pure functions only. Both the simulated plant and the twin use these formulas,
but each passes its own parameters (the twin is given a deliberately wrong water
density), so sharing code does not leak plant truth to the twin.
"""
import math

from .params import G


def segment_area(h: float, r: float) -> float:
    """Cross-section area (m2) of liquid at depth h in a horizontal cylinder of radius r."""
    h = min(max(h, 0.0), 2.0 * r)
    return r * r * math.acos((r - h) / r) - (r - h) * math.sqrt(max(2.0 * r * h - h * h, 0.0))


def chord_width(h: float, r: float) -> float:
    """Liquid surface width (m) at depth h."""
    return 2.0 * math.sqrt(max(2.0 * r * h - h * h, 0.0))


def volume_from_level(h: float, r: float, length: float) -> float:
    return length * segment_area(h, r)


def level_from_volume(v: float, r: float, length: float) -> float:
    """Invert volume_from_level by safeguarded Newton iteration."""
    a = v / length
    full = math.pi * r * r
    if a <= 0.0:
        return 0.0
    if a >= full:
        return 2.0 * r
    lo, hi = 0.0, 2.0 * r
    h = 2.0 * r * a / full
    for _ in range(50):
        f = segment_area(h, r) - a
        if abs(f) < 1e-12:
            break
        if f > 0:
            hi = h
        else:
            lo = h
        w = chord_width(h, r)
        h_new = h - f / w if w > 1e-9 else 0.5 * (lo + hi)
        if not (lo < h_new < hi):
            h_new = 0.5 * (lo + hi)
        h = h_new
    return h


def logistic(x: float, x50: float, width: float) -> float:
    z = (x - x50) / width
    if z > 50:
        return 1.0
    if z < -50:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def stokes_velocity(d: float, drho: float, mu: float) -> float:
    return G * d * d * abs(drho) / (18.0 * mu)


def water_in_oil(h_i: float, p, shift: float = 0.0, settle_factor: float = 1.0) -> float:
    """Water fraction in the oil outlet (carry-over index). shift lowers the critical height."""
    c = p.co_base * settle_factor + p.co_max * logistic(h_i, p.co_h50 - shift, p.co_width)
    return min(c, 0.9)


def oil_in_water(h_i: float, p, settle_factor: float = 1.0) -> float:
    """Oil fraction in the water outlet (carry-under index)."""
    c = p.cu_base * settle_factor + p.cu_max * logistic(-h_i, -p.cu_h50, p.cu_width)
    return min(c, 0.9)


def blowby_index(h_l: float, p) -> float:
    """0 to 1 risk that gas leaves through the oil outlet as total level falls."""
    return logistic(-h_l, -p.bb_h50, p.bb_width)


def liquid_to_gas_index(h_l: float, p) -> float:
    return logistic(h_l, p.lco_h50, p.lco_width)


def dp_bottom_to_top(h_l: float, h_i: float, rho_o: float, rho_w: float) -> float:
    """DP (Pa) across the liquid column. Gas space pressure cancels."""
    h_i = min(h_i, h_l)
    return G * (rho_w * h_i + rho_o * (h_l - h_i))


def interface_at_fraction(target: float, p, shift: float = 0.0) -> float:
    """Interface height (m) where water_in_oil equals target, by bisection."""
    lo, hi = 0.0, 2.0 * p.radius
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if water_in_oil(mid, p, shift) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
