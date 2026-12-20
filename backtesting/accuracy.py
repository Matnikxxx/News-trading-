"""Scorecards for out-of-sample predictions.

Counting rules (explicit):
  * correct/incorrect only for directional signals (BUY, SELL, SPIKE-UP, SPIKE-DOWN) on a BULL/BEAR candle.
  * DOJI candles are counted separately, never as correct or incorrect.
  * NO TRADE = skipped; reported with its own hypothetical accuracy (what the lean would have scored).
  * SPIKE accuracy: direction_ok = right direction; size_ok = right direction AND the candle really
    exceeded the instrument's spike threshold.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from money_management.risk_analysis import binomial_p_value
from prediction.calibration import brier, ece

DIRECTIONAL = ("BUY", "SELL", "SPIKE-UP", "SPIKE-DOWN")


def _acc(d: pd.DataFrame) -> float | None:
    d = d[d.correct.notna()]
    return round(float(d.correct.mean()), 4) if len(d) else None


def scorecard(df: pd.DataFrame) -> dict:
    d = df.copy()
    traded = d[d.signal.isin(DIRECTIONAL)]
    scored = traded[traded.correct.notna()]
    k, n = int(scored.correct.sum()), len(scored)
    skipped = d[d.signal == "NO TRADE"]
    lean_ok = np.where(skipped.p_bull >= 0.5, skipped.direction == "BULL", skipped.direction == "BEAR")
    lean_ok = lean_ok[skipped.direction.isin(["BULL", "BEAR"]).to_numpy()]
    out = {
        "events_evaluated": int(d.event_id.nunique()), "predictions": int(len(d)), "trades": int(len(traded)),
        "correct": k, "incorrect": n - k, "dojis": int((traded.direction == "DOJI").sum()),
        "missing_candles": int((~d.direction.isin(["BULL", "BEAR", "DOJI"])).sum()),
        "skipped": int(len(skipped)), "accuracy": round(k / n, 4) if n else None,
        "p_value_vs_coinflip": round(binomial_p_value(k, n), 4) if n else None,
        "skipped_lean_accuracy": round(float(lean_ok.mean()), 4) if len(lean_ok) else None,
        "avg_confidence": round(float(traded.confidence.mean()), 4) if len(traded) else None,
        "avg_actual_range": float(d["range"].mean()) if "range" in d and d["range"].notna().any() else None,
        "avg_predicted_range": float(d.expected_range.mean()) if d.expected_range.notna().any() else None,
    }
    for s in DIRECTIONAL:
        out[f"{s}_accuracy"] = _acc(traded[traded.signal == s])
        out[f"{s}_count"] = int((traded.signal == s).sum())
    sp = scored[scored.signal.str.startswith("SPIKE")]
    out["spike_size_accuracy"] = round(float(((sp.correct == 1) & (sp.y_spike == 1)).mean()), 4) if len(sp) else None
    bin_ = d[d.direction.isin(["BULL", "BEAR"])]
    if len(bin_):
        y = (bin_.direction == "BULL").astype(float)
        out["brier_all"] = round(brier(bin_.p_bull, y), 4)
        out["brier_coinflip"] = 0.25
    if n:
        out["ece_traded"] = round(ece(scored.confidence, scored.correct), 4)
    return out


def grouped(df: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = [{by: key, **scorecard(g)} for key, g in df.groupby(by)]
    return pd.DataFrame(rows)
