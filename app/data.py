"""Fictional daily demand series with known structure (generated, not real data)."""
import numpy as np

# All four have a weekly pattern. steady: flat level. trend: growing. shift: level jumps in the last 45 days. spiky: random promotion spikes.
KINDS = {
    "steady": "Steady",
    "trend": "Growing",
    "shift": "Level jump",
    "spiky": "Promo spikes",
}
N = 210
WEEK = np.array([0.0, -8.0, -6.0, -4.0, 4.0, 18.0, 24.0])


def make(kind, seed, n=N):
    if kind not in KINDS:
        raise ValueError("unknown kind")
    rng = np.random.default_rng(seed * 7919 + sorted(KINDS).index(kind))
    t = np.arange(n)
    y = 120.0 + WEEK[t % 7] + rng.normal(0, 6.0, n)
    if kind == "trend":
        y = 70.0 + 0.4 * t + WEEK[t % 7] + rng.normal(0, 6.0, n)
    elif kind == "shift":
        y = y + np.where(t >= n - 45, 45.0, 0.0)
    elif kind == "spiky":
        spikes = rng.random(n) < 0.05
        y = y + spikes * rng.uniform(50, 90, n)
    return np.clip(y, 1.0, None)
