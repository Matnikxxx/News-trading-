"""Strategy search: post-release signals x ICT/SMC pre-release filters x event x asset class.

Candidate = (signal, entry_s, exit_s, stop, target_r) from backtesting/post_release.py
          x filter (pre-release ICT/SMC context must agree with the trade side)
          x event subset (all / NFP / CPI / PPI) x asset subset (all / fx / index / metal / crypto).

Honesty rules (the search is large, so selection bias is large):
  * Walk-forward: the candidate for year Y is the best t-stat on pre-holdout years < Y only.
  * Significance is clustered by release (instruments trading the same release are not independent).
  * Null search: the identical procedure run on random-direction candidates only. A real edge must beat it.
  * Holdout (from HOLDOUT_START) is scored once, for the single candidate chosen on all pre-holdout data.
  * PASS only if walk-forward AND holdout are both positive with one-sided p < 0.05 (release-clustered).
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy import stats

from backtesting.post_release import KEY, simulate_all
from config.settings import FIRST_TEST_YEAR, HOLDOUT_START, INSTRUMENTS, PROCESSED, REPORTS
from money_management.account_simulator import replay

OUT = REPORTS / "strategy_search"
MIN_TRADES = 100
FEATURES = ["ms_trend_1h", "ms_trend_5m", "ict_pd_day", "ict_judas", "ict_po3", "ict_fvg_last_dir",
            "ict_ob_last_dir", "liq_sweep_net", "ict_vs_midnight_open", "ict_ote"]


def _filters(d: pd.DataFrame) -> dict[str, np.ndarray]:
    s = d.side.to_numpy()
    f = lambda c: d[c].to_numpy(dtype=float) if c in d else np.full(len(d), np.nan)
    return {
        "none": np.ones(len(d), bool),
        "htf_trend_1h": f("ms_trend_1h") == s,              # trade with the 1h market structure
        "trend_5m": f("ms_trend_5m") == s,
        "premium_discount": ((s > 0) & (f("ict_pd_day") < 0.5)) | ((s < 0) & (f("ict_pd_day") > 0.5)),  # buy discount, sell premium
        "judas": f("ict_judas") == s,                       # the day's Judas swing already pointed this way
        "power_of_3": f("ict_po3") == s,
        "fvg_bias": f("ict_fvg_last_dir") == s,
        "order_block_bias": f("ict_ob_last_dir") == s,
        "liquidity_swept_opposite": np.sign(f("liq_sweep_net")) == s,  # sell-side taken -> buy, and vice versa
        "below_midnight_open": np.sign(f("ict_vs_midnight_open")) == -s,  # buy below / sell above NY midnight open
        "ote": f("ict_ote") == s,
    }


def load_trades(workers: int) -> pd.DataFrame:
    t = simulate_all(workers)
    # surprise orientation: fixed economic prior only (hot print -> USD up); no fitted orientation in the search
    sur = t.signal.isin(["surprise_up", "surprise_dn"])
    usd = t.instrument.map(lambda i: INSTRUMENTS[i]["usd_sign"])
    keep = ~sur | ((usd != 0) & (t.side == usd * np.sign(t.surprise_z)))
    t = t[keep].copy()
    t.loc[sur[keep].to_numpy(), "signal"] = "surprise"
    c = pd.read_csv(PROCESSED / "candles.csv", usecols=lambda x: x in ["event_id", "instrument"] + FEATURES)
    t = t.merge(c, on=["event_id", "instrument"], how="left")
    t["asset"] = t.instrument.map(lambda i: INSTRUMENTS[i].get("asset", "other"))
    t["yr"] = np.where(t.holdout, 9999, t.year)
    for col in ("signal", "stop", "event", "instrument", "asset"):
        t[col] = t[col].astype("category")
    return t


CAND = KEY + ["filter", "ev", "asset_set"]


def aggregate(t: pd.DataFrame) -> pd.DataFrame:
    """n, sum r, sum r^2, wins per candidate x year (holdout year = 9999)."""
    t = t.assign(r2=t.r ** 2, w=(t.r > 0).astype(int))
    parts = []
    for fname, m in _filters(t).items():
        for ev in ("all", "NFP", "CPI", "PPI"):
            me = m if ev == "all" else m & (t.event == ev).to_numpy()
            for a in ("all", "fx", "index", "metal", "crypto"):
                ma = me if a == "all" else me & (t.asset == a).to_numpy()
                if ma.sum() < 20:
                    continue
                g = t[ma].groupby(KEY + ["yr"], observed=True).agg(n=("r", "size"), s=("r", "sum"), s2=("r2", "sum"), w=("w", "sum"))
                parts.append(g.reset_index().assign(filter=fname, ev=ev, asset_set=a))
    return pd.concat(parts, ignore_index=True)


def _score(g: pd.DataFrame) -> pd.DataFrame:
    s = g.groupby(CAND, observed=True)[["n", "s", "s2", "w"]].sum()
    s = s[s.n >= MIN_TRADES]
    mean = s.s / s.n
    var = (s.s2 - s.n * mean ** 2) / (s.n - 1)
    s["mean_r"], s["t"] = mean, mean / np.sqrt(var.clip(lower=1e-12) / s.n)
    return s.sort_values("t", ascending=False)


def materialize(t: pd.DataFrame, cand: dict, years) -> pd.DataFrame:
    m = np.ones(len(t), bool)
    for k in KEY:
        m &= (t[k] == cand[k]).to_numpy()
    m &= _filters(t)[cand["filter"]]
    if cand["ev"] != "all":
        m &= (t.event == cand["ev"]).to_numpy()
    if cand["asset_set"] != "all":
        m &= (t.asset == cand["asset_set"]).to_numpy()
    m &= t.yr.isin(years).to_numpy()
    return t[m]


def clustered(tr: pd.DataFrame) -> dict:
    """Stats on per-release mean R (one observation per release)."""
    if tr.empty:
        return {"trades": 0, "releases": 0}
    per = tr.groupby("event_id").r.mean()
    n = len(per)
    tt = per.mean() / (per.std(ddof=1) / np.sqrt(n)) if n > 2 and per.std() > 0 else np.nan
    return {"trades": int(len(tr)), "releases": n, "win_rate": round(float((tr.r > 0).mean()), 4),
            "mean_r": round(float(tr.r.mean()), 4), "total_r": round(float(tr.r.sum()), 2),
            "t_release_clustered": round(float(tt), 3) if np.isfinite(tt) else None,
            "p_one_sided": round(float(stats.t.sf(tt, n - 1)), 4) if np.isfinite(tt) else None}


def search(t: pd.DataFrame, agg: pd.DataFrame, signals=None) -> dict:
    if signals is not None:
        agg = agg[agg.signal.isin(signals)]
    pre = agg[agg.yr != 9999]
    folds, oos = [], []
    for y in sorted(x for x in pre.yr.unique() if x >= FIRST_TEST_YEAR):
        sc = _score(pre[pre.yr < y])
        if sc.empty:
            continue
        cand = dict(zip(CAND, sc.index[0]))
        tr = materialize(t, cand, [y])
        oos.append(tr)
        folds.append({"fold": int(y), **{k: str(v) for k, v in cand.items()}, "train_t": round(float(sc.t.iloc[0]), 2),
                      **clustered(tr)})
    sc = _score(pre)
    final = dict(zip(CAND, sc.index[0]))
    hold = materialize(t, final, [9999])
    t_in = materialize(t, final, [y for y in pre.yr.unique()])
    wf = pd.concat(oos, ignore_index=True) if oos else pd.DataFrame(columns=t.columns)
    return {"folds": folds, "walk_forward": clustered(wf), "final": {k: str(v) for k, v in final.items()},
            "final_in_sample": clustered(t_in), "_in": t_in,
            "holdout": clustered(hold), "top_in_sample": sc.head(15), "_wf": wf, "_hold": hold,
            "candidates": int(len(sc))}


def _passes(res: dict) -> bool:
    w, h = res["walk_forward"], res["holdout"]
    return bool(w.get("mean_r", -1) > 0 and (w.get("p_one_sided") or 1) < 0.05 and
                h.get("mean_r", -1) > 0 and (h.get("p_one_sided") or 1) < 0.05 and h.get("releases", 0) >= 20)


def _plan(hold: pd.DataFrame, train: pd.DataFrame) -> dict:
    """$300 account, $100 per release, one instrument per release (best training mean R per event)."""
    if hold.empty or train.empty:
        return {}
    best = train.groupby(["event", "instrument"], observed=True).r.mean().reset_index().sort_values("r", ascending=False)
    pick = best.drop_duplicates("event").set_index("event").instrument
    one = hold[hold.instrument.astype(str) == hold.event.astype(str).map(pick.astype(str))].sort_values("date")
    rs = one.r.tolist()
    return {p: {k: v for k, v in replay(rs, 300, 100, p).items() if k != "equity_curve"} for p in ("fixed", "withdraw")}


def _md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    rows = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        rows.append("| " + " | ".join(f"{v:.4g}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(rows)


def run(workers: int = 4) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    t = load_trades(workers)
    agg = aggregate(t)
    real = search(t, agg, signals=[s for s in t.signal.cat.categories if s != "random"])
    null = search(t, agg, signals=["random"])
    passed = _passes(real)
    plan = _plan(real["_hold"], real["_in"])
    real["_wf"].to_csv(OUT / "walk_forward_trades.csv", index=False)
    real["_hold"].to_csv(OUT / "holdout_trades.csv", index=False)
    res = {"passed": passed, "candidates_searched": real["candidates"], "final": real["final"],
           "walk_forward": real["walk_forward"], "holdout": real["holdout"], "final_in_sample": real["final_in_sample"],
           "null_walk_forward": null["walk_forward"], "null_holdout": null["holdout"], "plan_holdout": plan}
    (OUT / "strategy_search.json").write_text(json.dumps(res, indent=1, default=str))
    top = real["top_in_sample"].reset_index()[CAND + ["n", "mean_r", "t"]]
    md = [
        "# Strategy search: post-release signals x ICT/SMC filters (NFP / CPI / PPI only)",
        "",
        f"Verdict: **{'PASS - candidate strategy' if passed else 'FAIL - no strategy survived out-of-sample'}**",
        "",
        f"Candidates searched: **{real['candidates']}** (with >= {MIN_TRADES} pre-holdout trades). "
        "Signals: momentum, fade, surprise, liquidity-sweep reversal, displacement-FVG retrace. Filters: HTF 1h "
        "structure, 5m structure, premium/discount, Judas swing, Power of 3, FVG bias, order-block bias, opposite-side "
        "liquidity swept, NY-midnight-open side, OTE. Subsets: event x asset class.",
        "",
        "Pass rule (fixed before the run): walk-forward AND holdout mean R > 0, each with release-clustered one-sided "
        "p < 0.05, holdout >= 20 releases.",
        "",
        "## Out-of-sample",
        "",
        "| run | trades | releases | win rate | mean R | total R | t (clustered) | p |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, d in (("walk-forward (real search)", real["walk_forward"]), ("holdout (real search)", real["holdout"]),
                    ("walk-forward (null: random direction)", null["walk_forward"]), ("holdout (null)", null["holdout"])):
        md.append(f"| {name} | {d.get('trades')} | {d.get('releases')} | {d.get('win_rate')} | {d.get('mean_r')} | "
                  f"{d.get('total_r')} | {d.get('t_release_clustered')} | {d.get('p_one_sided')} |")
    md += ["", f"Final candidate (chosen on all pre-holdout data): `{real['final']}`",
           f"In-sample for that candidate: {real['final_in_sample']}", "",
           "## Walk-forward folds (each chosen from earlier years only)", "", _md(pd.DataFrame(real["folds"])), "",
           "## Top 15 pre-holdout candidates (IN-SAMPLE; selection bias - not evidence)", "", _md(top), "",
           "## Your plan on the holdout ($300 account, $100 per release)", "", "```json", json.dumps(plan, indent=1), "```", "",
           "## Limits", "",
           "- Fills one second after the signal at the quoted bid/ask; real release fills slip more.",
           "- Surprise is a proxy (no historical consensus).",
           "- Not executable by this repository's scheduled jobs (tick data arrives ~1 h late). Paper research only."]
    (OUT / "STRATEGY_SEARCH.md").write_text("\n".join(md))
    return res
