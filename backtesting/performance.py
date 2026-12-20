"""Trading simulation of out-of-sample predictions on real 1-second paths.

Kept separate from prediction accuracy: a correct candle call can lose money
(spread, stop hit by a wick) and a wrong call can make money.

Exit grid
  stop  : exp_range (model's expected first-minute range), atr1 (1x pre-release 5m ATR), atr2
  target: none (time exit) or R = 0.5, 1, 2, 3, 4  (R = profit / stake)
          total_payout 1.5x/2x/3x/4x  == R 0.5/1/2/3 ; profit_multiple 2x/3x/4x == R 2/3/4
  exit  : 60 s (first-candle close), 300 s, 900 s
Entry: pre-positioned 10 s before release at the real ask (long) / bid (short).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from collectors.historical_data import load_path
from money_management.account_simulator import replay
from money_management.payout_models import simulate_trade
from money_management.risk_analysis import summary

STAKE = 100.0
STOPS = ("exp_range", "atr1", "atr2")
TARGETS = (None, 0.5, 1.0, 2.0, 3.0, 4.0)
EXITS = (60, 300, 900)
PRIMARY = {"stop": "exp_range", "target_r": None, "exit_s": 60}


def _stop_dist(row: pd.Series, kind: str) -> float:
    atr5 = row.pre_price * row.vol_atr5_rel_price / 1e4 if np.isfinite(row.get("vol_atr5_rel_price", np.nan)) else np.nan
    spread = row.spread_normal if np.isfinite(row.get("spread_normal", np.nan)) else 0.0
    base = {"exp_range": row.expected_range, "atr1": atr5, "atr2": 2 * atr5}[kind]
    return max(base, 3 * spread) if np.isfinite(base) else np.nan


def simulate(preds: pd.DataFrame, leverage: float = 1000, mode: str = "risk", grid: bool = True) -> pd.DataFrame:
    trades = preds[preds.signal.isin(["BUY", "SELL", "SPIKE-UP", "SPIKE-DOWN"])]
    configs = [(s, t, e) for s in STOPS for t in TARGETS for e in EXITS] if grid else [tuple(PRIMARY.values())]
    rows = []
    for r in trades.itertuples(index=False):
        row = pd.Series(r._asdict())
        path = load_path(row.instrument, row.event_id)
        side = 1 if row.signal in ("BUY", "SPIKE-UP") else -1
        for s, t, e in configs:
            sd = _stop_dist(row, s)
            if not np.isfinite(sd) or sd <= 0:
                continue
            res = simulate_trade(path, row.instrument, side, STAKE, sd, t * sd if t else None, exit_at_s=e,
                                 mode=mode, leverage=leverage)
            rows.append({"event_id": row.event_id, "event": row.event, "instrument": row.instrument,
                         "fold": row.fold, "year": row.year, "signal": row.signal, "confidence": row.confidence,
                         "direction": row.direction, "correct": row.correct, "stop": s, "target_r": t, "exit_s": e,
                         "stop_dist": sd, **res.dict()})
    return pd.DataFrame(rows)


def config_summary(trades: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (s, t, e), g in trades.groupby(["stop", trades.target_r.fillna(0), "exit_s"]):
        st = summary(g.pnl_conservative.tolist())
        out.append({"stop": s, "target_r": t or None, "exit_s": e, "ambiguous": int((g.status == "ambiguous").sum()),
                    "no_data": int((g.status == "no_data").sum()), "target_hits": int((g.status == "target").sum()),
                    "stop_hits": int((g.status == "stop").sum()), **st})
    return pd.DataFrame(out).sort_values("total_pnl", ascending=False)


def one_trade_per_event(trades: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """User's plan: a single $100 allocation per release -> take the highest-confidence instrument
    (chosen from pre-release confidence only, never from the outcome)."""
    t = trades[(trades.stop == cfg["stop"]) & (trades.exit_s == cfg["exit_s"])]
    t = t[t.target_r.isna()] if cfg["target_r"] is None else t[t.target_r == cfg["target_r"]]
    t = t[t.status != "no_data"]
    return t.sort_values("confidence", ascending=False).drop_duplicates("event_id").sort_values("event_id")


def user_plan(trades: pd.DataFrame, events_order: pd.Series | None = None) -> dict:
    """$300 account, $100 per release, 2x payout in both definitions, fixed and withdraw policies."""
    out = {}
    for label, r_target in (("2x_total_payout", 1.0), ("2x_profit_multiple", 2.0)):
        t = one_trade_per_event(trades, {"stop": "exp_range", "target_r": r_target, "exit_s": 300})
        t = t.assign(_ts=t.event_id.str[-10:]).sort_values("_ts")
        rs = (t.pnl_conservative / STAKE).tolist()
        out[label] = {"trades": len(rs), "fixed": replay(rs, 300, 100, "fixed"),
                      "withdraw": replay(rs, 300, 100, "withdraw"), "compound_33pct": replay(rs, 300, 100, "compound"),
                      "partial_50pct": replay(rs, 300, 100, "partial", reinvest=0.5),
                      "outcomes": t.status.value_counts().to_dict()}
    return out
