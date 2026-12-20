"""ICT / Smart-Money concepts as measurable features. None is assumed to work: each is
tested on its own and in combination by learning/improvement_engine.py and reported in
research/ICT_SMC_RESEARCH.md.

Definitions used (3-candle convention, bars a, b, c consecutive):
  Bullish FVG   : low[c] > high[a]  -> gap (high[a], low[c]).   Bearish FVG: high[c] < low[a].
  Filled        : later price traded back through the far side of the gap.
  Inverse FVG   : an FVG that price closed through (its polarity flips).
  BPR           : overlapping bullish and bearish FVGs (balanced price range).
  Order block   : last opposite candle before a displacement candle (body > 1.5*ATR) that broke structure.
  Breaker       : an order block that price later closed through (failed OB).
  Premium/discount: position of price inside the dealing range (0 = low, 1 = high); OTE = 0.62-0.79 retrace.
  Judas swing   : early-session move (from NY midnight open) in one direction followed by reversal through the open.
  Power of 3    : accumulation (Asia range) -> manipulation (sweep of Asia range) -> distribution sign.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def fvgs(df: pd.DataFrame) -> list[dict]:
    hi, lo, cl = df.high.to_numpy(), df.low.to_numpy(), df.close.to_numpy()
    out = []
    for i in range(2, len(df)):
        if lo[i] > hi[i - 2]:
            out.append({"i": i, "dir": 1, "bottom": hi[i - 2], "top": lo[i]})
        elif hi[i] < lo[i - 2]:
            out.append({"i": i, "dir": -1, "bottom": hi[i], "top": lo[i - 2]})
    for g in out:  # fill / inversion status using only bars after creation
        after = slice(g["i"] + 1, len(df))
        if g["dir"] == 1:
            g["filled"] = bool((lo[after] <= g["bottom"]).any())
            g["inverted"] = bool((cl[after] < g["bottom"]).any())
        else:
            g["filled"] = bool((hi[after] >= g["top"]).any())
            g["inverted"] = bool((cl[after] > g["top"]).any())
    return out


def fvg_features(df: pd.DataFrame, price: float, atr_val: float) -> dict:
    g = fvgs(df)
    open_ = [x for x in g if not x["filled"]]
    above = [x for x in open_ if x["bottom"] > price]
    below = [x for x in open_ if x["top"] < price]
    inv = [x for x in g if x["inverted"]]
    bull, bear = [x for x in g if x["dir"] == 1], [x for x in g if x["dir"] == -1]
    bpr = int(any(max(a["bottom"], b["bottom"]) < min(a["top"], b["top"]) for a in bull[-5:] for b in bear[-5:]))
    norm = atr_val if np.isfinite(atr_val) and atr_val > 0 else np.nan
    return {
        "fvg_last_dir": g[-1]["dir"] if g else 0,
        "fvg_open_above_dist": (min(x["bottom"] for x in above) - price) / norm if above else np.nan,
        "fvg_open_below_dist": (price - max(x["top"] for x in below)) / norm if below else np.nan,
        "fvg_open_balance": len([x for x in open_ if x["dir"] == 1]) - len([x for x in open_ if x["dir"] == -1]),
        "ifvg_last_dir": -inv[-1]["dir"] if inv else 0,
        "bpr_present": bpr,
    }


def order_blocks(df: pd.DataFrame, atr_val: float, mult: float = 1.5) -> list[dict]:
    if not np.isfinite(atr_val) or atr_val <= 0:
        return []
    o, c, h, l = (df[x].to_numpy() for x in ("open", "close", "high", "low"))
    out = []
    for i in range(1, len(df)):
        body = c[i] - o[i]
        if abs(body) < mult * atr_val:
            continue
        d = int(np.sign(body))
        j = i - 1
        while j >= max(0, i - 5) and np.sign(c[j] - o[j]) == d:
            j -= 1
        if j < 0 or np.sign(c[j] - o[j]) != -d:
            continue
        ob = {"i": j, "dir": d, "top": h[j], "bottom": l[j]}
        rest = slice(i + 1, len(df))
        ob["breaker"] = bool((c[rest] < l[j]).any()) if d == 1 else bool((c[rest] > h[j]).any())
        out.append(ob)
    return out


def ob_features(df: pd.DataFrame, price: float, atr_val: float) -> dict:
    obs = order_blocks(df, atr_val)
    live = [x for x in obs if not x["breaker"]]
    inside = [x for x in live if x["bottom"] <= price <= x["top"]]
    br = [x for x in obs if x["breaker"]]
    return {"ob_last_dir": live[-1]["dir"] if live else 0, "in_ob_dir": inside[-1]["dir"] if inside else 0,
            "breaker_last_dir": -br[-1]["dir"] if br else 0, "mitigation_count": len(obs) - len(live)}


def premium_discount(price: float, hi: float, lo: float) -> float:
    return (price - lo) / (hi - lo) if np.isfinite(hi) and np.isfinite(lo) and hi > lo else np.nan


def in_ote(pd_pos: float, trend: int) -> int:
    """Optimal trade entry: 62-79% retracement against the trend."""
    if not np.isfinite(pd_pos) or trend == 0:
        return 0
    retr = 1 - pd_pos if trend == 1 else pd_pos
    return int(0.62 <= retr <= 0.79) * trend


def judas_swing(m1_ny_day: pd.DataFrame, midnight_open: float) -> int:
    """+1: early drop below midnight open then reclaimed (bullish Judas); -1 the mirror; 0 none."""
    if m1_ny_day.empty or not np.isfinite(midnight_open):
        return 0
    first = m1_ny_day.head(180)  # first 3 hours after midnight
    last = m1_ny_day.close.iloc[-1]
    if first.low.min() < midnight_open and last > midnight_open and first.close.iloc[-1] < midnight_open:
        return 1
    if first.high.max() > midnight_open and last < midnight_open and first.close.iloc[-1] > midnight_open:
        return -1
    return 0


def power_of_three(asia_hi: float, asia_lo: float, day: pd.DataFrame) -> int:
    """+1 if Asia low was swept then price closed above Asia high-mid (bullish PO3), -1 mirror, else 0."""
    if day.empty or not (np.isfinite(asia_hi) and np.isfinite(asia_lo)):
        return 0
    mid, last = (asia_hi + asia_lo) / 2, day.close.iloc[-1]
    if day.low.min() < asia_lo and last > mid:
        return 1
    if day.high.max() > asia_hi and last < mid:
        return -1
    return 0
