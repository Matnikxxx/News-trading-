"""Post-release strategy backtest: trade AFTER the NFP / CPI / PPI number is out.

The pre-release models show no edge on the first candle (reports/MODEL_COMPARISON.md).
This module tests whether information that exists only after the release can be traded:

Signals (each decided from data up to T+e, then entered one second later at the real ask/bid):
  momentum : side = sign(mid[T+e] - mid[T-1s])      follow the market's first reaction
  fade     : the opposite of momentum               bet the first reaction overshoots
  surprise : side = sign(proxy surprise z) x orientation
             orientation = instrument usd_sign (hot print -> USD up) for FX/gold/BTC;
             for indices it is learned on training years only (sign of mean reaction)
  random   : seeded coin flip at the same entry/exit (baseline: what spread + timing cost)
A move smaller than MIN_MOVE_SPREADS x the normal spread is "no trade" for momentum/fade.

Grid: entry e in ENTRY_S, exit at T+EXIT_S, stop in STOPS, target in TARGETS.
  stop 'origin' = back to the pre-release mid (the reaction is invalidated), floored at 3 normal spreads
  stop 'atr1'   = 1x pre-release 5-minute ATR

Selection is walk-forward: config for year Y is the best mean R on all pre-holdout years < Y
(min MIN_TRADES trades). The holdout (from HOLDOUT_START) is scored once with the config chosen
on all pre-holdout data. Every config tested is listed, so the multiple-testing load is visible.
"""
from __future__ import annotations

import json
import zlib
from multiprocessing import Pool

import numpy as np
import pandas as pd

from collectors.historical_data import load_path
from collectors.economic_calendar import load_events
from config.settings import FIRST_TEST_YEAR, HOLDOUT_START, INSTRUMENTS, PROCESSED, REPORTS
from intelligence.market_expectations import surprises
from money_management.account_simulator import replay
from money_management.payout_models import AC, BC, BEFORE, simulate_trade
from money_management.risk_analysis import binomial_p_value, summary

STAKE = 100.0
ENTRY_S = (2, 5, 15, 30, 60)
EXIT_S = (120, 300, 900)
STOPS = ("origin", "atr1")
TARGETS = (None, 1.0, 2.0)
SIGNALS = ("momentum", "fade", "surprise", "random")
MIN_MOVE_SPREADS = 2.0
MIN_TRADES = 150
OUT = REPORTS / "post_release"


def _mid(path: np.ndarray, row: int) -> float:
    return float((path[row, BC] + path[row, AC]) / 2) if 0 <= row < len(path) else np.nan


def _sim_row(args) -> list[dict]:
    r, z = args
    path = load_path(r["instrument"], r["event_id"])
    if path is None:
        return []
    pre = _mid(path, BEFORE - 1)
    if not np.isfinite(pre):
        return []
    spread = r["spread_normal"] if np.isfinite(r["spread_normal"]) else 0.0
    atr = pre * r["vol_atr5_rel_price"] / 1e4 if np.isfinite(r["vol_atr5_rel_price"]) else np.nan
    rng = np.random.default_rng(zlib.crc32(f"{r['event_id']}{r['instrument']}".encode()))
    out = []
    for e in ENTRY_S:
        now = _mid(path, BEFORE + e - 1)  # close of the second ending at T+e
        if not np.isfinite(now):
            continue
        move = now - pre
        sides = {"random": int(rng.choice([-1, 1]))}
        if abs(move) >= MIN_MOVE_SPREADS * spread and move != 0:
            sides["momentum"] = int(np.sign(move))
            sides["fade"] = -int(np.sign(move))
        if np.isfinite(z) and z != 0:
            sides["surprise_up"] = 1   # both sides simulated; orientation chosen per fold
            sides["surprise_dn"] = -1
        for sig, side in sides.items():
            for stop in STOPS:
                sd = max(abs(move), 3 * spread) if stop == "origin" else atr
                if not np.isfinite(sd) or sd <= 0:
                    continue
                for x in EXIT_S:
                    for t in TARGETS:
                        res = simulate_trade(path, r["instrument"], side, STAKE, sd, t * sd if t else None,
                                             exit_at_s=x, entry_offset_s=e)
                        if res.status in ("no_data", "infeasible"):
                            continue
                        out.append({"event_id": r["event_id"], "event": r["event"], "instrument": r["instrument"],
                                    "signal": sig, "side": side, "entry_s": e, "exit_s": x, "stop": stop,
                                    "target_r": t or 0.0, "move_spreads": abs(move) / spread if spread else np.nan,
                                    "surprise_z": z, "status": res.status,
                                    "r": res.pnl_conservative / STAKE, "hold_s": res.hold_s})
    return out


