"""Paper trading: execute stored pre-release predictions against the REAL tick path after the release.

Never sends orders anywhere. Execution model = backtest model (pre-positioned 10 s before
release at real ask/bid, real spread, slippage, commission, 1:1000 hypothetical leverage,
stop-based sizing, ambiguous same-second stop/target recorded as ambiguous).
Prediction accuracy and trade P&L are recorded separately.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from backtesting.event_reconstruction import reconstruct
from config.settings import PREDICTIONS
from learning.prediction_review import review_live
from money_management.payout_models import simulate_trade
from prediction import live

TRADES = PREDICTIONS / "paper_trades.jsonl"
PORTFOLIO = PREDICTIONS / "paper_portfolio.json"
START, ALLOC = 300.0, 100.0
TARGET_R = 1.0   # 2x total payout on the $100 allocation
EXIT_S = 300


def done() -> set[str]:
    if not TRADES.exists():
        return set()
    return {json.loads(x)["prediction_id"] for x in TRADES.read_text().splitlines() if x.strip()}


def portfolio() -> dict:
    return json.loads(PORTFOLIO.read_text()) if PORTFOLIO.exists() else {
        "start": START, "balance": START, "withdrawn": 0.0, "allocation": ALLOC, "trades": 0, "wins": 0,
        "losses": 0, "events": [], "equity": [START], "policy": "fixed $100 per release, profits above $300 withdrawn"}


def execute(now: datetime | None = None, slippage_spreads: float = 0.0) -> list[dict]:
    now = pd.Timestamp(now or datetime.now(timezone.utc))
    recs = [r for r in live.records() if r["prediction_id"] not in done()
            and pd.Timestamp(r["release_utc"]) + pd.Timedelta(minutes=35) < now]
    pf, out = portfolio(), []
    by_event: dict[str, list] = {}
    for r in recs:
        if pd.Timestamp(r["created_utc"]) >= pd.Timestamp(r["release_utc"]):
            continue  # invalid: not made before the release
        candle, path, _, _ = reconstruct(r["instrument"], pd.Timestamp(r["release_utc"]))
        review = review_live(r, candle)
        res = None
        if r["signal"] != "NO TRADE" and r.get("expected_range"):
            side = 1 if r["signal"] in ("BUY", "SPIKE-UP") else -1
            sd = float(r["expected_range"])
            spread = candle.get("spread_normal") or 0.0
            res = simulate_trade(path, r["instrument"], side, ALLOC, max(sd, 3 * spread), TARGET_R * max(sd, 3 * spread),
                                 exit_at_s=EXIT_S, slippage=slippage_spreads * spread, equity=pf["balance"]).dict()
        row = {"prediction_id": r["prediction_id"], "event_id": r["event_id"], "instrument": r["instrument"],
               "executed_utc": now.isoformat(), "candle": {k: candle.get(k) for k in ("status", "open", "high", "low", "close", "direction", "range")},
               "review": review, "trade": res}
        with open(TRADES, "a") as f:
            f.write(json.dumps(row, default=str) + "\n")
        out.append(row)
        if res:
            by_event.setdefault(r["event_id"], []).append((r["confidence"], res))
    for eid, lst in by_event.items():  # account takes one trade per release: highest confidence
        _, res = max(lst, key=lambda x: x[0])
        pnl = res["pnl_conservative"]
        if pnl != pnl:  # NaN: no data
            continue
        pf["balance"] += pnl
        pf["trades"] += 1
        pf["wins" if pnl > 0 else "losses"] += 1
        if pf["balance"] > START:
            pf["withdrawn"] += pf["balance"] - START
            pf["balance"] = START
        pf["events"].append({"event_id": eid, "pnl": round(pnl, 2), "status": res["status"]})
        pf["equity"].append(round(pf["balance"], 2))
    PREDICTIONS.mkdir(parents=True, exist_ok=True)
    PORTFOLIO.write_text(json.dumps(pf, indent=1))
    return out


