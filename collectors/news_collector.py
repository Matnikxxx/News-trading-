"""Global news collector (official / reliable RSS feeds), deduplicated, timestamped, UTC.

Each item keeps its source URL and publication time so a prediction can only use
items published BEFORE the prediction timestamp. Repeated coverage of the same
story is collapsed by a normalised-title fingerprint so it counts once.

Limitation (documented): no free archive gives 10 years of timestamped news, so
news features exist only from the date collection started. Backtests before that
date run with news features = missing, and the "news-only" model is reported as
untestable for those years instead of being faked.
"""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import pandas as pd

from collectors.http import Http, ProviderError
from config.settings import NEWS

FEEDS = {
    "fed_press": "https://www.federalreserve.gov/feeds/press_all.xml",
    "fed_speeches": "https://www.federalreserve.gov/feeds/speeches.xml",
    "bls_latest": "https://www.bls.gov/feed/bls_latest.rss",
}


def fingerprint(title: str) -> str:
    words = sorted(set(re.findall(r"[a-z]{4,}", title.lower())))
    return hashlib.sha1(" ".join(words).encode()).hexdigest()[:16]


def parse_rss(xml: bytes, source: str) -> list[dict]:
    root = ET.fromstring(xml)
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        pub = it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date")
        try:
            ts = pd.Timestamp(parsedate_to_datetime(pub)).tz_convert("UTC") if pub and "," in pub else pd.Timestamp(pub, tz="UTC")
        except (TypeError, ValueError):
            continue
        out.append({"published_utc": ts.isoformat(), "source": source, "title": title,
                    "url": (it.findtext("link") or "").strip(), "fingerprint": fingerprint(title)})
    return out


def update() -> pd.DataFrame:
    http, rows = Http(min_interval=1.0), []
    for name, url in FEEDS.items():
        try:
            rows += parse_rss(http.get(url), name)
        except (ProviderError, ET.ParseError) as e:
            print(f"[news] {name} failed: {e}")
    path = NEWS / "news.csv"
    old = pd.read_csv(path) if path.exists() else pd.DataFrame()
    df = pd.concat([old, pd.DataFrame(rows)], ignore_index=True)
    if df.empty:
        return df
    df = df.sort_values("published_utc").drop_duplicates("fingerprint", keep="first")
    NEWS.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df


def load(before: pd.Timestamp | None = None) -> pd.DataFrame:
    p = NEWS / "news.csv"
    if not p.exists():
        return pd.DataFrame(columns=["published_utc", "source", "title", "url", "fingerprint"])
    df = pd.read_csv(p)
    df["published_utc"] = pd.to_datetime(df["published_utc"], utc=True)
    return df[df.published_utc < before] if before is not None else df
