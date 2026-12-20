"""Hypothesis testing for model changes - the only way production rules change.

A hypothesis = "removing feature group G from the production model improves out-of-sample
log loss" (ablation) or "using only group G beats the prior baseline". Each is tested on
the walk-forward folds (never the holdout) with a paired bootstrap of per-prediction
log-loss differences. Accepted only if the 95% CI excludes zero in the improving direction.

Anti-overfitting:
  * a hypothesis is re-tested only when >= 30 new releases x instruments arrived since its last test
  * the holdout is never used here
  * results (accepted AND rejected) are written to MODEL_CHANGELOG.md
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from backtesting import walk_forward
from learning import model_registry
from prediction import models
from prediction.feature_engineering import GROUPS

RETEST_MIN_NEW_ROWS = 30


def _row_logloss(df: pd.DataFrame) -> pd.Series:
    b = df[df.direction.isin(["BULL", "BEAR"])]
    y = (b.direction == "BULL").astype(float)
    p = b.p_bull.clip(1e-6, 1 - 1e-6)
    return pd.Series(-(y * np.log(p) + (1 - y) * np.log(1 - p)).to_numpy(), index=list(zip(b.event_id, b.instrument)))


def paired_bootstrap(a: pd.Series, b: pd.Series, n: int = 2000, seed: int = 11) -> tuple[float, float, float]:
    """Mean of (b - a) and 95% CI. Negative = b better (lower log loss)."""
    j = a.index.intersection(b.index)
    d = (b[j] - a[j]).to_numpy()
    rng = np.random.default_rng(seed)
    means = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)]
    return float(d.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def test_ablations(m: pd.DataFrame, base: str = "logreg") -> pd.DataFrame:
    reg = model_registry.load()
    base_ll = _row_logloss(walk_forward.run(m, base))
    all_groups = [g for g in GROUPS if g != "context"]
    rows = []
    for g in all_groups:
        key = f"drop:{g}:{base}"
        last = reg["hypotheses"].get(key)
        if last and len(m) - last["rows"] < RETEST_MIN_NEW_ROWS:
            rows.append({**last["result"], "status": "skipped (no new data since last test)"})
            continue
        keep = [x for x in GROUPS if x != g]
        models.MODELS[f"_abl_{g}"] = (models.MODELS[base][0], keep)
        try:
            ll = _row_logloss(walk_forward.run(m, f"_abl_{g}"))
        finally:
            models.MODELS.pop(f"_abl_{g}")
        mean, lo, hi = paired_bootstrap(base_ll, ll)
        verdict = "ACCEPT: dropping helps" if hi < 0 else "REJECT: group helps" if lo > 0 else "INCONCLUSIVE"
        res = {"hypothesis": f"drop {g} from {base}", "delta_logloss": round(mean, 5), "ci_low": round(lo, 5),
               "ci_high": round(hi, 5), "n": int(len(ll)), "verdict": verdict}
        reg["hypotheses"][key] = {"rows": len(m), "result": res}
        rows.append({**res, "status": "tested"})
    model_registry.save(reg)
    return pd.DataFrame(rows)


def group_only(m: pd.DataFrame) -> pd.DataFrame:
    """Each feature family alone vs the prior baseline (does the concept carry any OOS signal?)."""
    base_ll = _row_logloss(walk_forward.run(m, "baseline_prior"))
    rows = []
    for g in [g for g in GROUPS if g not in ("context",)]:
        name = f"_only_{g}"
        models.MODELS[name] = (models.MODELS["logreg"][0], [g, "context"])
        try:
            wf = walk_forward.run(m, name)
        finally:
            models.MODELS.pop(name)
        if wf.empty:
            continue
        ll = _row_logloss(wf)
        mean, lo, hi = paired_bootstrap(base_ll, ll)
        sc = wf[wf.correct.notna()]
        rows.append({"group": g, "traded_accuracy": round(float(sc.correct.mean()), 4) if len(sc) else None,
                     "trades": len(sc), "delta_logloss_vs_prior": round(mean, 5), "ci_low": round(lo, 5), "ci_high": round(hi, 5),
                     "verdict": "beats prior" if hi < 0 else "worse than prior" if lo > 0 else "no measurable signal"})
    return pd.DataFrame(rows)
