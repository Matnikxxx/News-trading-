"""Economic surprise research (post-release, research only - never a prediction input).

Surprise = Actual - Consensus when a pre-release consensus snapshot exists.
Otherwise a clearly labelled PROXY surprise = Actual - mean(previous 12 first prints),
expressed in standard deviations of that history. The proxy is a research aid; it is
not the market's expectation and the reports say so.

Output answers: "conditional on a positive/negative surprise, how did each instrument's
first-minute candle move?" - the event-to-instrument relevance engine.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from collectors import consensus


def surprises(events: pd.DataFrame) -> pd.DataFrame:
    cons = consensus.load()
    rows = []
    for ev, g in events.sort_values("release_utc").groupby("event"):
        a = g["actual"].to_numpy(dtype=float)
        for i, (_, r) in enumerate(g.iterrows()):
            hist = a[max(0, i - 12):i]
            hist = hist[np.isfinite(hist)]
            proxy = (a[i] - hist.mean()) / hist.std() if len(hist) > 5 and hist.std() > 0 else np.nan
            c = cons[cons.event_id == r.event_id]
            real = a[i] - c.forecast.iloc[-1] if len(c) else np.nan
            rows.append({"event_id": r.event_id, "event": ev, "actual": a[i], "surprise_consensus": real,
                         "surprise_proxy_z": proxy})
    return pd.DataFrame(rows)


def relevance(candles: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Per event x instrument: hit rate of 'sign(surprise) * hawkish-sign == candle sign' and mean move.

    'Hawkish' = higher-than-expected print (more jobs / more inflation) which historically tends to
    lift USD. Measured, not assumed: the sign and strength come out of the data."""
    s = surprises(events)
    df = candles.merge(s, on=["event_id", "event"], how="inner")
    df = df[df.direction.isin(["BULL", "BEAR"])]
    df["sur"] = df.surprise_consensus.fillna(df.surprise_proxy_z)
    df = df[np.isfinite(df.sur) & (df.sur != 0)]
    out = []
    for (ev, inst), g in df.groupby(["event", "instrument"]):
        cs = np.where(g.direction == "BULL", 1, -1)
        agree = (np.sign(g.sur) == cs).mean()
        corr = np.corrcoef(g.sur, g.body)[0, 1] if len(g) > 5 else np.nan
        out.append({"event": ev, "instrument": inst, "n": len(g), "up_when_hot": round(float(agree), 3),
                    "corr_surprise_body": round(float(corr), 3), "mean_abs_range": float(g["range"].mean()),
                    "relevance": round(abs(float(agree) - 0.5) * 2, 3)})
    return pd.DataFrame(out).sort_values(["event", "relevance"], ascending=[True, False])
