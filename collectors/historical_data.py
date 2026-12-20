"""Build the historical research dataset: for every NFP/CPI/PPI release x instrument,
reconstruct the real first-minute candle, the 1-second price path and pre-release
technical features. Resumable: finished pairs are appended to a JSONL log and skipped.

Outputs
  data/processed/event_rows.jsonl   one JSON per (event_id, instrument)  [resume log]
  data/processed/candles.csv        first-minute candles + technical features
  data/processed/paths/<INST>/<event_id>.npy  1s path (gitignored, Actions cache)
"""
from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd

from analysis.price_action import technical_features
from backtesting.event_reconstruction import reconstruct
from collectors.economic_calendar import load_events
from collectors.http import ProviderError
from config.settings import EVENTS, INSTRUMENTS, PROCESSED

LOG = PROCESSED / "event_rows.jsonl"
LIVE_CUTOFF_MIN = 30  # Dukascopy hour files appear ~1 min after the hour: a :30 release sees data to :00
PATHS = PROCESSED / "paths"
_lock = threading.Lock()


def done_keys() -> set[tuple[str, str]]:
    if not LOG.exists():
        return set()
    out = set()
    for line in LOG.read_text().splitlines():
        try:
            r = json.loads(line)
            out.add((r["event_id"], r["instrument"]))
        except (json.JSONDecodeError, KeyError):
            continue  # a line cut by an interrupted run is simply redone
    return out


def process(ev: pd.Series, inst: str) -> dict:
    T = ev.release_utc
    row = {"event_id": ev.event_id, "event": ev.event, "instrument": inst, "release_utc": T.isoformat()}
    try:
        rec, path, m1, h1 = reconstruct(inst, T)
    except ProviderError as e:
        row.update(status="provider_error", error=str(e)[:200])
        return row
    row.update(rec)
    if rec.get("status") != "missing":
        p = PATHS / inst / f"{ev.event_id}.npy"
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, path)
    row.update(technical_features(m1, h1, T))
    # live-executable variant: only bars a scheduled job could have seen (data cut LIVE_CUTOFF_MIN before T)
    cut = T - pd.Timedelta(minutes=LIVE_CUTOFF_MIN)
    row["live"] = technical_features(m1[m1.ts + pd.Timedelta(minutes=1) <= cut], h1[h1.ts + pd.Timedelta(hours=1) <= cut], T)
    row["live"] = {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in row["live"].items()}
    return {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in row.items()}


def build(instruments: list[str] | None = None, workers: int = 6, limit: int | None = None,
          since: str | None = None) -> pd.DataFrame:
    events = load_events()
    if since:
        events = events[events.release_utc >= pd.Timestamp(since, tz="UTC")]
    insts = instruments or list(INSTRUMENTS)
    done = done_keys()
    todo = [(ev, i) for _, ev in events.iterrows() for i in insts
            if i in EVENTS[ev.event]["instruments"] and (ev.event_id, i) not in done
            and ev.release_utc < pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=2)]
    if limit:
        todo = todo[:limit]
    print(f"[dataset] {len(todo)} event x instrument pairs to build ({len(done)} already done)")
    PROCESSED.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(process, ev, i): (ev.event_id, i) for ev, i in todo}
        for n, fut in enumerate(as_completed(futs), 1):
            try:
                row = fut.result()
            except Exception as e:  # keep going; record failure instead of crashing a long run
                eid, i = futs[fut]
                row = {"event_id": eid, "instrument": i, "status": "error", "error": repr(e)[:200]}
            if row.get("status") in ("provider_error", "error"):
                print(f"[dataset] FAIL {row['event_id']} {row['instrument']}: {row.get('error')}")
                continue  # not logged => retried next run
            with _lock, open(LOG, "a") as f:
                f.write(json.dumps(row) + "\n")
            if n % 50 == 0:
                print(f"[dataset] {n}/{len(todo)}")
    return consolidate()


def consolidate() -> pd.DataFrame:
    if not LOG.exists():
        return pd.DataFrame()
    rows = [json.loads(x) for x in LOG.read_text().splitlines() if x.strip().startswith("{")]
    df = pd.DataFrame(rows).drop_duplicates(["event_id", "instrument"], keep="last")
    df = df.sort_values(["release_utc", "instrument"]).reset_index(drop=True)
    live = df.pop("live") if "live" in df else pd.Series([{}] * len(df))
    df.to_csv(PROCESSED / "candles.csv", index=False)
    tech = [c for c in df.columns if c.startswith(("pa_", "vol_", "ta_", "ms_", "liq_", "ict_"))]
    lv = df.drop(columns=tech).join(pd.DataFrame([x if isinstance(x, dict) else {} for x in live], index=df.index))
    lv.to_csv(PROCESSED / "candles_live.csv", index=False)
    return df


def load_path(inst: str, event_id: str) -> np.ndarray | None:
    p = PATHS / inst / f"{event_id}.npy"
    return np.load(p) if p.exists() else None
