import json
import os
from functools import lru_cache

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import data, evaluate, models

BASE = os.path.dirname(os.path.abspath(__file__))
COMMIT = (os.environ.get("RENDER_GIT_COMMIT") or "dev")[:7]
MAX_POINTS = 1000

app = FastAPI(title="ForecastLab", docs_url=None, redoc_url=None)


class PasteIn(BaseModel):
    text: str
    period: int = 7


@lru_cache(maxsize=1)
def _bench():
    path = os.path.join(BASE, "bench.json")
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return evaluate.run()


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/api/health")
def health():
    return {"ok": True, "commit": COMMIT}


@app.get("/api/config")
def config():
    return {"methods": models.METHODS, "kinds": data.KINDS, "horizon": evaluate.H, "folds": evaluate.FOLDS}


@app.get("/api/run")
def run(kind: str = "steady", seed: int = 1):
    if kind not in data.KINDS:
        raise HTTPException(400, "Unknown kind.")
    seed = max(1, min(int(seed), 9999))
    y = data.make(kind, seed)
    bt = evaluate.backtest(y)
    return {"kind": kind, "seed": seed, "series": [round(float(v), 2) for v in y],
            "origins": evaluate.origins(len(y)), "horizon": evaluate.H, "results": bt}


@app.post("/api/paste")
def paste(b: PasteIn):
    try:
        y = [float(x) for x in b.text.replace(",", " ").split()]
    except ValueError:
        raise HTTPException(400, "Use numbers only, separated by spaces, commas or new lines.")
    if not all(np.isfinite(y)):
        raise HTTPException(400, "Use finite numbers only.")
    if b.period not in (1, 7, 12):
        raise HTTPException(400, "Period must be 1, 7 or 12.")
    if len(y) > MAX_POINTS:
        raise HTTPException(400, f"Use at most {MAX_POINTS} numbers.")
    m = b.period
    need = max(30, 4 * m + 12)
    if len(y) < need:
        raise HTTPException(400, f"Paste at least {need} numbers for a period of {m}.")
    h = max(2, min(evaluate.H, len(y) // 8))
    folds = 3
    bt = evaluate.backtest(y, m, h, folds)
    summ = evaluate.summary(bt)
    best = min(summ, key=lambda k: summ[k]["mae"])
    return {"points": len(y), "horizon": h, "folds": folds, "summary": summ, "best": best,
            "next": [round(float(v), 2) for v in models.forecast(best, y, h, m)]}


@app.get("/api/benchmark")
def benchmark():
    return _bench()


app.mount("/static", StaticFiles(directory=os.path.join(BASE, "static")), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(BASE, "static", "index.html"))
