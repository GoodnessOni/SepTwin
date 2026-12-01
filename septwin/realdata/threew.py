"""Petrobras 3W severe slugging (class 3): extract period, amplitude and waveform.

3W v2.0.0 (CC BY 4.0, github.com/petrobras/3W). The three kept files are real severe
slugging events on offshore wells. They have pressures and temperatures at 1 Hz but
NO liquid flow rate at the choke, so the flow amplitude cannot be calibrated from the
data. What the data does give is:
  * period of the slug cycle (autocorrelation of the detrended, smoothed pressure),
  * the waveform of one cycle (cycles cut at pressure peaks, resampled, median),
  * the relative size of the pressure swing (reported, not used to scale flow).
The flow amplitude is a swept assumption in the evaluation.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "petrobras_3w"
TAG = "P-MON-CKP"      # pressure upstream of the production choke
N_SHAPE = 240


@dataclass
class SlugTemplate:
    name: str
    source: str
    tag: str
    period_s: float
    shape: np.ndarray            # one cycle, 0 to 1, peak 1, N_SHAPE points
    rel_pp: float                # (p95 - p5) / median of the real pressure
    n_cycles_found: int
    peak_to_mean: float          # mean of shape (how spiky the waveform is; 1 = square)
    fwhm_frac: float             # fraction of the cycle spent above half height

    def value(self, phase01: float) -> float:
        """Shape at a phase in [0, 1), linear interpolation, periodic."""
        x = (phase01 % 1.0) * N_SHAPE
        i = int(x)
        f = x - i
        return float(self.shape[i % N_SHAPE] * (1 - f) + self.shape[(i + 1) % N_SHAPE] * f)


def _moving_mean(x: np.ndarray, n: int) -> np.ndarray:
    n = max(1, int(n))
    k = np.ones(n) / n
    pad = np.r_[np.full(n // 2, x[0]), x, np.full(n - n // 2 - 1, x[-1])]
    return np.convolve(pad, k, mode="valid")


def estimate_period(x: np.ndarray, min_lag: int = 600, max_lag: int | None = None) -> float:
    """Period in samples from the first strong autocorrelation peak after min_lag."""
    y = x - np.polyval(np.polyfit(np.arange(len(x)), x, 1), np.arange(len(x)))
    y = _moving_mean(y, 60)
    y = y - y.mean()
    n = len(y)
    max_lag = max_lag or n // 2
    f = np.fft.rfft(y, 2 * n)
    ac = np.fft.irfft(f * np.conj(f))[:n]
    ac = ac / ac[0]
    lo, hi = min_lag, min(max_lag, n - 1)
    seg = ac[lo:hi]
    # local maxima, take the highest
    idx = np.flatnonzero((seg[1:-1] > seg[:-2]) & (seg[1:-1] >= seg[2:])) + 1
    if idx.size == 0:
        return float(lo + np.argmax(seg))
    best = idx[np.argmax(seg[idx])]
    return float(lo + best)


def extract(x: np.ndarray, name: str, source: str, tag: str = TAG) -> SlugTemplate:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    per = estimate_period(x)
    y = _moving_mean(x, 120)
    # cut cycles at pressure peaks, at least 0.7 period apart
    dmin = int(0.7 * per)
    peaks = []
    order = np.argsort(y)[::-1]
    taken = np.zeros(len(y), bool)
    for i in order:
        if taken[max(0, i - dmin):i + dmin].any():
            continue
        # peak must stand clear of the series (above its median)
        if y[i] < np.median(y):
            break
        peaks.append(i)
        taken[i] = True
    peaks = sorted(peaks)
    cyc = []
    for a, b in zip(peaks[:-1], peaks[1:]):
        if 0.6 * per <= b - a <= 1.5 * per:
            seg = y[a:b + 1]
            cyc.append(np.interp(np.linspace(0, len(seg) - 1, N_SHAPE), np.arange(len(seg)), seg))
    if len(cyc) >= 2:
        shape = np.median(np.array(cyc), axis=0)
        n_found = len(cyc)
    else:                                   # fall back to folding at the estimated period
        k = int(per)
        m = len(y) // k
        shape = np.median(np.array([np.interp(np.linspace(0, k - 1, N_SHAPE), np.arange(k), y[i * k:(i + 1) * k])
                                    for i in range(m)]), axis=0)
        n_found = m
    shape = shape - shape.min()
    shape = shape / max(shape.max(), 1e-12)
    p5, p95 = np.percentile(x, [5, 95])
    med = np.median(x)
    return SlugTemplate(name=name, source=source, tag=tag, period_s=float(per), shape=shape,
                        rel_pp=float((p95 - p5) / abs(med)), n_cycles_found=int(n_found),
                        peak_to_mean=float(shape.mean()), fwhm_frac=float((shape > 0.5).mean()))


def load_templates() -> list[SlugTemplate]:
    """The three real severe-slugging files in data/petrobras_3w (class 3 rows only)."""
    import pandas as pd
    out = []
    for i, f in enumerate(sorted(DATA.glob("*.parquet")), 1):
        d = pd.read_parquet(f)
        s = d[TAG][d["class"] == 3].dropna()
        if len(s) < 3600:
            continue
        out.append(extract(s.to_numpy(float), f"3W-{i}", f.name))
    return out
