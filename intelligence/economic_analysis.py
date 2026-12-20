"""Pre-release economic intelligence for NFP / CPI / PPI.

Every feature uses only information public BEFORE the release timestamp:
  * previous first prints of the same event (from the release calendar itself)
  * the other two events' latest prints (CPI <-> PPI cross-context, NFP <- inflation regime)
  * supporting series (claims, ADP, JOLTS, oil, gasoline, breakevens, yields, USD, VIX),
    filtered by the date each observation first became public (ALFRED) or by a
    conservative publication lag when only revised data is available.
  * consensus forecast when a pre-release snapshot exists (never estimated).
The actual value of the release being predicted is never an input.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from collectors import consensus
from collectors.http import ProviderError
from config.settings import ECON, EVENTS, HISTORY_START

CROSS = {"CPI": ["PPI"], "PPI": ["CPI"], "NFP": ["CPI"]}


def collect_support(start: str = HISTORY_START) -> list[str]:
    from collectors import fred
    sids = sorted({s for e in EVENTS.values() for s in e["supporting"]})
    got = []
    for sid in sids:
        try:
            df = fred.series_first_release(sid, (pd.Timestamp(start) - pd.DateOffset(years=2)).strftime("%Y-%m-%d"))
            df.to_csv(ECON / f"support_{sid}.csv", index=False)
            got.append(sid)
        except ProviderError as e:
            print(f"[support] {sid}: {e}")
    return got


def load_support() -> dict[str, pd.DataFrame]:
    out = {}
    for e in EVENTS.values():
        for sid, meta in e["supporting"].items():
            p = ECON / f"support_{sid}.csv"
            if sid in out or not p.exists():
                continue
            df = pd.read_csv(p, parse_dates=["date"])
            # first-release availability date; if absent, apply the configured publication lag
            if "available" in df:
                df["available"] = pd.to_datetime(df["available"])
            else:
                df["available"] = df["date"] + pd.Timedelta(days=meta["lag_days"])
            out[sid] = df.sort_values("date")
    return out


def _support_feats(sid: str, df: pd.DataFrame, T: pd.Timestamp) -> dict:
    # available is a date (published that day, usually morning ET); require it strictly before T's date
    known = df[df.available < T.tz_convert("America/New_York").normalize().tz_localize(None)]
    if len(known) < 5:
        return {}
    v = known.value.to_numpy()
    last_date = known.date.iloc[-1]
    month_ago = known[known.date <= last_date - pd.Timedelta(days=28)]
    year = known[known.date >= last_date - pd.Timedelta(days=365)].value
    rate_like = sid in ("DGS2", "T5YIE", "VIXCLS")
    ref = month_ago.value.iloc[-1] if len(month_ago) else np.nan
    chg = (v[-1] - ref) if rate_like else (v[-1] / ref - 1) * 100 if ref else np.nan
    z = (v[-1] - year.mean()) / year.std() if len(year) > 5 and year.std() > 0 else np.nan
    return {f"fund_{sid}_chg1m": float(chg), f"fund_{sid}_z1y": float(z)}


def fundamental_features(ev: pd.Series, events: pd.DataFrame, support: dict, cons: pd.DataFrame) -> dict:
    T = ev.release_utc
    f: dict = {}
    past = events[(events.event == ev.event) & (events.release_utc < T)].sort_values("release_utc")
    a = past["actual"].dropna().to_numpy()
    if len(a):
        f["fund_prev_actual"] = float(a[-1])
        f["fund_prev_change"] = float(a[-1] - a[-2]) if len(a) > 1 else np.nan
        f["fund_trend3"] = float(a[-3:].mean() - a[-6:-3].mean()) if len(a) >= 6 else np.nan
        hist = a[-13:-1]
        f["fund_prev_z12"] = float((a[-1] - hist.mean()) / hist.std()) if len(hist) > 5 and hist.std() > 0 else np.nan
        f["fund_days_since_prev"] = float((T - past.release_utc.iloc[-1]).days)
    for other in CROSS.get(ev.event, []):
        o = events[(events.event == other) & (events.release_utc < T)].sort_values("release_utc")["actual"].dropna()
        if len(o):
            f[f"fund_last_{other}"] = float(o.iloc[-1])
            f[f"fund_last_{other}_chg"] = float(o.iloc[-1] - o.iloc[-2]) if len(o) > 1 else np.nan
    for sid in EVENTS[ev.event]["supporting"]:
        if sid in support:
            f.update(_support_feats(sid, support[sid], T))
    c = cons[cons.event_id == ev.event_id]
    if len(c) and len(a):
        f["fund_cons_minus_prev"] = float(c.forecast.iloc[-1] - a[-1])
    ny = T.tz_convert("America/New_York")
    f["fund_month"] = ny.month
    f["fund_jan_benchmark"] = int(ev.event == "NFP" and ny.month == 2)  # Jan report (Feb release) carries annual revisions
    return f


def build_fundamentals(events: pd.DataFrame) -> pd.DataFrame:
    support, cons = load_support(), consensus.load()
    rows = [{"event_id": ev.event_id, **fundamental_features(ev, events, support, cons)} for _, ev in events.iterrows()]
    return pd.DataFrame(rows)