def simulate_all(workers: int = 4) -> pd.DataFrame:
    c = pd.read_csv(PROCESSED / "candles.csv")
    c = c[c.status.isin(["ok", "late_open"])]
    ev = load_events()
    # delayed releases can carry two reference months under one event_id (e.g. Dec 2025): keep the latest
    ev = ev.sort_values([c for c in ("release_utc", "reference_period") if c in ev]).drop_duplicates("event_id", keep="last")
    z = surprises(ev).set_index("event_id")
    zz = z.surprise_consensus.where(np.isfinite(z.surprise_consensus), np.nan)
    # consensus surprise is in raw units, proxy in z-units: use the sign only, prefer consensus
    zsign = np.sign(zz).fillna(np.sign(z.surprise_proxy_z))
    cols = ["event_id", "event", "instrument", "spread_normal", "vol_atr5_rel_price"]
    jobs = [(r, float(zsign.get(r["event_id"], np.nan))) for r in c[cols].to_dict("records")]
    with Pool(workers) as p:
        rows = [x for chunk in p.imap_unordered(_sim_row, jobs, chunksize=20) for x in chunk]
    t = pd.DataFrame(rows)
    t["date"] = pd.to_datetime(t.event_id.str[-10:])
    t["year"] = t.date.dt.year
    t["holdout"] = t.date >= pd.Timestamp(HOLDOUT_START)
    return t


def _orient(train: pd.DataFrame) -> dict:
    """Surprise orientation per (event, instrument): usd_sign, or learned on training rows for indices."""
    out = {}
    for (ev, inst), g in train[train.signal == "surprise_up"].groupby(["event", "instrument"]):
        s = INSTRUMENTS[inst]["usd_sign"]
        out[(ev, inst)] = s if s != 0 else (1 if (g.r * np.sign(g.surprise_z)).mean() >= 0 else -1)
    return out


def _resolve_surprise(t: pd.DataFrame, orient: dict) -> pd.DataFrame:
    s = t[t.signal.isin(["surprise_up", "surprise_dn"])]
    want = s.apply(lambda r: orient.get((r.event, r.instrument), 0) * int(np.sign(r.surprise_z)), axis=1)
    keep = s[want.to_numpy() == s.side.to_numpy()].assign(signal="surprise")
    return pd.concat([t[~t.signal.isin(["surprise_up", "surprise_dn"])], keep], ignore_index=True)


KEY = ["signal", "entry_s", "exit_s", "stop", "target_r"]


def config_table(t: pd.DataFrame) -> pd.DataFrame:
    g = t.groupby(KEY).r
    out = pd.DataFrame({"trades": g.size(), "mean_r": g.mean(), "win_rate": g.apply(lambda x: (x > 0).mean()),
                        "t_stat": g.apply(lambda x: x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan)})
    return out.reset_index().sort_values("mean_r", ascending=False)


def _best(train: pd.DataFrame, exclude=("random",)) -> dict | None:
    ct = config_table(train[~train.signal.isin(exclude)])
    ct = ct[ct.trades >= MIN_TRADES]
    return None if ct.empty else ct.iloc[0][KEY].to_dict()


