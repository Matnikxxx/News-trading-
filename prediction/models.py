"""Model zoo. Every model exposes fit(X, y) / predict_proba(X)[:, 1] and is compared on
identical out-of-sample folds. Complexity is not assumed to help.

  baseline_prior : per instrument x event historical bull frequency (statistical baseline)
  baseline_coin  : always 0.5 (accuracy floor; never trades)
  logreg         : L2 logistic regression
  rf             : random forest
  hgb            : sklearn histogram gradient boosting
  lgbm           : LightGBM (small, regularised)
  mlp            : small neural network
  ensemble       : mean of logreg, rf, hgb
  <group>_only   : logistic regression restricted to one feature family (fundamental, technical, news, ict ...)
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=UserWarning)

SEED = 7


class PriorModel:
    """Historical bull frequency per (instrument, event) with shrinkage to 0.5."""

    def __init__(self, k: float = 10.0):
        self.k = k

    def fit(self, X: pd.DataFrame, y: np.ndarray):
        inst = X.filter(like="ctx_inst_").idxmax(axis=1)
        ev = X.filter(like="ctx_ev_").idxmax(axis=1)
        d = pd.DataFrame({"k": inst + ev, "y": y})
        g = d.groupby("k").y.agg(["sum", "count"])
        self.table = ((g["sum"] + 0.5 * self.k) / (g["count"] + self.k)).to_dict()
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        key = X.filter(like="ctx_inst_").idxmax(axis=1) + X.filter(like="ctx_ev_").idxmax(axis=1)
        p = key.map(self.table).fillna(0.5).to_numpy()
        return np.column_stack([1 - p, p])


class CoinModel:
    def fit(self, X, y):
        return self

    def predict_proba(self, X):
        return np.full((len(X), 2), 0.5)


class MeanEnsemble:
    def __init__(self, members: list):
        self.members = members

    def fit(self, X, y):
        for m in self.members:
            m.fit(X, y)
        return self

    def predict_proba(self, X):
        p = np.mean([m.predict_proba(X)[:, 1] for m in self.members], axis=0)
        return np.column_stack([1 - p, p])


def _lr(C=0.05):
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=C, max_iter=2000))


def _rf():
    return make_pipeline(SimpleImputer(strategy="median"),
                         RandomForestClassifier(n_estimators=300, min_samples_leaf=25, max_features=0.3,
                                                n_jobs=-1, random_state=SEED))


def _hgb():
    return HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=40,
                                          l2_regularization=1.0, random_state=SEED)


def _lgbm():
    from lightgbm import LGBMClassifier
    return LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=40,
                          subsample=0.8, subsample_freq=1, colsample_bytree=0.6, reg_lambda=2.0,
                          random_state=SEED, verbose=-1)


def _mlp():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                         MLPClassifier(hidden_layer_sizes=(32,), alpha=1e-2, max_iter=600, early_stopping=True,
                                       random_state=SEED))


# name -> (factory, feature groups or None for all)
MODELS = {
    "baseline_coin": (CoinModel, ["context"]),
    "baseline_prior": (PriorModel, ["context"]),
    "history_ts": (_lr, ["history", "context"]),
    "logreg": (_lr, None),
    "rf": (_rf, None),
    "hgb": (_hgb, None),
    "lgbm": (_lgbm, None),
    "mlp": (_mlp, None),
    "ensemble": (lambda: MeanEnsemble([_lr(), _rf(), _hgb()]), None),
    "fundamental_only": (_lr, ["fundamental", "context"]),
    "technical_only": (_lr, ["price_action", "volatility", "indicators", "structure", "liquidity", "ict_smc", "context"]),
    "ict_only": (_lr, ["ict_smc", "liquidity", "structure", "context"]),
    "news_only": (_lr, ["news", "context"]),
}

# spike-size classifier (probability that |body| exceeds the instrument's spike threshold)
SPIKE_MODEL = (_hgb, ["volatility", "history", "context", "price_action", "fundamental"])


def make(name: str):
    return MODELS[name][0]()
