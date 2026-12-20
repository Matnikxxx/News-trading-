"""Human-readable evidence for each prediction, built only from pre-release data."""
from __future__ import annotations

import numpy as np
import pandas as pd

from prediction.feature_engineering import feature_columns

LEVELS = {"liq_dist_pdh": "previous-day high", "liq_dist_pdl": "previous-day low", "liq_dist_pwh": "previous-week high",
          "liq_dist_pwl": "previous-week low", "liq_dist_asia_hi": "Asia high", "liq_dist_asia_lo": "Asia low",
          "liq_dist_london_hi": "London high", "liq_dist_london_lo": "London low",
          "ict_fvg_open_above_dist": "nearest open FVG above", "ict_fvg_open_below_dist": "nearest open FVG below"}


def _num(row, c):
    v = pd.to_numeric(row.get(c), errors="coerce")
    return float(v) if v is not None and np.isfinite(v) else None


def technical_levels(row: pd.Series) -> list[dict]:
    px = _num(row, "pre_price")
    scale = (_num(row, "vol_atr5_rel_price") or 0) * (px or 0) / 1e4
    out = []
    for c, name in LEVELS.items():
        d = _num(row, c)
        if d is None or not px or not scale:
            continue
        sign = -1 if c.endswith("below_dist") else 1
        out.append({"level": name, "price": round(px + sign * d * scale, 6), "distance_atr5": round(d, 2)})
    return sorted(out, key=lambda x: abs(x["distance_atr5"]))[:6]


def fundamental_text(row: pd.Series) -> list[str]:
    t = []
    ev = row.get("event")
    if _num(row, "fund_prev_actual") is not None:
        unit = "k jobs" if ev == "NFP" else "% m/m"
        t.append(f"Previous {ev} first print: {_num(row, 'fund_prev_actual'):.1f}{unit}; "
                 f"change vs the one before: {(_num(row, 'fund_prev_change') or 0):+.1f}.")
    for o in ("CPI", "PPI"):
        if _num(row, f"fund_last_{o}") is not None:
            t.append(f"Latest {o} print before this release: {_num(row, f'fund_last_{o}'):.1f}% m/m.")
    for c, label in (("fund_ICSA_chg1m", "Initial claims 1-month change"), ("fund_DCOILWTICO_chg1m", "WTI 1-month change"),
                     ("fund_DGS2_chg1m", "2y yield 1-month change (pp)"), ("fund_DTWEXBGS_chg1m", "Broad USD 1-month change"),
                     ("fund_NPPTTL_chg1m", "ADP employment 1-month change"), ("fund_GASREGW_chg1m", "Gasoline 1-month change")):
        v = _num(row, c)
        if v is not None:
            t.append(f"{label}: {v:+.2f}{'' if 'pp' in label else '%'}.")
    if _num(row, "fund_cons_minus_prev") is not None:
        t.append(f"Consensus minus previous: {_num(row, 'fund_cons_minus_prev'):+.2f}.")
    else:
        t.append("No pre-release consensus snapshot recorded for this release.")
    return t


def similar_events(row: pd.Series, train: pd.DataFrame, k: int = 5) -> list[dict]:
    pool = train[(train.instrument == row.instrument) & train.direction.isin(["BULL", "BEAR"])]
    cols = [c for c in feature_columns(pool, ["price_action", "volatility", "structure", "liquidity"]) if c in row]
    if len(pool) < k or not cols:
        return []
    X = pool[cols].apply(pd.to_numeric, errors="coerce")
    mu, sd = X.mean(), X.std().replace(0, 1)
    x = (pd.to_numeric(row[cols], errors="coerce") - mu) / sd
    d = (((X - mu) / sd - x) ** 2).fillna(1.0).sum(axis=1)
    near = pool.loc[d.nsmallest(k).index]
    return [{"event_id": r.event_id, "direction": r.direction, "body": r.body} for r in near.itertuples()]


def risks_and_invalidation(row: pd.Series, pred: pd.Series) -> tuple[list[str], list[str]]:
    risks, inval = [], []
    if pred.confidence < 0.6:
        risks.append("Calibrated confidence is modest; historically similar confidence was close to a coin flip.")
    if (_num(row, "vol_compression") or 1) < 0.5:
        risks.append("Volatility compressed into the release: larger, less predictable expansion is possible.")
    if abs(_num(row, "pa_ret_60m") or 0) > 3:
        risks.append("Price already moved > 3 ATR in the final hour: reversal risk after the release.")
    if row.get("event") == "NFP" and (_num(row, "fund_jan_benchmark") or 0):
        risks.append("January report carries annual benchmark revisions.")
    risks.append("Other US releases scheduled at 08:30 ET the same morning can dominate the reaction.")
    inval.append("Release delayed, cancelled, or data published early/leaked.")
    inval.append("Spread at release wider than 5x the normal pre-release spread (execution not representative).")
    inval.append("Major unscheduled news in the final minutes before the release.")
    return risks, inval
