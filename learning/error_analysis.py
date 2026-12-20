"""Why did predictions fail? Per-failure diagnostics and aggregate failure patterns.

For each wrong directional call:
  momentum_contradiction : final-15-minute pre-release move pointed the other way
  structure_contradiction: 1h market-structure trend pointed the other way
  overconfident          : stated confidence >= 0.60 (compare with CALIBRATION.md hit rates)
  sweep_context          : liquidity was swept on the side of the eventual move
  high_disagreement      : models disagreed strongly (std of probabilities > 0.08)
  compressed_vol / extended_pre_move : volatility regime context at release time
Patterns compare failure frequency of each flag against its frequency among correct calls.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from learning.prediction_review import review_row


def analyse(final: pd.DataFrame) -> dict:
    scored = final[final.correct.notna()].copy()
    if scored.empty:
        return {"failures": pd.DataFrame(), "patterns": pd.DataFrame()}
    flags = pd.DataFrame([review_row(r) for _, r in scored.iterrows()], index=scored.index)
    scored = scored.join(flags)
    fail = scored[scored.correct == 0]
    rows = []
    for f in [c for c in flags.columns if c.startswith("flag_")]:
        a, b = scored[f] == 1, scored.correct == 0
        n_flag = int(a.sum())
        if n_flag < 10:
            continue
        rows.append({"flag": f[5:], "n_with_flag": n_flag, "accuracy_with_flag": round(float(scored[a].correct.mean()), 4),
                     "accuracy_without": round(float(scored[~a].correct.mean()), 4),
                     "share_of_failures": round(float((a & b).sum() / max(1, b.sum())), 4)})
    patterns = pd.DataFrame(rows)
    if len(patterns):
        patterns["gap"] = patterns.accuracy_with_flag - patterns.accuracy_without
        patterns = patterns.sort_values("gap")
    cols = ["event_id", "instrument", "fold", "signal", "confidence", "direction", "body", "range"] + list(flags.columns)
    return {"failures": fail[[c for c in cols if c in fail]], "patterns": patterns}
