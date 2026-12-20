"""Market structure: swing points, HH/HL/LH/LL, Break of Structure, Change of Character."""
from __future__ import annotations

import numpy as np
import pandas as pd


def swings(df: pd.DataFrame, k: int = 2) -> tuple[list[int], list[int]]:
    """Fractal swing highs/lows: bar i is a swing high if its high is the max of i-k..i+k.
    Only bars with k confirmed bars after them qualify (no look-ahead past the frame end)."""
    hi, lo = df.high.to_numpy(), df.low.to_numpy()
    sh, sl = [], []
    for i in range(k, len(df) - k):
        if hi[i] == hi[i - k:i + k + 1].max() and (hi[i] > hi[i - k:i]).all():
            sh.append(i)
        if lo[i] == lo[i - k:i + k + 1].min() and (lo[i] < lo[i - k:i]).all():
            sl.append(i)
    return sh, sl


def structure(df: pd.DataFrame, k: int = 2) -> dict:
    """trend: +1 HH&HL, -1 LH&LL, 0 mixed. bos: +1 last close broke last swing high, -1 broke low.
    choch: 1 if the latest break is against the prior trend (change of character)."""
    out = {"trend": 0, "bos": 0, "choch": 0, "hh_count": 0, "ll_count": 0}
    if len(df) < 2 * k + 3:
        return out
    sh, sl = swings(df, k)
    hi, lo, close = df.high.to_numpy(), df.low.to_numpy(), df.close.to_numpy()
    if len(sh) >= 2 and len(sl) >= 2:
        hh, hl = hi[sh[-1]] > hi[sh[-2]], lo[sl[-1]] > lo[sl[-2]]
        out["trend"] = 1 if (hh and hl) else -1 if (not hh and not hl) else 0
    out["hh_count"] = int(sum(hi[b] > hi[a] for a, b in zip(sh, sh[1:])))
    out["ll_count"] = int(sum(lo[b] < lo[a] for a, b in zip(sl, sl[1:])))
    last = close[-1]
    if sh and last > hi[sh[-1]]:
        out["bos"] = 1
    elif sl and last < lo[sl[-1]]:
        out["bos"] = -1
    if out["bos"] and out["trend"] and out["bos"] != out["trend"]:
        out["choch"] = 1
    return out


def displacement(df: pd.DataFrame, atr_val: float, mult: float = 2.0, lookback: int = 60) -> int:
    """+1/-1 if a candle body in the lookback exceeded mult*ATR (latest such candle's sign), else 0."""
    if not np.isfinite(atr_val) or atr_val <= 0 or df.empty:
        return 0
    t = df.tail(lookback)
    body = (t.close - t.open).to_numpy()
    idx = np.where(np.abs(body) > mult * atr_val)[0]
    return int(np.sign(body[idx[-1]])) if len(idx) else 0
