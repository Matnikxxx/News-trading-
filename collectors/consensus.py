"""Market consensus forecasts.

No free source provides 10 years of historical consensus. This module ARCHIVES the
public ForexFactory weekly calendar feed going forward (run weekly by GitHub Actions),
so consensus becomes available for every future NFP/CPI/PPI. A manual CSV
(data/economic/consensus_manual.csv: event_id,forecast,source) can add verified history.
Historical rows without a recorded consensus stay NaN: never estimated.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from collectors.http import Http
from config.settings import ECON

FEEDS = ["https://nfs.faireconomy.media/ff_calendar_thisweek.json"]
# feed title -> (our event, field). Supporting rows are kept for research only.
TITLES = {
    "Non-Farm Employment Change": ("NFP", "headline"), "CPI m/m": ("CPI", "headline"),
    "Core CPI m/m": ("CPI", "core"), "PPI m/m": ("PPI", "headline"), "Core PPI m/m": ("PPI", "core"),
    "ADP Non-Farm Employment Change": ("NFP", "support_adp"), "Unemployment Claims": ("NFP", "support_claims"),
    "Unemployment Rate": ("NFP", "support_unrate"), "Average Hourly Earnings m/m": ("NFP", "support_ahe"),
}


def parse_value(s: str | None) -> float | None:
    """'175K' -> 175.0 (thousands), '0.3%' -> 0.3, '' -> None."""
    if not s:
        return None
    m = re.match(r"\s*(-?[0-9.]+)\s*([KMB%]?)", s)
    if not m:
        return None
    v, unit = float(m.group(1)), m.group(2)
    return v * 1000 if unit == "M" else v


def parse_feed(items: list[dict]) -> pd.DataFrame:
    rows = []
    for it in items:
        if it.get("country") != "USD" or it.get("title") not in TITLES:
            continue
        ev, field = TITLES[it["title"]]
        ts = pd.Timestamp(it["date"]).tz_convert("UTC")
        rows.append({"event": ev, "field": field, "title": it["title"], "release_utc": ts.isoformat(),
                     # only headline rows carry the prediction-event id; supporting rows are research context
                     "event_id": f"{ev if field == 'headline' else field}_{pd.Timestamp(it['date']).strftime('%Y-%m-%d')}",
                     "forecast": parse_value(it.get("forecast")), "previous": parse_value(it.get("previous")),
                     "impact": it.get("impact"), "source": "forexfactory_weekly_feed",
                     "retrieved_utc": pd.Timestamp.now(tz="UTC").isoformat()})
    return pd.DataFrame(rows)


def update() -> pd.DataFrame:
    http = Http(min_interval=1.0)
    new = pd.concat([parse_feed(json.loads(http.get(u))) for u in FEEDS], ignore_index=True)
    path = ECON / "consensus.csv"
    old = pd.read_csv(path) if path.exists() else pd.DataFrame()
    # keep the latest pre-release snapshot per row; never overwrite once the release time has passed
    allr = pd.concat([old, new], ignore_index=True)
    if allr.empty:
        return allr
    allr["_pre"] = pd.to_datetime(allr["retrieved_utc"], utc=True) < pd.to_datetime(allr["release_utc"], utc=True)
    allr = allr.sort_values(["_pre", "retrieved_utc"]).drop_duplicates(["event_id", "field"], keep="last")
    allr.drop(columns="_pre").sort_values("release_utc").to_csv(path, index=False)
    return allr


def load() -> pd.DataFrame:
    """event_id -> headline consensus forecast (only snapshots taken BEFORE release)."""
    frames = []
    p = ECON / "consensus.csv"
    if p.exists():
        c = pd.read_csv(p)
        c = c[(c.field == "headline") & (pd.to_datetime(c.retrieved_utc, utc=True) < pd.to_datetime(c.release_utc, utc=True))]
        frames.append(c[["event_id", "forecast"]])
    m = ECON / "consensus_manual.csv"
    if m.exists():
        frames.append(pd.read_csv(m)[["event_id", "forecast"]])
    if not frames:
        return pd.DataFrame(columns=["event_id", "forecast"])
    return pd.concat(frames).dropna().drop_duplicates("event_id", keep="last")
