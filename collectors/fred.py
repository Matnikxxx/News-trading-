"""FRED / ALFRED (St. Louis Fed) provider. Needs a free key in env FRED_API_KEY.

Used for:
  * release calendar fallback (ALFRED vintages => exact release DATE of every first print)
  * first-print headline values (no later revisions => no look-ahead)
  * supporting research series (claims, ADP, oil, yields, USD, VIX) with publication lags
"""
from __future__ import annotations

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from collectors.http import Http, ProviderError, cached_get
from config.settings import FRED_API_KEY

API = "https://api.stlouisfed.org/fred"
ET = ZoneInfo("America/New_York")
_http: Http | None = None

# headline series per event: (series_id, transform)
HEADLINE = {"NFP": ("PAYEMS", "diff"), "CPI": ("CPIAUCSL", "pct"), "PPI": ("PPIFIS", "pct")}
CORE = {"CPI": "CPILFESL", "PPI": "PPIFES"}


def http() -> Http:
    global _http
    if _http is None:
        _http = Http(min_interval=0.6)
    return _http


def _api(path: str, **params) -> dict:
    if not FRED_API_KEY:
        raise ProviderError("FRED_API_KEY not set (free key: https://fred.stlouisfed.org/docs/api/api_key.html)")
    params.update(api_key=FRED_API_KEY, file_type="json")
    raw = cached_get(http(), f"{API}/{path}", "fred", params=params, refresh=True)
    return json.loads(raw)


def vintages(series: str, start: str) -> pd.DataFrame:
    """Every (realtime_start, date, value) since `start`: the full revision history."""
    rows, offset = [], 0
    while True:
        j = _api("series/observations", series_id=series, observation_start=start,
                 realtime_start="1776-07-04", realtime_end="9999-12-31", limit=100000, offset=offset)
        obs = j.get("observations", [])
        rows += obs
        if len(obs) < 100000:
            break
        offset += 100000
    df = pd.DataFrame(rows)
    df = df[df["value"] != "."]
    df["value"] = df["value"].astype(float)
    df["date"] = pd.to_datetime(df["date"])
    df["realtime_start"] = pd.to_datetime(df["realtime_start"])
    df["realtime_end"] = pd.to_datetime(df["realtime_end"].replace("9999-12-31", "2262-01-01"))
    return df


def as_of(v: pd.DataFrame, when: pd.Timestamp) -> pd.Series:
    """Series values exactly as published on date `when` (vintage view)."""
    m = (v.realtime_start <= when) & (v.realtime_end >= when)
    return v[m].set_index("date")["value"].sort_index()


def first_prints(event: str, start: str) -> pd.DataFrame:
    """One row per release: release date (= first appearance of a new month) + first-print headline."""
    sid, how = HEADLINE[event]
    v = vintages(sid, (pd.Timestamp(start) - pd.DateOffset(months=3)).strftime("%Y-%m-%d"))
    first_seen = v.groupby("date")["realtime_start"].min()
    rows = []
    for ref, rel in first_seen.items():
        if rel < pd.Timestamp(start):
            continue
        s = as_of(v, rel)
        prev = ref - pd.DateOffset(months=1)
        if prev not in s.index or ref not in s.index:
            continue
        val = s[ref] - s[prev] if how == "diff" else round((s[ref] / s[prev] - 1) * 100, 1)
        ts = datetime(rel.year, rel.month, rel.day, 8, 30, tzinfo=ET)  # BLS standard release time
        rows.append({"event": event, "release_et": ts.isoformat(),
                     "release_utc": ts.astimezone(ZoneInfo("UTC")).isoformat(),
                     "reference_period": ref.strftime("%Y-%m"), "actual": round(float(val), 1),
                     "time_source": "bls_standard_0830", "source_url": f"ALFRED:{sid}"})
    return pd.DataFrame(rows)


def series_first_release(series: str, start: str) -> pd.DataFrame:
    """Supporting series as first published: columns date, value, available (date it became public)."""
    v = vintages(series, start)
    first = v.sort_values("realtime_start").groupby("date").first().reset_index()
    return first.rename(columns={"realtime_start": "available"})[["date", "value", "available"]]