def _pick(t: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    m = np.ones(len(t), bool)
    for k, v in cfg.items():
        m &= (t[k] == v).to_numpy()
    return t[m]


def walk_forward(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    pre = raw[~raw.holdout]
    folds, oos = [], []
    for y in sorted(pre.year.unique()):
        if y < FIRST_TEST_YEAR:
            continue
        train = pre[pre.year < y]
        o = _orient(train)
        cfg = _best(_resolve_surprise(train, o))
        if cfg is None:
            continue
        test = _pick(_resolve_surprise(pre[pre.year == y], o), cfg)
        oos.append(test.assign(fold=str(y)))
        folds.append({"fold": y, **cfg, **_stats(test)})
    o = _orient(pre)
    final_cfg = _best(_resolve_surprise(pre, o))
    hold = _pick(_resolve_surprise(raw[raw.holdout], o), final_cfg)
    oos.append(hold.assign(fold="holdout"))
    folds.append({"fold": "holdout", **final_cfg, **_stats(hold)})
    return pd.DataFrame(folds), pd.concat(oos, ignore_index=True), final_cfg


def _stats(t: pd.DataFrame) -> dict:
    n, k = len(t), int((t.r > 0).sum())
    return {"trades": n, "win_rate": round(k / n, 4) if n else None, "mean_r": round(float(t.r.mean()), 4) if n else None,
            "total_r": round(float(t.r.sum()), 2), "p_win_vs_coin": round(binomial_p_value(k, n), 4) if n else None}


def one_per_release(t: pd.DataFrame, train: pd.DataFrame) -> pd.DataFrame:
    """$100 per release: the instrument with the best mean R for that event in the training data."""
    best = train.groupby(["event", "instrument"]).r.mean().reset_index().sort_values("r", ascending=False)
    pick = best.drop_duplicates("event").set_index("event").instrument
    return t[t.instrument == t.event.map(pick)].sort_values("date")


def _md(df: pd.DataFrame) -> str:
    df = df.copy()
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        lines.append("| " + " | ".join("" if (isinstance(v, float) and not np.isfinite(v)) else
                                       (f"{v:.4g}" if isinstance(v, float) else str(v)) for v in r) + " |")
    return "\n".join(lines)


def run(workers: int = 4) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    raw = simulate_all(workers)
    folds, oos, cfg = walk_forward(raw)
    pre = raw[~raw.holdout]
    allc = config_table(_resolve_surprise(pre, _orient(pre)))
    oos.to_csv(OUT / "post_release_oos_trades.csv", index=False)
    allc.to_csv(OUT / "post_release_all_configs_in_sample.csv", index=False)

    wf = oos[oos.fold != "holdout"]
    hold = oos[oos.fold == "holdout"]
    by_event = oos.groupby("event").apply(lambda g: pd.Series(_stats(g))).reset_index()
    by_inst = oos.groupby("instrument").apply(lambda g: pd.Series(_stats(g))).reset_index()
    by_year = oos.groupby("fold").apply(lambda g: pd.Series(_stats(g))).reset_index()

    o = _orient(pre)
    plan_train = _pick(_resolve_surprise(pre, o), cfg)
    plan_hold = one_per_release(hold, plan_train)
    plan_wf = one_per_release(wf, plan_train)  # instrument choice uses all pre-holdout data: in-sample for these years
    plans = {}
    for label, t in (("holdout", plan_hold), ("walk_forward_years_instrument_choice_in_sample", plan_wf)):
        rs = t.r.tolist()
        plans[label] = {"releases": len(rs), "fixed": {k: v for k, v in replay(rs, 300, 100, "fixed").items() if k != "equity_curve"},
                        "withdraw": {k: v for k, v in replay(rs, 300, 100, "withdraw").items() if k != "equity_curve"}}

    rnd = config_table(pre[pre.signal == "random"])
    best_by_signal = allc.drop_duplicates("signal")
    res = {"final_config": cfg, "configs_tested": int(len(allc)), "walk_forward": _stats(wf), "holdout": _stats(hold),
           "plan": plans}
    (OUT / "post_release.json").write_text(json.dumps(res, indent=1, default=str))

    md = [
        "# Post-release strategy backtest (NFP / CPI / PPI only)",
        "",
        "Trades are entered AFTER the number is public, at the real ask (long) / bid (short) one second after the signal "
        "second, on 1-second Dukascopy paths. P&L is in R (1R = $100 risk). Ambiguous stop/target seconds count as stops.",
        "",
        f"Configurations tested: **{len(allc)}** (signals x entry x exit x stop x target). Selection: best mean R on earlier "
        f"years only (min {MIN_TRADES} trades). Holdout from {HOLDOUT_START} scored once.",
        "",
        "## Headline (measured, out-of-sample)",
        "",
        f"- Final config (chosen on all pre-holdout data): `{cfg}`",
        f"- Walk-forward {FIRST_TEST_YEAR}-2025H1: {_stats(wf)}",
        f"- Holdout: {_stats(hold)}",
        "",
        "## Walk-forward folds (config re-chosen each year from earlier years only)",
        "", _md(folds), "",
        "## Out-of-sample by event", "", _md(by_event), "",
        "## Out-of-sample by instrument", "", _md(by_inst), "",
        "## Best in-sample config per signal (pre-holdout, for orientation only - selection bias applies)", "",
        _md(best_by_signal.head(10)), "",
        "## Random-direction baseline (same entries/exits; shows the cost of spread and timing)", "",
        _md(rnd.head(5)), "",
        "## Your plan: $300 account, $100 per release, one instrument per release", "",
        "Instrument per event = best mean R in pre-holdout data under the final config.", "",
        "```json", json.dumps(plans, indent=1), "```", "",
        "## Limits",
        "",
        "- Fills assume execution at the quoted price one second after the signal second. Real release fills slip "
        "further; the random baseline and the spread already inside the bid/ask paths are the only cost model.",
        "- Surprise uses consensus where a pre-release snapshot exists, otherwise a proxy (actual vs mean of the last "
        "12 first prints). The proxy is not the market's expectation.",
        "- This repository's automated jobs cannot execute this live: Dukascopy publishes each hour of ticks about "
        "a minute after the hour ends, and GitHub Actions schedules are minute-granular and often delayed. "
        "Live use needs a real-time broker feed.",
    ]
    (OUT / "POST_RELEASE_BACKTEST.md").write_text("\n".join(md))
    return res
