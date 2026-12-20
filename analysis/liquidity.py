"""Liquidity pools: previous day/week extremes, session ranges, equal highs/lows, sweeps.

Sessions (America/New_York, ICT convention): Asia 20:00-00:00, London 02:00-05:00,
NY pre-release 07:00-08:30. "Day" = NY trading day starting 18:00 ET the prior evening.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NY = "America/New_York"


def _ny(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["ny"] = d.ts.dt.tz_convert(NY)
    return d


def prev_day_levels(h1: pd.DataFrame, T: pd.Timestamp) -> tuple[float, float]:
    """High/low of the previous NY trading day (18:00 ET boundary) from hourly bars."""
    if h1.empty:
        return np.nan, np.nan
    d = _ny(h1)
    day = (d.ny + pd.Timedelta(hours=6)).dt.date  # 18:00 ET rolls to next trading day
    tday = (T.tz_convert(NY) + pd.Timedelta(hours=6)).date()
    prev = sorted(x for x in day.unique() if x < tday)
    if not prev:
        return np.nan, np.nan
    sel = d[day == prev[-1]]
    return float(sel.high.max()), float(sel.low.min())


def prev_week_levels(h1: pd.DataFrame, T: pd.Timestamp) -> tuple[float, float]:
    if h1.empty:
        return np.nan, np.nan
    d = _ny(h1)
    wk = (d.ny + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.to_period("W-FRI")
    twk = (T.tz_convert(NY) + pd.Timedelta(hours=6)).tz_localize(None).to_period("W-FRI")
    sel = d[wk == twk - 1]
    return (float(sel.high.max()), float(sel.low.min())) if len(sel) else (np.nan, np.nan)


def session_range(m1: pd.DataFrame, T: pd.Timestamp, start_h: float, end_h: float, prev_evening: bool = False) -> tuple[float, float]:
    """High/low of a NY-time session window on the release's NY date (or previous evening)."""
    if m1.empty:
        return np.nan, np.nan
    d = _ny(m1)
    base = T.tz_convert(NY).normalize() - (pd.Timedelta(days=1) if prev_evening else pd.Timedelta(0))
    s, e = base + pd.Timedelta(hours=start_h), base + pd.Timedelta(hours=end_h)
    sel = d[(d.ny >= s) & (d.ny < e)]
    return (float(sel.high.max()), float(sel.low.min())) if len(sel) else (np.nan, np.nan)


def equal_levels(df: pd.DataFrame, tol: float, side: str) -> int:
    """Count pairs of swing highs (side='high') or lows within tol: resting liquidity."""
    from analysis.market_structure import swings
    sh, sl = swings(df, 2)
    vals = df.high.to_numpy()[sh] if side == "high" else df.low.to_numpy()[sl]
    vals = vals[-8:]
    return int(sum(abs(a - b) <= tol for i, a in enumerate(vals) for b in vals[i + 1:]))


def swept(m1_today: pd.DataFrame, level: float, side: str) -> int:
    """1 if price traded through level then closed back on the original side (stop hunt)."""
    if m1_today.empty or not np.isfinite(level):
        return 0
    if side == "high":
        through = m1_today.high > level
        return int(through.any() and m1_today.close.iloc[-1] < level)
    through = m1_today.low < level
    return int(through.any() and m1_today.close.iloc[-1] > level)
