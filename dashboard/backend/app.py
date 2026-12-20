"""FastAPI backend: serves the dashboard and its JSON, plus REST endpoints.

  uvicorn dashboard.backend.app:app --port 8000   then open http://localhost:8000/
The same frontend also works as a static site (GitHub Pages) reading dashboard/frontend/data/*.json.
"""
from __future__ import annotations

import json

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

from config.settings import ALLOWED_EVENTS, DASHBOARD_DATA, ROOT
from money_management.account_simulator import monte_carlo
from money_management.payout_models import target_profit

app = FastAPI(title="NFP/CPI/PPI first-minute research API")


def _read(name: str):
    p = DASHBOARD_DATA / name
    return json.loads(p.read_text()) if p.exists() else None


@app.get("/api/health")
def health():
    return {"ok": True, "events": list(ALLOWED_EVENTS)}


@app.get("/api/summary")
def summary():
    return _read("summary.json") or {}


@app.get("/api/history")
def history(event: str | None = Query(None), year: int | None = None, instrument: str | None = None):
    if event and event not in ALLOWED_EVENTS:
        raise HTTPException(400, f"event must be one of {ALLOWED_EVENTS}")
    rows = _read("history.json") or []
    return [r for r in rows if (not event or r["event"] == event) and (not instrument or r["instrument"] == instrument)
            and (not year or str(r["release_utc"]).startswith(str(year)))]


@app.get("/api/upcoming")
def upcoming():
    return _read("upcoming.json") or {"events": [], "predictions": []}


@app.get("/api/live")
def live():
    return _read("live.json") or {}


@app.get("/api/research")
def research():
    return _read("research.json") or {}


@app.get("/api/simulate")
def simulate(win_rate: float = Query(..., gt=0, lt=1), multiple: float = Query(2.0, gt=1),
             definition: str = "total_payout", events: int = Query(36, ge=1, le=1000),
             start: float = Query(300, gt=0), alloc: float = Query(100, gt=0)):
    if definition not in ("total_payout", "profit_multiple"):
        raise HTTPException(400, "definition must be total_payout or profit_multiple")
    return monte_carlo(win_rate, target_profit(1.0, multiple, definition), n_events=events, runs=2000, start=start, alloc=alloc)


app.mount("/", StaticFiles(directory=ROOT / "dashboard" / "frontend", html=True), name="frontend")
