"""Assemble every pre-release technical feature for one event x instrument.

Inputs are ONLY bars that completed before the release timestamp T. Feature name
prefixes define the groups tested independently by the research engine:
  pa_  pre-news price action (returns, extension, consolidation)
  vol_ volatility / compression
  ta_  classic indicators (RSI, MACD, Bollinger, VWAP, MAs)
  ms_  market structure (trend, BOS, CHoCH, displacement)
  liq_ liquidity (PDH/PDL, PWH/PWL, sessions, equal highs/lows, sweeps)
  ict_ ICT/SMC (FVG, IFVG, BPR, OB, breaker, premium/discount, OTE, Judas, PO3)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from analysis import ict_smc, indicators as ind, liquidity as liq, market_structure as ms

NY = "America/New_York"


def _ret(m1: pd.DataFrame, minutes: int, price: float, scale: float) -> float:
    cut = m1.ts.iloc[-1] - pd.Timedelta(minutes=minutes) if len(m1) else None
    past = m1[m1.ts <= cut] if cut is not None else m1.iloc[0:0]
    return (price - past.close.iloc[-1]) / scale if len(past) and scale > 0 else np.nan


def _dist(level: float, price: float, scale: float) -> float:
    return (level - price) / scale if np.isfinite(level) and scale > 0 else np.nan


def technical_features(m1: pd.DataFrame, h1: pd.DataFrame, T: pd.Timestamp) -> dict:
    f: dict = {}
    if len(m1) < 30:
        return {"pa_bars": len(m1)}
    T = pd.Timestamp(T).tz_convert("UTC")
    price = float(m1.close.iloc[-1])
    m5 = ind.resample(m1, "5min")
    m15 = ind.resample(m1, "15min")
    atr1 = float(ind.atr(m1).iloc[-1])
    atr5 = float(ind.atr(m5).iloc[-1]) if len(m5) > 5 else np.nan
    atrh = float(ind.atr(h1).iloc[-1]) if len(h1) > 5 else np.nan
    s = atr5 if np.isfinite(atr5) and atr5 > 0 else atr1
    f["pa_bars"] = len(m1)
    f["pa_stale_min"] = (T - (m1.ts.iloc[-1] + pd.Timedelta(minutes=1))).total_seconds() / 60
    for mins in (5, 15, 30, 60, 240):
        f[f"pa_ret_{mins}m"] = _ret(m1, mins, price, s)
    last30 = m1.tail(30)
    f["pa_range30_atr"] = (last30.high.max() - last30.low.min()) / s if s > 0 else np.nan
    f["pa_dist_hi30"] = _dist(float(last30.high.max()), price, s)
    f["pa_dist_lo30"] = _dist(float(last30.low.min()), price, s)

    # volatility / compression
    f["vol_atr1_over_atr5"] = atr1 * 5 / atr5 if np.isfinite(atr5) and atr5 > 0 else np.nan
    f["vol_atr5_over_atrh"] = atr5 * 12 / atrh if np.isfinite(atrh) and atrh > 0 else np.nan
    rv_recent, rv_day = ind.realized_vol(m1.tail(30).close), ind.realized_vol(m1.tail(360).close)
    f["vol_compression"] = rv_recent / rv_day if rv_day and np.isfinite(rv_day) and rv_day > 0 else np.nan
    f["vol_tickvol_ratio"] = (m1.tail(30).volume.mean() / m1.tail(360).volume.mean()) if m1.tail(360).volume.mean() > 0 else np.nan
    f["vol_atr5_rel_price"] = s / price * 1e4  # bp

    # indicators
    f["ta_rsi5"] = float(ind.rsi(m5.close).iloc[-1]) if len(m5) > 15 else np.nan
    f["ta_rsi1"] = float(ind.rsi(m1.close).iloc[-1])
    f["ta_macd5"] = float(ind.macd_hist(m5.close).iloc[-1]) / s if len(m5) > 35 and s > 0 else np.nan
    f["ta_bbpctb5"] = float(ind.bollinger_pctb(m5.close).iloc[-1]) if len(m5) > 20 else np.nan
    ny = m1.ts.dt.tz_convert(NY)
    day_start = T.tz_convert(NY).normalize()
    today = m1[ny >= day_start]
    f["ta_vwap_dev"] = _dist(price, ind.vwap(today), s) if len(today) > 5 else np.nan
    e20, e50 = ind.ema(m15.close, 20), ind.ema(m15.close, 50)
    f["ta_ema20_50_15m"] = float((e20.iloc[-1] - e50.iloc[-1]) / s) if len(m15) > 50 else np.nan
    f["ta_price_vs_ema20_15m"] = float((price - e20.iloc[-1]) / s) if len(m15) > 20 else np.nan
    f["ta_h1_ema_slope"] = float((ind.ema(h1.close, 20).diff(5).iloc[-1]) / atrh) if len(h1) > 30 and atrh > 0 else np.nan

    # structure
    st5 = ms.structure(m5.tail(120))
    sth = ms.structure(h1.tail(120))
    f["ms_trend_5m"], f["ms_bos_5m"], f["ms_choch_5m"] = st5["trend"], st5["bos"], st5["choch"]
    f["ms_trend_1h"], f["ms_bos_1h"], f["ms_choch_1h"] = sth["trend"], sth["bos"], sth["choch"]
    f["ms_displacement_5m"] = ms.displacement(m5, atr5 if np.isfinite(atr5) else atr1, 2.0, 24)

    # liquidity
    pdh, pdl = liq.prev_day_levels(h1, T)
    pwh, pwl = liq.prev_week_levels(h1, T)
    ah, al = liq.session_range(m1, T, 20, 24, prev_evening=True)
    lh, ll = liq.session_range(m1, T, 2, 5)
    f["liq_dist_pdh"], f["liq_dist_pdl"] = _dist(pdh, price, s), _dist(pdl, price, s)
    f["liq_dist_pwh"], f["liq_dist_pwl"] = _dist(pwh, price, s), _dist(pwl, price, s)
    f["liq_dist_asia_hi"], f["liq_dist_asia_lo"] = _dist(ah, price, s), _dist(al, price, s)
    f["liq_dist_london_hi"], f["liq_dist_london_lo"] = _dist(lh, price, s), _dist(ll, price, s)
    f["liq_swept_pdh"], f["liq_swept_pdl"] = liq.swept(today, pdh, "high"), liq.swept(today, pdl, "low")
    f["liq_swept_asia_hi"], f["liq_swept_asia_lo"] = liq.swept(today, ah, "high"), liq.swept(today, al, "low")
    f["liq_swept_london_hi"], f["liq_swept_london_lo"] = liq.swept(today, lh, "high"), liq.swept(today, ll, "low")
    f["liq_eq_highs"] = liq.equal_levels(m5.tail(72), 0.1 * s, "high")
    f["liq_eq_lows"] = liq.equal_levels(m5.tail(72), 0.1 * s, "low")
    f["liq_sweep_net"] = (f["liq_swept_pdl"] + f["liq_swept_asia_lo"] + f["liq_swept_london_lo"]) - \
                         (f["liq_swept_pdh"] + f["liq_swept_asia_hi"] + f["liq_swept_london_hi"])

    # ICT / SMC
    f.update({f"ict_{k}": v for k, v in ict_smc.fvg_features(m5.tail(72), price, s).items()})
    f.update({f"ict_{k}": v for k, v in ict_smc.ob_features(m5.tail(72), price, atr5 if np.isfinite(atr5) else s).items()})
    f["ict_pd_day"] = ict_smc.premium_discount(price, float(today.high.max()) if len(today) else np.nan,
                                               float(today.low.min()) if len(today) else np.nan)
    f["ict_pd_prevday"] = ict_smc.premium_discount(price, pdh, pdl)
    f["ict_ote"] = ict_smc.in_ote(f["ict_pd_day"], st5["trend"])
    mo = float(today.open.iloc[0]) if len(today) else np.nan
    f["ict_vs_midnight_open"] = _dist(price, mo, s)
    f["ict_judas"] = ict_smc.judas_swing(today, mo)
    f["ict_po3"] = ict_smc.power_of_three(ah, al, today)
    return f
