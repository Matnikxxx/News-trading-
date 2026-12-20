"""Turn model outputs into BUY / SELL / SPIKE-UP / SPIKE-DOWN / NO TRADE signals.

Predictor = direction model + calibrator + spike model + range estimator, fitted on a
chronological train slice with calibration on the following validation slice.

Signal rules (no forced trades):
  conf = calibrated P(predicted direction)
  conf <  min_conf                    -> NO TRADE (still recorded, with probabilities)
  missing pre-release data            -> NO TRADE
  direction up   and P(spike) >= spike_cut -> SPIKE-UP   else BUY
  direction down and P(spike) >= spike_cut -> SPIKE-DOWN else SELL
min_conf is chosen on the validation slice only (highest validation hit rate with >= 25% coverage).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from prediction import models
from prediction.calibration import Calibrator
from prediction.feature_engineering import feature_columns

SPIKE_CUT = 0.5
CONF_GRID = (0.50, 0.52, 0.54, 0.56, 0.58, 0.60, 0.62, 0.65)


class Predictor:
    def __init__(self, model_name: str = "logreg"):
        self.name = model_name

    def fit(self, train: pd.DataFrame, valid: pd.DataFrame):
        groups = models.MODELS[self.name][1]
        self.cols = feature_columns(pd.concat([train, valid]), groups)
        tr, va = train[train.y_dir.notna()], valid[valid.y_dir.notna()]
        self.model = models.make(self.name).fit(self._X(tr), tr.y_dir.to_numpy())
        raw_va = self.model.predict_proba(self._X(va))[:, 1] if len(va) else np.array([])
        self.cal = Calibrator().fit(raw_va, va.y_dir.to_numpy())
        # threshold chosen on out-of-sample validation probabilities (before the refit below)
        self.min_conf = self._choose_conf(self.cal.transform(raw_va), va.y_dir.to_numpy()) if len(va) else 0.55
        # refit on train+valid so the final model sees the most recent data; calibration map is kept
        both = pd.concat([tr, va])
        self.model = models.make(self.name).fit(self._X(both), both.y_dir.to_numpy())
        sf, sg = models.SPIKE_MODEL
        self.spike_cols = feature_columns(both, sg)
        sp = both[both.y_spike.notna()]
        self.spike = sf().fit(sp[self.spike_cols].apply(pd.to_numeric, errors="coerce"), sp.y_spike) if sp.y_spike.nunique() == 2 else None
        # range estimator: median of (range / pre-release ATR scale) per instrument x event
        scale = _scale(both)
        both = both.assign(_rr=both["range"] / scale, _br=both["abs_body"] / scale)
        self.range_k = both.groupby(["instrument", "event"])[["_rr", "_br"]].median()
        self.doji_rate = both.groupby("instrument").direction.apply(lambda s: (s == "DOJI").mean()).to_dict()
        self.train_end = both.release_utc.max()
        return self

    def _X(self, df):
        X = df.reindex(columns=self.cols).apply(pd.to_numeric, errors="coerce")
        return X

    @staticmethod
    def _choose_conf(p, y) -> float:
        conf = np.maximum(p, 1 - p)
        ok = (p >= 0.5) == (y == 1)
        best, best_hit = 0.55, -1.0
        for c in CONF_GRID:
            m = conf >= c
            if m.mean() >= 0.25 and m.sum() >= 15:
                hit = ok[m].mean()
                if hit > best_hit + 1e-9:
                    best, best_hit = c, hit
        return best

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        raw = self.model.predict_proba(self._X(df))[:, 1]
        p_up = np.clip(self.cal.transform(raw), 0.01, 0.99)
        p_spike = (self.spike.predict_proba(df.reindex(columns=self.spike_cols).apply(pd.to_numeric, errors="coerce"))[:, 1]
                   if self.spike is not None else np.full(len(df), np.nan))
        p_doji = df.instrument.map(self.doji_rate).fillna(0.0).to_numpy()
        scale = _scale(df).to_numpy()
        key = list(zip(df.instrument, df.event))
        rk = np.array([self.range_k._rr.get(k, np.nan) for k in key])
        bk = np.array([self.range_k._br.get(k, np.nan) for k in key])
        conf = np.maximum(p_up, 1 - p_up)
        no_data = pd.to_numeric(df.get("pa_bars", pd.Series(0, index=df.index)), errors="coerce").fillna(0).to_numpy() < 30
        sig = []
        for pu, c, ps, nd in zip(p_up, conf, p_spike, no_data):
            if nd or c < self.min_conf:
                sig.append("NO TRADE")
            elif pu >= 0.5:
                sig.append("SPIKE-UP" if np.isfinite(ps) and ps >= SPIKE_CUT else "BUY")
            else:
                sig.append("SPIKE-DOWN" if np.isfinite(ps) and ps >= SPIKE_CUT else "SELL")
        return pd.DataFrame({
            "p_up_raw": raw, "p_bull": p_up, "p_bear": 1 - p_up, "p_spike": p_spike, "p_doji": p_doji,
            "confidence": conf, "signal": sig, "min_conf": self.min_conf,
            "expected_range": rk * scale, "expected_body": bk * scale,
        }, index=df.index)

    def contributions(self, row: pd.DataFrame, top: int = 6) -> list[tuple[str, float]]:
        """Signed feature contributions (logistic models only; others return [])."""
        m = self.model
        try:
            imp, sc, lr = m.named_steps["simpleimputer"], m.named_steps["standardscaler"], m.named_steps["logisticregression"]
        except (AttributeError, KeyError):
            return []
        z = sc.transform(imp.transform(self._X(row)))[0] * lr.coef_[0]
        order = np.argsort(-np.abs(z))[:top]
        return [(self.cols[i], float(z[i])) for i in order]


def _scale(df: pd.DataFrame) -> pd.Series:
    """Pre-release 5-minute ATR in price units (vol_atr5_rel_price is in basis points)."""
    px = pd.to_numeric(df.get("pre_price"), errors="coerce")
    bp = pd.to_numeric(df.get("vol_atr5_rel_price"), errors="coerce")
    return (px * bp / 1e4).replace(0, np.nan)


def outcome_correct(signal: str, direction: str) -> float:
    """1/0 for directional signals vs a BULL/BEAR candle; NaN for doji, missing or NO TRADE."""
    if signal == "NO TRADE" or direction not in ("BULL", "BEAR"):
        return np.nan
    up = signal in ("BUY", "SPIKE-UP")
    return float(up == (direction == "BULL"))
