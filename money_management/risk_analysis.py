"""Risk statistics for measured trade lists: expectancy, profit factor, Kelly, streak odds, significance."""
from __future__ import annotations

import math

import numpy as np


def summary(pnls: list[float]) -> dict:
    p = np.array([x for x in pnls if x is not None and np.isfinite(x)], float)
    if not len(p):
        return {"trades": 0}
    w, l = p[p > 0], p[p <= 0]
    wr = len(w) / len(p)
    avg_w, avg_l = (w.mean() if len(w) else 0.0), (-l.mean() if len(l) else 0.0)
    kelly = wr - (1 - wr) / (avg_w / avg_l) if avg_l > 0 and avg_w > 0 else float("nan")
    return {"trades": int(len(p)), "win_rate": round(wr, 4), "total_pnl": round(float(p.sum()), 2),
            "expectancy": round(float(p.mean()), 2), "avg_win": round(float(avg_w), 2), "avg_loss": round(float(avg_l), 2),
            "profit_factor": round(float(w.sum() / -l.sum()), 3) if len(l) and l.sum() < 0 else None,
            "kelly_fraction": round(float(kelly), 4) if np.isfinite(kelly) else None,
            "t_stat": round(float(p.mean() / (p.std(ddof=1) / math.sqrt(len(p)))), 3) if len(p) > 2 and p.std() > 0 else None}


def binomial_p_value(k: int, n: int, p0: float = 0.5) -> float:
    """One-sided P(X >= k) under H0 hit-rate p0: is accuracy better than chance?"""
    if n == 0:
        return float("nan")
    from scipy.stats import binom  # exact sum overflows float for n > ~1000
    return float(binom.sf(k - 1, n, p0))


def prob_losing_streak(win_rate: float, streak: int, n: int, runs: int = 20000, seed: int = 3) -> float:
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(runs):
        loss = rng.random(n) >= win_rate
        run = best = 0
        for x in loss:
            run = run + 1 if x else 0
            best = max(best, run)
        hits += best >= streak
    return hits / runs
