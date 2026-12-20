"""Reconstruct the exact first one-minute candle after a release from real ticks.

TIMESTAMP CONVENTION (documented, tested):
  * T = official release timestamp in UTC (BLS releases are on the minute: 08:30:00 ET).
  * Target candle = all BID ticks with T <= ts < T + 60 s.
    open = first tick at/after T, close = last tick before T+60s, high/low = extremes.
  * If T were not on a minute boundary the window is still [T, T+60s) - the candle is
    anchored to the release, not to the clock minute.
  * pre_price = last bid strictly before T (what a pre-positioned trade enters at).
  * Direction: BULL if close-open > doji_tol, BEAR if < -doji_tol, else DOJI
    (doji_tol per instrument in config/instruments.yaml).
  * Missing data: no tick in the window => status "missing" (never filled in).
    First tick later than 5 s after T => flagged "late_open".
"""
from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd

from config.settings import INSTRUMENTS

PATH_BEFORE_S = 30
PATH_AFTER_S = 900


def classify(open_: float, close: float, doji_tol: float) -> str:
    d = close - open_
    return "BULL" if d > doji_tol else "BEAR" if d < -doji_tol else "DOJI"


def first_minute_candle(ticks: pd.DataFrame, T: pd.Timestamp, doji_tol: float) -> dict:
    w = ticks[(ticks.ts >= T) & (ticks.ts < T + pd.Timedelta(seconds=60))]
    pre = ticks[ticks.ts < T]
    out: dict = {"pre_price": float(pre.bid.iloc[-1]) if len(pre) else np.nan}
    if w.empty:
        out["status"] = "missing"
        return out
    o, c = float(w.bid.iloc[0]), float(w.bid.iloc[-1])
    h, l = float(w.bid.max()), float(w.bid.min())
    first_lag = (w.ts.iloc[0] - T).total_seconds()
    normal = ticks[(ticks.ts >= T - pd.Timedelta(minutes=5)) & (ticks.ts < T - pd.Timedelta(minutes=1))]
    out.update({
        "status": "late_open" if first_lag > 5 else "ok",
        "open": o, "high": h, "low": l, "close": c,
        "body": c - o, "abs_body": abs(c - o), "range": h - l,
        "upper_wick": h - max(o, c), "lower_wick": min(o, c) - l,
        "pct_move": (c - o) / o * 100,
        "direction": classify(o, c, doji_tol),
        "ticks": int(len(w)), "first_tick_lag_s": first_lag,
        "spread_normal": float((normal.ask - normal.bid).median()) if len(normal) else np.nan,
        "spread_release": float((w.ask - w.bid).iloc[: max(1, len(w) // 6)].max()),
        "pre_to_close": c - out["pre_price"] if not np.isnan(out["pre_price"]) else np.nan,
    })
    return out


def second_path(ticks: pd.DataFrame, T: pd.Timestamp, before: int = PATH_BEFORE_S, after: int = PATH_AFTER_S) -> np.ndarray:
    """1-second bars from T-before to T+after: columns bid_h, bid_l, bid_c, ask_h, ask_l, ask_c (float32).

    Seconds without ticks carry the previous close (h=l=c). Rows before the first tick are NaN.
    Row index i covers [T-before+i, T-before+i+1).
    """
    n = before + after
    out = np.full((n, 6), np.nan, dtype=np.float64)
    start = T - pd.Timedelta(seconds=before)
    w = ticks[(ticks.ts >= start) & (ticks.ts < T + pd.Timedelta(seconds=after))]
    if len(w):
        sec = ((w.ts - start).dt.total_seconds()).astype(int).to_numpy()
        g = pd.DataFrame({"s": sec, "b": w.bid.to_numpy(), "a": w.ask.to_numpy()}).groupby("s")
        agg = pd.DataFrame({"bh": g.b.max(), "bl": g.b.min(), "bc": g.b.last(),
                            "ah": g.a.max(), "al": g.a.min(), "ac": g.a.last()})
        out[agg.index.to_numpy()] = agg.to_numpy()
        last = None
        for i in range(n):
            if np.isnan(out[i, 0]):
                if last is not None:
                    out[i] = [last[0], last[0], last[0], last[1], last[1], last[1]]
            else:
                last = (out[i, 2], out[i, 5])
    return out.astype(np.float32)


def reconstruct(inst: str, release_utc: pd.Timestamp) -> tuple[dict, np.ndarray, pd.DataFrame, pd.DataFrame]:
    """Fetch real data and rebuild: (candle record, 1s path, pre-release minute bars, hourly bars)."""
    from collectors import market_data as md
    T = pd.Timestamp(release_utc).tz_convert("UTC")
    start = (T - pd.Timedelta(seconds=PATH_BEFORE_S + 5 * 60)).floor("h")
    end = T + pd.Timedelta(seconds=PATH_AFTER_S)
    hours, h = [], start
    while h < end:
        hours.append(md.ticks_hour(inst, h.to_pydatetime()))
        h += pd.Timedelta(hours=1)
    hours = [x for x in hours if len(x)]
    ticks = pd.concat(hours, ignore_index=True) if hours else pd.DataFrame(columns=["ts", "bid", "ask"])
    rec = first_minute_candle(ticks, T, INSTRUMENTS[inst]["doji_tol"]) if len(ticks) else {"status": "missing"}
    path = second_path(ticks, T) if len(ticks) else np.full((PATH_BEFORE_S + PATH_AFTER_S, 6), np.nan, np.float32)
    # pre-release context: minute bars from 6h before T (strictly before T), hourly bars 15 days back
    m1 = md.minute_candles_range(inst, (T - pd.Timedelta(hours=30)).to_pydatetime(), T.to_pydatetime())
    m1 = m1[m1.ts + pd.Timedelta(minutes=1) <= T]  # only fully completed minutes: no look-ahead
    h1 = md.hour_candles_range(inst, (T - timedelta(days=15)).to_pydatetime(), T.to_pydatetime())
    h1 = h1[h1.ts + pd.Timedelta(hours=1) <= T]
    return rec, path, m1.reset_index(drop=True), h1.reset_index(drop=True)
