"""Chronological walk-forward validation with a final untouched holdout.

Fold for test year Y (expanding window):
  train : releases before Jan 1 of Y-1
  valid : releases in year Y-1            (calibration + confidence threshold only)
  test  : releases in year Y, before HOLDOUT_START
Holdout fold:
  train : before HOLDOUT_START - 1 year, valid: the final year before HOLDOUT_START,
  test  : releases on/after HOLDOUT_START. Evaluated once, after model selection.
No fold's training or calibration ever sees a test-period outcome.
"""
from __future__ import annotations

import pandas as pd

from config.settings import FIRST_TEST_YEAR, HOLDOUT_START
from prediction.signal_generator import Predictor, outcome_correct

HOLD = pd.Timestamp(HOLDOUT_START, tz="UTC")


def folds(df: pd.DataFrame, include_holdout: bool = False):
    years = sorted(df[df.release_utc < HOLD].year.unique())
    for y in years:
        if y < FIRST_TEST_YEAR:
            continue
        y0, y1 = pd.Timestamp(f"{y - 1}-01-01", tz="UTC"), pd.Timestamp(f"{y}-01-01", tz="UTC")
        test = df[(df.year == y) & (df.release_utc < HOLD)]
        yield str(y), df[df.release_utc < y0], df[(df.release_utc >= y0) & (df.release_utc < y1)], test
    if include_holdout:
        v0 = HOLD - pd.DateOffset(years=1)
        yield "holdout", df[df.release_utc < v0], df[(df.release_utc >= v0) & (df.release_utc < HOLD)], df[df.release_utc >= HOLD]


def run(df: pd.DataFrame, model: str, include_holdout: bool = False, keep_predictors: bool = False):
    out, preds = [], {}
    for name, tr, va, te in folds(df, include_holdout):
        if te.empty or tr.y_dir.notna().sum() < 50:
            continue
        p = Predictor(model).fit(tr, va)
        r = te.join(p.predict(te))
        r["fold"], r["model"] = name, model
        r["train_end"] = p.train_end
        r["correct"] = [outcome_correct(s, d) for s, d in zip(r.signal, r.direction)]
        out.append(r)
        if keep_predictors:
            preds[name] = p
    res = pd.concat(out, ignore_index=True) if out else pd.DataFrame()
    return (res, preds) if keep_predictors else res
