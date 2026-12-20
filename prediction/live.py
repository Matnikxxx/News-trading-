"""Generate and store predictions for upcoming NFP / CPI / PPI releases.

Immutability
  * Records are appended to data/predictions/live_predictions.jsonl, never rewritten.
  * Each record carries sha256(previous_hash + record) -> any later edit breaks the chain (verify()).
  * A prediction is refused if the release time has already passed; one record per event x instrument.
  * The GitHub workflow commits the file before the release, so git history timestamps it independently.
Data: Dukascopy hour files are published shortly after each hour ends, so live features use bars up
to LIVE_CUTOFF_MIN before the release - exactly the 'live' backtest variant the production model is trained on.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from analysis.price_action import technical_features
from collectors import market_data as md
from collectors.economic_calendar import load_events, load_schedule
from collectors.historical_data import LIVE_CUTOFF_MIN
from config.settings import ALLOWED_EVENTS, ECON, EVENTS, PREDICTIONS, PROCESSED
from intelligence.economic_analysis import fundamental_features, load_support
from intelligence.global_news import headlines_before, news_features
from learning import model_registry
from prediction import explain
from prediction.feature_engineering import build_matrix

LIVE = PREDICTIONS / "live_predictions.jsonl"


def records() -> list[dict]:
    return [json.loads(x) for x in LIVE.read_text().splitlines() if x.strip()] if LIVE.exists() else []


def _hash(prev: str, rec: dict) -> str:
    body = json.dumps({k: v for k, v in rec.items() if k != "hash"}, sort_keys=True, default=str)
    return hashlib.sha256((prev + body).encode()).hexdigest()


def append(rec: dict) -> dict:
    recs = records()
    rec["prev_hash"] = recs[-1]["hash"] if recs else ""
    rec["hash"] = _hash(rec["prev_hash"], rec)
    PREDICTIONS.mkdir(parents=True, exist_ok=True)
    with open(LIVE, "a") as f:
        f.write(json.dumps(rec, default=str) + "\n")
    return rec


def verify() -> bool:
    prev = ""
    for r in records():
        if r["prev_hash"] != prev or _hash(prev, r) != r["hash"]:
            return False
        prev = r["hash"]
    return True


def upcoming(days: int = 14, now: datetime | None = None) -> pd.DataFrame:
    """Scheduled releases (BLS/FRED schedule, else this week's consensus feed). Scope-guarded."""
    now = pd.Timestamp(now or datetime.now(timezone.utc))
    s = load_schedule()
    cons = ECON / "consensus.csv"
    if cons.exists():
        c = pd.read_csv(cons)
        c = c[c.field == "headline"][["event", "event_id", "release_utc"]]
        c["release_utc"] = pd.to_datetime(c.release_utc, utc=True)
        s = pd.concat([s, c], ignore_index=True)
    if s.empty:
        return s
    s = s[s.event.isin(ALLOWED_EVENTS)].drop_duplicates("event_id")
    return s[(s.release_utc > now) & (s.release_utc <= now + pd.Timedelta(days=days))].sort_values("release_utc")


def live_bars(inst: str, T: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Minute bars available LIVE_CUTOFF_MIN before T: previous days from daily files, today from tick hours."""
    cut = T - pd.Timedelta(minutes=LIVE_CUTOFF_MIN)
    day0 = cut.floor("D")
    prev = md.minute_candles_range(inst, (cut - pd.Timedelta(hours=30)).to_pydatetime(), day0.to_pydatetime())
    frames, h = [prev], day0
    while h + pd.Timedelta(hours=1) <= cut:
        t = md.ticks_hour(inst, h.to_pydatetime())
        if len(t):
            g = t.set_index("ts").bid.resample("1min")
            bars = pd.DataFrame({"open": g.first(), "high": g.max(), "low": g.min(), "close": g.last(),
                                 "volume": t.set_index("ts").bidv.resample("1min").sum()}).dropna().reset_index()
            frames.append(bars)
        h += pd.Timedelta(hours=1)
    m1 = pd.concat([f for f in frames if len(f)], ignore_index=True) if any(len(f) for f in frames) else prev
    m1 = m1[m1.ts + pd.Timedelta(minutes=1) <= cut]
    h1 = md.hour_candles_range(inst, (T - timedelta(days=15)).to_pydatetime(), T.to_pydatetime())
    h1 = h1[h1.ts + pd.Timedelta(hours=1) <= cut]
    return m1.reset_index(drop=True), h1.reset_index(drop=True)


def predict_event(ev: pd.Series, now: datetime | None = None) -> list[dict]:
    now = pd.Timestamp(now or datetime.now(timezone.utc))
    T = pd.Timestamp(ev.release_utc)
    if now >= T:
        raise RuntimeError(f"{ev.event_id}: release time passed; predictions must be made before the release")
    vid, predictor = model_registry.load_predictor()
    if predictor is None:
        raise RuntimeError("no production model: run `python main.py train`")
    have = {(r["event_id"], r["instrument"]) for r in records()}
    events = load_events()
    support = load_support()
    from collectors import consensus
    cons = consensus.load()
    fund = fundamental_features(ev, events, support, cons)
    news = news_features(T)
    hist = pd.read_csv(PROCESSED / "candles_live.csv")
    out = []
    for inst in EVENTS[ev.event]["instruments"]:
        if (ev.event_id, inst) in have:
            continue
        m1, h1 = live_bars(inst, T)
        row = {"event_id": ev.event_id, "event": ev.event, "instrument": inst, "release_utc": T.isoformat(),
               "status": "pending", "pre_price": float(m1.close.iloc[-1]) if len(m1) else np.nan,
               **technical_features(m1, h1, T)}
        cand = pd.concat([hist[hist.instrument == inst], pd.DataFrame([row])], ignore_index=True)
        mat = build_matrix(cand, pd.DataFrame([{"event_id": ev.event_id, **fund}]), pd.DataFrame([{"event_id": ev.event_id, **news}]))
        x = mat[mat.event_id == ev.event_id]
        p = predictor.predict(x).iloc[0]
        xr = x.iloc[0]
        risks, inval = explain.risks_and_invalidation(xr, p)
        rec = {"prediction_id": f"{ev.event_id}:{inst}", "event_id": ev.event_id, "event": ev.event, "instrument": inst,
               "release_utc": T.isoformat(), "created_utc": now.isoformat(), "model_version": vid,
               "data_cutoff_utc": (T - pd.Timedelta(minutes=LIVE_CUTOFF_MIN)).isoformat(),
               "signal": p.signal, "confidence": round(float(p.confidence), 4), "p_bull": round(float(p.p_bull), 4),
               "p_bear": round(float(p.p_bear), 4), "p_spike": None if not np.isfinite(p.p_spike) else round(float(p.p_spike), 4),
               "p_doji": round(float(p.p_doji), 4), "expected_range": _f(p.expected_range), "expected_body": _f(p.expected_body),
               "expected_volatility_atr5": _f(xr.get("vol_atr5_rel_price")), "pre_price": _f(row["pre_price"]),
               "technical_levels": explain.technical_levels(xr), "fundamental": explain.fundamental_text(xr),
               "news": headlines_before(T), "top_features": predictor.contributions(x),
               "similar_events": explain.similar_events(xr, build_matrix(hist[hist.instrument == inst])),
               "risks": risks, "invalidation": inval}
        out.append(append(rec))
    return out


def _f(v):
    try:
        v = float(v)
        return round(v, 6) if np.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def run(window_minutes: int = 45, now: datetime | None = None) -> list[dict]:
    """Predict every allowed release starting within the next `window_minutes` (cron-friendly)."""
    now = pd.Timestamp(now or datetime.now(timezone.utc))
    ups = upcoming(days=1, now=now)
    ups = ups[ups.release_utc <= now + pd.Timedelta(minutes=window_minutes)]
    out = []
    for _, ev in ups.iterrows():
        out += predict_event(ev, now)
    return out
