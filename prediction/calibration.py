"""Probability calibration and its measurement.

Confidence shown to the user = calibrated probability of the predicted direction.
Calibration maps are fitted on a validation slice that is chronologically AFTER the
model's training slice and BEFORE the test period, never on test outcomes.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression


class Calibrator:
    """Platt scaling (robust with few samples); isotonic when >= 300 validation rows."""

    def fit(self, p: np.ndarray, y: np.ndarray):
        p, y = np.asarray(p, float), np.asarray(y, float)
        self.kind = "identity"
        if len(p) >= 300 and len(np.unique(y)) == 2:
            self.kind, self.m = "isotonic", IsotonicRegression(out_of_bounds="clip", y_min=0.02, y_max=0.98).fit(p, y)
        elif len(p) >= 40 and len(np.unique(y)) == 2:
            self.kind, self.m = "platt", LogisticRegression().fit(_logit(p).reshape(-1, 1), y)
        return self

    def transform(self, p: np.ndarray) -> np.ndarray:
        p = np.asarray(p, float)
        if self.kind == "isotonic":
            return self.m.predict(p)
        if self.kind == "platt":
            return self.m.predict_proba(_logit(p).reshape(-1, 1))[:, 1]
        return p


def _logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def brier(p, y) -> float:
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2)) if len(p) else float("nan")


def log_loss(p, y) -> float:
    p, y = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6), np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))) if len(p) else float("nan")


def reliability(conf, correct, bins=(0.5, 0.55, 0.6, 0.65, 0.7, 0.8, 1.0001)) -> pd.DataFrame:
    """Reliability table for directional confidence: stated confidence vs observed hit rate."""
    d = pd.DataFrame({"conf": conf, "ok": correct}).dropna()
    d["bin"] = pd.cut(d.conf, bins, right=False)
    t = d.groupby("bin", observed=True).agg(n=("ok", "size"), mean_conf=("conf", "mean"), hit_rate=("ok", "mean"))
    return t.reset_index().assign(bin=lambda x: x.bin.astype(str))


def ece(conf, correct) -> float:
    t = reliability(conf, correct)
    return float((t.n * (t.mean_conf - t.hit_rate).abs()).sum() / t.n.sum()) if len(t) else float("nan")
