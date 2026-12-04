"""Six forecasting methods, numpy only. Each takes the history y, a horizon h and the
season length m, and sees nothing but y."""
import numpy as np

METHODS = {
    "naive": "Naive (last value)",
    "snaive": "Seasonal naive (same day last week)",
    "mavg": "Moving average (last 7 days)",
    "ses": "Exponential smoothing",
    "hw": "Holt-Winters (trend + weekly)",
    "reg": "Regression (trend + weekday)",
}


def naive(y, h, m):
    return np.repeat(y[-1], h)


def snaive(y, h, m):
    if m <= 1 or len(y) < m:
        return naive(y, h, m)
    return np.array([y[len(y) - m + (k % m)] for k in range(h)])


def mavg(y, h, m):
    return np.repeat(np.mean(y[-7:]), h)


def _ses_run(y, a):
    lvl, sse = y[0], 0.0
    for v in y[1:]:
        sse += (v - lvl) ** 2
        lvl = lvl + a * (v - lvl)
    return lvl, sse


def ses(y, h, m):
    best = min((_ses_run(y, a)[1], a) for a in (0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9))[1]
    return np.repeat(_ses_run(y, best)[0], h)


def _hw_run(y, m, a, b, g):
    lvl = float(np.mean(y[:m]))
    tr = (float(np.mean(y[m:2 * m])) - lvl) / m
    s = [float(v) - lvl for v in y[:m]]
    sse = 0.0
    for t in range(m, len(y)):
        i = t % m
        pred = lvl + tr + s[i]
        sse += (y[t] - pred) ** 2
        new = a * (y[t] - s[i]) + (1 - a) * (lvl + tr)
        tr = b * (new - lvl) + (1 - b) * tr
        s[i] = g * (y[t] - new) + (1 - g) * s[i]
        lvl = new
    return lvl, tr, s, sse


def hw(y, h, m):
    if m <= 1 or len(y) < 2 * m:
        return ses(y, h, m)
    best = None
    for a in (0.1, 0.3, 0.5):
        for b in (0.01, 0.1):
            for g in (0.1, 0.3, 0.5):
                r = _hw_run(y, m, a, b, g)
                if best is None or r[3] < best[3]:
                    best = r
    lvl, tr, s, _ = best
    n = len(y)
    return np.array([lvl + (k + 1) * tr + s[(n + k) % m] for k in range(h)])


def reg(y, h, m, window=120):
    y = np.asarray(y, float)
    n = len(y)
    lo = max(0, n - window)
    idx = np.arange(lo, n)

    def design(ts):
        cols = [np.ones(len(ts)), ts - n]
        if m > 1:
            cols += [(ts % m == d).astype(float) for d in range(1, m)]
        return np.column_stack(cols)

    coef, *_ = np.linalg.lstsq(design(idx), y[lo:], rcond=None)
    return design(np.arange(n, n + h)) @ coef


FUNCS = {"naive": naive, "snaive": snaive, "mavg": mavg, "ses": ses, "hw": hw, "reg": reg}


def forecast(name, y, h, m=7):
    return np.maximum(FUNCS[name](np.asarray(y, float), h, m), 0.0)
