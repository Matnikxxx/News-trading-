"""Account simulator: replays a sequence of trade results (measured) or Monte-Carlo
scenarios (hypothetical) under different allocation and withdrawal policies.

Policies
  fixed      : allocate a fixed USD amount each event (default $100 of a $300 account)
  percent    : allocate a fixed fraction of current balance
  withdraw   : fixed allocation; every profit above the starting balance is withdrawn
  partial    : fixed allocation; `reinvest` share of each profit stays, the rest is withdrawn
  compound   : allocation = fraction of balance, all profits reinvested
Trades are expressed as R = pnl / stake, so one measured history can be replayed under
any allocation. Account is depleted when balance < minimum allocation.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def replay(r_multiples: list[float], start: float = 300.0, alloc: float = 100.0, policy: str = "fixed",
           pct: float = 1 / 3, reinvest: float = 0.5, min_alloc: float = 1.0) -> dict:
    bal, withdrawn, peak, max_dd = start, 0.0, start, 0.0
    curve, wins, losses, streak, worst_streak, skipped = [start], 0, 0, 0, 0, 0
    profit_total, loss_total = 0.0, 0.0
    for r in r_multiples:
        if r is None or not np.isfinite(r):
            skipped += 1
            curve.append(bal)
            continue
        stake = alloc if policy in ("fixed", "withdraw", "partial") else bal * pct
        stake = min(stake, bal)
        if stake < min_alloc:
            break  # depleted
        pnl = r * stake
        bal += pnl
        if pnl > 0:
            wins += 1
            streak = 0
            profit_total += pnl
            if policy == "withdraw" and bal > start:
                withdrawn += bal - start
                bal = start
            elif policy == "partial":
                w = pnl * (1 - reinvest)
                withdrawn += w
                bal -= w
        else:
            losses += 1
            streak += 1
            worst_streak = max(worst_streak, streak)
            loss_total += -pnl
        bal = max(bal, 0.0)
        wealth = bal + withdrawn
        peak = max(peak, wealth)
        max_dd = max(max_dd, (peak - wealth) / peak if peak > 0 else 0)
        curve.append(bal)
    n = wins + losses
    return {"start": start, "final_balance": round(bal, 2), "withdrawn": round(withdrawn, 2),
            "total_wealth": round(bal + withdrawn, 2), "net_profit": round(bal + withdrawn - start, 2),
            "gross_profit": round(profit_total, 2), "gross_loss": round(loss_total, 2),
            "trades": n, "wins": wins, "losses": losses, "skipped": skipped,
            "win_rate": round(wins / n, 4) if n else None, "max_drawdown_pct": round(max_dd * 100, 2),
            "longest_losing_streak": worst_streak, "depleted": bal < min_alloc, "equity_curve": [round(x, 2) for x in curve]}


def monte_carlo(win_rate: float, win_r: float, loss_r: float = -1.0, n_events: int = 36, runs: int = 5000,
                seed: int = 1, **kw) -> dict:
    """HYPOTHETICAL projection: random independent outcomes with the given win rate and payoff."""
    rng = np.random.default_rng(seed)
    finals, dds, ruined = [], [], 0
    for _ in range(runs):
        rs = np.where(rng.random(n_events) < win_rate, win_r, loss_r)
        res = replay(list(rs), **kw)
        finals.append(res["total_wealth"])
        dds.append(res["max_drawdown_pct"])
        ruined += res["depleted"]
    f = np.array(finals)
    return {"hypothetical": True, "win_rate": win_rate, "win_r": win_r, "n_events": n_events, "runs": runs,
            "median_wealth": round(float(np.median(f)), 2), "p05_wealth": round(float(np.percentile(f, 5)), 2),
            "p95_wealth": round(float(np.percentile(f, 95)), 2), "prob_loss": round(float((f < kw.get("start", 300)).mean()), 4),
            "prob_depletion": round(ruined / runs, 4), "median_max_dd_pct": round(float(np.median(dds)), 2),
            "breakeven_win_rate": round(-loss_r / (win_r - loss_r), 4)}


def scenario_grid(start=300.0, alloc=100.0, n_events=36) -> pd.DataFrame:
    rows = []
    for wr in (0.45, 0.50, 0.55, 0.60, 0.65, 0.70):
        for mult, win_r in (("1.5x total", 0.5), ("2x total", 1.0), ("3x total", 2.0), ("4x total", 3.0)):
            r = monte_carlo(wr, win_r, n_events=n_events, runs=2000, start=start, alloc=alloc)
            rows.append({"win_rate": wr, "payout": mult, **{k: r[k] for k in
                         ("median_wealth", "p05_wealth", "p95_wealth", "prob_loss", "prob_depletion", "breakeven_win_rate")}})
    return pd.DataFrame(rows)
