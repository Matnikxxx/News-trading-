"""Review one evaluated prediction: compare predicted vs actual candle and flag likely error sources."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _n(row, c):
    v = pd.to_numeric(row.get(c), errors="coerce")
    return float(v) if v is not None and np.isfinite(v) else 0.0


def review_row(row: pd.Series) -> dict:
    up = row.signal in ("BUY", "SPIKE-UP")
    s = 1 if up else -1
    out = {
        "flag_momentum_contradiction": int(np.sign(_n(row, "pa_ret_15m")) == -s and abs(_n(row, "pa_ret_15m")) > 0.5),
        "flag_structure_contradiction": int(_n(row, "ms_trend_1h") == -s),
        "flag_overconfident": int(_n(row, "confidence") >= 0.6),
        "flag_sweep_against": int(np.sign(_n(row, "liq_sweep_net")) == -s),
        "flag_high_disagreement": int(_n(row, "model_disagreement") > 0.08),
        "flag_compressed_vol": int(0 < _n(row, "vol_compression") < 0.6),
        "flag_extended_pre_move": int(abs(_n(row, "pa_ret_60m")) > 3),
    }
    exp_r, act_r = _n(row, "expected_range"), _n(row, "range")
    out["range_error_ratio"] = round(act_r / exp_r, 3) if exp_r > 0 else None
    return out


def review_live(pred: dict, candle: dict) -> dict:
    """Post-event review of a live/paper prediction record (dict form)."""
    d = candle.get("direction")
    sig = pred["signal"]
    correct = None if sig == "NO TRADE" or d not in ("BULL", "BEAR") else (sig in ("BUY", "SPIKE-UP")) == (d == "BULL")
    return {"prediction_id": pred["prediction_id"], "signal": sig, "actual_direction": d, "correct": correct,
            "confidence": pred["confidence"], "expected_range": pred.get("expected_range"), "actual_range": candle.get("range"),
            "lesson": None if correct in (True, None) else
            "Wrong direction: logged for pattern analysis; single losses never change production rules."}
