"""Global news features and lexicon sentiment, strictly from items published before T.

Each story is counted once (deduplicated by fingerprint in the collector). The lexicon
maps headline terms to risk themes; scores are per theme counts in the last 24h / 7d.
Without archived news for a period, features are NaN (not zero), so models can tell
"no news collected" apart from "quiet news flow".
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from collectors import news_collector

THEMES = {
    "geopolitics": r"\b(war|invasion|missile|conflict|attack|military|sanction\w*|ceasefire)\b",
    "trade": r"\b(tariff\w*|trade war|export ban|import dut\w*|trade deal)\b",
    "banking": r"\b(bank failure|bank run|liquidity facility|bailout|banking stress|emergency lending)\b",
    "energy": r"\b(oil|opec|crude|natural gas|energy price\w*)\b",
    "fed_hawkish": r"\b(rate hike|tighten\w*|inflation remains elevated|restrictive)\b",
    "fed_dovish": r"\b(rate cut|easing|accommodat\w*|lower rates)\b",
}


def theme_scores(titles: list[str]) -> dict:
    t = " | ".join(x.lower() for x in titles)
    return {k: len(re.findall(p, t)) for k, p in THEMES.items()}


def news_features(T: pd.Timestamp, news: pd.DataFrame | None = None) -> dict:
    news = news_collector.load() if news is None else news
    if news.empty or news.published_utc.min() > T - pd.Timedelta(days=7):
        return {f"news_{k}_{w}": np.nan for k in THEMES for w in ("24h", "7d")} | {"news_count_24h": np.nan}
    before = news[news.published_utc < T]
    f = {"news_count_24h": int((before.published_utc >= T - pd.Timedelta(hours=24)).sum())}
    for w, td in (("24h", pd.Timedelta(hours=24)), ("7d", pd.Timedelta(days=7))):
        win = before[before.published_utc >= T - td]
        for k, v in theme_scores(win.title.fillna("").tolist()).items():
            f[f"news_{k}_{w}"] = v
    f["news_fed_tone_7d"] = f["news_fed_hawkish_7d"] - f["news_fed_dovish_7d"]
    return f


def headlines_before(T: pd.Timestamp, hours: int = 48, limit: int = 15) -> list[dict]:
    news = news_collector.load()
    if news.empty:
        return []
    w = news[(news.published_utc < T) & (news.published_utc >= T - pd.Timedelta(hours=hours))]
    return w.sort_values("published_utc", ascending=False).head(limit)[["published_utc", "source", "title", "url"]] \
        .assign(published_utc=lambda d: d.published_utc.astype(str)).to_dict("records")
