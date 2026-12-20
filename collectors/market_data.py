"""Dukascopy public datafeed: real historical bid/ask ticks and bid candles (UTC).

URL layout (month is ZERO-based in the path):
  ticks:   /datafeed/{SYM}/{YYYY}/{MM-1}/{DD}/{HH}h_ticks.bi5   record >IIIff  (ms, ask, bid, ask_vol, bid_vol)
  minute:  /datafeed/{SYM}/{YYYY}/{MM-1}/{DD}/BID_candles_min_1.bi5  record >IIIIIf (sec, open, close, low, high, vol)
  hour:    /datafeed/{SYM}/{YYYY}/{MM-1}/BID_candles_hour_1.bi5     (sec from month start)
Files are LZMA-compressed. An empty body means "no data for that period" (weekend/holiday).
Never fabricates: missing data returns an empty frame and is reported by the caller.
"""
from __future__ import annotations

import lzma
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from collectors.http import Http, ProviderError, cached_get
from config.settings import INSTRUMENTS

BASE = "https://datafeed.dukascopy.com/datafeed"
_http: Http | None = None


def http() -> Http:
    global _http
    if _http is None:
        _http = Http(min_interval=0.35, retries=8, user_agent="Mozilla/5.0 (research datafeed client)")
    return _http


def _decode(raw: bytes | None, dtype: np.dtype) -> np.ndarray:
    if not raw:
        return np.zeros(0, dtype=dtype)
    data = lzma.decompress(raw)
    return np.frombuffer(data[: len(data) // dtype.itemsize * dtype.itemsize], dtype=dtype)


TICK_DT = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"), ("askv", ">f4"), ("bidv", ">f4")])
CANDLE_DT = np.dtype([("sec", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")])


def _empty(cols: list[str]) -> pd.DataFrame:
    # Typed empty frame: an object-dtype ts column breaks Timestamp comparisons downstream.
    df = pd.DataFrame({c: pd.Series(dtype=float) for c in cols})
    df["ts"] = pd.Series(dtype="datetime64[ns, UTC]")
    return df[cols]


def _check_sane(inst: str, values: np.ndarray) -> None:
    lo, hi = INSTRUMENTS[inst]["sane"]
    if len(values) and not (lo <= float(np.median(values)) <= hi):
        raise ProviderError(f"{inst}: median price {np.median(values)} outside sane range {lo}-{hi}; scale/code wrong?")


def ticks_hour(inst: str, hour_utc: datetime) -> pd.DataFrame:
    """All ticks in one UTC hour. Columns: ts (UTC), bid, ask, bidv, askv."""
    spec = INSTRUMENTS[inst]
    h = hour_utc.replace(minute=0, second=0, microsecond=0)
    url = f"{BASE}/{spec['dukascopy']}/{h.year}/{h.month - 1:02d}/{h.day:02d}/{h.hour:02d}h_ticks.bi5"
    arr = _decode(cached_get(http(), url, "dukascopy", allow_404=True), TICK_DT)
    if not len(arr):
        return _empty(["ts", "bid", "ask", "bidv", "askv"])
    sc = spec["scale"]
    df = pd.DataFrame({
        "ts": pd.Timestamp(h).tz_convert("UTC") + pd.to_timedelta(arr["ms"].astype(np.int64), unit="ms"),
        "bid": arr["bid"] / sc, "ask": arr["ask"] / sc,
        "bidv": arr["bidv"].astype(float), "askv": arr["askv"].astype(float),
    })
    _check_sane(inst, df["bid"].to_numpy())
    return df


def _candles(inst: str, url: str, start: datetime) -> pd.DataFrame:
    arr = _decode(cached_get(http(), url, "dukascopy", allow_404=True), CANDLE_DT)
    cols = ["ts", "open", "high", "low", "close", "volume"]
    if not len(arr):
        return _empty(cols)
    sc = INSTRUMENTS[inst]["scale"]
    df = pd.DataFrame({
        "ts": pd.Timestamp(start).tz_convert("UTC") + pd.to_timedelta(arr["sec"].astype(np.int64), unit="s"),
        "open": arr["o"] / sc, "high": arr["h"] / sc, "low": arr["l"] / sc, "close": arr["c"] / sc,
        "volume": arr["v"].astype(float),
    })
    # Dukascopy emits flat zero-volume candles for closed-market minutes; drop them.
    df = df[df["volume"] > 0].reset_index(drop=True)
    _check_sane(inst, df["close"].to_numpy())
    return df[cols]


def minute_candles_day(inst: str, day: datetime) -> pd.DataFrame:
    d = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    url = f"{BASE}/{INSTRUMENTS[inst]['dukascopy']}/{d.year}/{d.month - 1:02d}/{d.day:02d}/BID_candles_min_1.bi5"
    return _candles(inst, url, d)


def hour_candles_month(inst: str, year: int, month: int) -> pd.DataFrame:
    d = datetime(year, month, 1, tzinfo=timezone.utc)
    url = f"{BASE}/{INSTRUMENTS[inst]['dukascopy']}/{year}/{month - 1:02d}/BID_candles_hour_1.bi5"
    return _candles(inst, url, d)


def minute_candles_range(inst: str, start: datetime, end: datetime) -> pd.DataFrame:
    """Minute candles with start <= ts < end (UTC), stitched from daily files."""
    frames, d = [], datetime(start.year, start.month, start.day, tzinfo=timezone.utc)
    while d < end:
        if d.weekday() != 5:  # Saturday: FX/CFD markets closed, file is always empty
            frames.append(minute_candles_day(inst, d))
        d += timedelta(days=1)
    frames = [f for f in frames if len(f)]
    if not frames:
        return _empty(["ts", "open", "high", "low", "close", "volume"])
    df = pd.concat(frames, ignore_index=True)
    return df[(df.ts >= pd.Timestamp(start)) & (df.ts < pd.Timestamp(end))].reset_index(drop=True)


def hour_candles_range(inst: str, start: datetime, end: datetime) -> pd.DataFrame:
    frames, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        frames.append(hour_candles_month(inst, y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    frames = [f for f in frames if len(f)]
    if not frames:
        return _empty(["ts", "open", "high", "low", "close", "volume"])
    df = pd.concat(frames, ignore_index=True)
    return df[(df.ts >= pd.Timestamp(start)) & (df.ts < pd.Timestamp(end))].reset_index(drop=True)
