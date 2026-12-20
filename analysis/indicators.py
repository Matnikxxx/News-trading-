"""Classic indicators on OHLCV frames (columns open, high, low, close, volume). Pure pandas."""
from __future__ import annotations

import numpy as np
import pandas as pd


def resample(m1: pd.DataFrame, rule: str) -> pd.DataFrame:
    if m1.empty:
        return m1
    g = m1.set_index("ts").resample(rule, label="left", closed="left")
    out = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(),
                        "close": g.close.last(), "volume": g.volume.sum()}).dropna()
    return out.reset_index()


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=max(2, n // 2)).mean()


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False, min_periods=max(2, n // 2)).mean()


def rsi(s: pd.Series, n: int = 14) -> pd.Series:
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(50.0)


def macd_hist(s: pd.Series) -> pd.Series:
    m = ema(s, 12) - ema(s, 26)
    return m - ema(m, 9)


def bollinger_pctb(s: pd.Series, n: int = 20, k: float = 2.0) -> pd.Series:
    mu, sd = s.rolling(n).mean(), s.rolling(n).std()
    return (s - (mu - k * sd)) / (2 * k * sd).replace(0, np.nan)


def vwap(df: pd.DataFrame) -> float:
    """Tick-volume weighted average price of the frame (session VWAP)."""
    tp = (df.high + df.low + df.close) / 3
    v = df.volume.replace(0, np.nan)
    return float((tp * v).sum() / v.sum()) if v.notna().any() else float("nan")


def realized_vol(s: pd.Series) -> float:
    r = np.log(s).diff().dropna()
    return float(r.std()) if len(r) > 2 else float("nan")
