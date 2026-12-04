"""Rolling-origin backtest: fit on data before each origin, forecast the next h days, score."""
import json
import os
import sys

import numpy as np

from . import data, models

H = 14
FOLDS = 6
SEEDS = (1, 10)


def origins(n, h=H, folds=FOLDS):
    return [n - h * k for k in range(folds, 0, -1)]


def smape(a, f):
    d = np.abs(a) + np.abs(f)
    return float(np.mean(np.where(d == 0, 0, 2 * np.abs(a - f) / np.where(d == 0, 1, d)))) * 100


def backtest(y, m=7, h=H, folds=FOLDS):
    y = np.asarray(y, float)
    out = {}
    for name in models.METHODS:
        fc, mae, sm = [], [], []
        for o in origins(len(y), h, folds):
            f = models.forecast(name, y[:o], h, m)
            a = y[o:o + h]
            fc.append([round(float(v), 2) for v in f])
            mae.append(float(np.mean(np.abs(a - f))))
            sm.append(smape(a, f))
        out[name] = {"forecasts": fc, "mae": mae, "smape": sm}
    return out


def summary(bt):
    return {k: {"mae": float(np.mean(v["mae"])), "smape": float(np.mean(v["smape"]))} for k, v in bt.items()}


def run(seeds=SEEDS):
    res = {}
    for kind in data.KINDS:
        rows = []
        for seed in range(seeds[0], seeds[1] + 1):
            rows.append(summary(backtest(data.make(kind, seed))))
        res[kind] = {k: {"mae": float(np.mean([r[k]["mae"] for r in rows])),
                         "smape": float(np.mean([r[k]["smape"] for r in rows])),
                         "wins": int(sum(1 for r in rows if min(r, key=lambda q: r[q]["mae"]) == k))}
                     for k in models.METHODS}
    return {"seeds": list(seeds), "folds": FOLDS, "horizon": H, "by_kind": res}


if __name__ == "__main__":
    b = run()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bench.json")
    with open(path, "w") as fh:
        json.dump(b, fh)
    for kind, r in b["by_kind"].items():
        print(kind, {k: round(v["smape"], 1) for k, v in r.items()}, {k: v["wins"] for k, v in r.items()})
