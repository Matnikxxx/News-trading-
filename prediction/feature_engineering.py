"""Join technical, fundamental, news and history features into one model matrix.

Targets
  y_dir   : 1 = bullish first-minute candle, 0 = bearish, NaN = doji/missing (excluded from training)
  y_spike : 1 if |body| >= spike threshold. Threshold = 80th percentile of |body| of all PREVIOUS
            releases of the same event for the same instrument (expanding, >= 8 prior obs, else
            pooled across events for that instrument). Instrument-specific, no fixed pip size, no look-ahead.
History features (prefix hist_) are the time-series component: previous outcomes of the same
event/instrument, computed only from releases strictly earlier than the current one.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from config.settings import INSTRUMENTS

GROUPS = {
    "price_action": ("pa_",), "volatility": ("vol_",), "indicators": ("ta_",), "structure": ("ms_",),
    "liquidity": ("liq_",), "ict_smc": ("ict_",), "fundamental": ("fund_",), "news": ("news_",),
    "history": ("hist_",), "context": ("ctx_",),
}
SPIKE_Q = 0.80
NON_FEATURES = {"pa_bars", "pa_stale_min"}


def orient(inst: str) -> int:
    """+1 instrument rises with USD/hawkish data, -1 falls (risk assets and XXXUSD)."""
    s = INSTRUMENTS[inst]["usd_sign"]
    return s if s else -1


def add_history(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values("release_utc").copy()
    df["y_dir"] = df.direction.map({"BULL": 1.0, "BEAR": 0.0})
    df["hist_prev_dir"], df["hist_bull_rate"], df["hist_prev_absbody_rel"], df["spike_thr"] = np.nan, np.nan, np.nan, np.nan
    for inst, g in df.groupby("instrument"):
        for ev, ge in g.groupby("event"):
            idx = ge.index
            yd = ge.y_dir.to_numpy()
            ab = ge.abs_body.to_numpy(dtype=float)
            prev_dir = pd.Series(yd).shift(1).ffill().to_numpy()
            rate = pd.Series(yd).expanding().mean().shift(1).to_numpy()
            df.loc[idx, "hist_prev_dir"] = prev_dir * 2 - 1
            df.loc[idx, "hist_bull_rate"] = rate
            med = pd.Series(ab).expanding().median().shift(1).to_numpy()
            df.loc[idx, "hist_prev_absbody_rel"] = pd.Series(ab).shift(1).to_numpy() / med
            thr = pd.Series(ab).expanding(min_periods=8).quantile(SPIKE_Q).shift(1).to_numpy()
            df.loc[idx, "spike_thr"] = thr
        # pooled fallback for the first releases of an event
        pooled = g.sort_values("release_utc").abs_body.astype(float).expanding(min_periods=8).quantile(SPIKE_Q).shift(1)
        miss = df.loc[g.index, "spike_thr"].isna()
        df.loc[g.index[miss.to_numpy()], "spike_thr"] = pooled[miss.to_numpy()].to_numpy()
    df["y_spike"] = np.where(df.spike_thr.notna() & df.abs_body.notna(),
                             (df.abs_body >= df.spike_thr).astype(float), np.nan)
    return df


def build_matrix(candles: pd.DataFrame, fundamentals: pd.DataFrame | None = None,
                 news: pd.DataFrame | None = None) -> pd.DataFrame:
    df = candles.copy()
    df["release_utc"] = pd.to_datetime(df.release_utc, utc=True)
    if fundamentals is not None and len(fundamentals):
        df = df.merge(fundamentals, on="event_id", how="left")
    if news is not None and len(news):
        df = df.merge(news, on="event_id", how="left")
    df = add_history(df)
    df["ctx_orient"] = df.instrument.map(orient)
    for ev in ("NFP", "CPI", "PPI"):
        df[f"ctx_ev_{ev}"] = (df.event == ev).astype(float)
    for inst in INSTRUMENTS:
        df[f"ctx_inst_{inst}"] = (df.instrument == inst).astype(float)
    # oriented fundamentals: lets linear models share one coefficient across USD-up / USD-down instruments
    for c in [c for c in df.columns if c.startswith(("fund_", "news_")) and not c.startswith("fund_month")]:
        df[c + "_x_or"] = pd.to_numeric(df[c], errors="coerce") * df.ctx_orient
    df["year"] = df.release_utc.dt.year
    return df.reset_index(drop=True)


def feature_columns(df: pd.DataFrame, groups: list[str] | None = None) -> list[str]:
    prefixes = tuple(p for g in (groups or GROUPS) for p in GROUPS[g])
    cols = [c for c in df.columns if c.startswith(prefixes) and c not in NON_FEATURES]
    # drop columns that are entirely empty (e.g. news before collection began)
    return [c for c in cols if pd.to_numeric(df[c], errors="coerce").notna().any()]
