"""Write every required report from MEASURED out-of-sample results.

Each report states the period actually tested and separates measured results
(walk-forward folds, holdout) from hypothetical projections (Monte Carlo).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from backtesting import accuracy, performance
from config.settings import ALLOWED_EVENTS, DASHBOARD_DATA, HOLDOUT_START, REPORTS
from money_management.account_simulator import scenario_grid
from money_management.leverage import size_position
from prediction.calibration import reliability


def md_table(df: pd.DataFrame, floatfmt: str = "{:.4g}") -> str:
    if df is None or df.empty:
        return "_no rows_\n"
    cols = list(df.columns)
    fmt = lambda v: "" if v is None or (isinstance(v, float) and not np.isfinite(v)) else (floatfmt.format(v) if isinstance(v, float) else str(v))
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(lines) + "\n"


def _w(path, text):
    p = REPORTS / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (pd.Timestamp, datetime)):
        return o.isoformat()
    return o


def dump_json(name: str, obj) -> None:
    DASHBOARD_DATA.mkdir(parents=True, exist_ok=True)
    (DASHBOARD_DATA / name).write_text(json.dumps(_clean(obj), indent=1))


SCORE_COLS = ["events_evaluated", "predictions", "trades", "correct", "incorrect", "dojis", "skipped", "accuracy",
              "p_value_vs_coinflip", "BUY_accuracy", "SELL_accuracy", "SPIKE-UP_accuracy", "SPIKE-DOWN_accuracy",
              "spike_size_accuracy", "avg_confidence", "ece_traded", "brier_all", "avg_actual_range", "avg_predicted_range"]


def _period(df):
    return f"{df.release_utc.min():%Y-%m-%d} to {df.release_utc.max():%Y-%m-%d}" if len(df) else "none"


def generate(m: pd.DataFrame, final: pd.DataFrame, comp: pd.DataFrame, best: str, trades: pd.DataFrame) -> dict:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    wf, ho = final[final.fold != "holdout"], final[final.fold == "holdout"]
    final = final.assign(segment=np.where(final.fold == "holdout", "holdout", "walk-forward"))
    head = (f"_Generated {now}. Model: **{best}**. Measured out-of-sample results only. Walk-forward: {_period(wf)}. "
            f"Holdout (untouched until final evaluation, from {HOLDOUT_START}): {_period(ho)}. "
            f"Data collected: {_period(m)}._\n\n")

    # 1-2 yearly
    yearly = accuracy.grouped(final, "year")
    _w("yearly/YEARLY_ACCURACY.md", "# Yearly first-minute prediction accuracy\n\n" + head +
       "Years before the first walk-forward test year are training-only and have no out-of-sample predictions.\n\n" +
       md_table(yearly[["year"] + SCORE_COLS]) + "\n## By year and event\n\n" +
       md_table(pd.concat([accuracy.grouped(g, "event").assign(year=y) for y, g in final.groupby("year")])
                [["year", "event", "trades", "correct", "incorrect", "dojis", "skipped", "accuracy"]]))
    # 3 event reports + detailed records
    ev_tab = accuracy.grouped(final, "event")
    for ev in ALLOWED_EVENTS:
        g = final[final.event == ev]
        if g.empty:
            continue
        _w(f"events/{ev}_PREDICTION_REPORT.md", f"# {ev} prediction report\n\n" + head +
           "## Overall\n\n" + md_table(accuracy.grouped(g, "segment")[["segment"] + SCORE_COLS]) +
           "\n## By year\n\n" + md_table(accuracy.grouped(g, "year")[["year"] + SCORE_COLS[:8]]) +
           "\n## By instrument\n\n" + md_table(accuracy.grouped(g, "instrument")[["instrument"] + SCORE_COLS[:8]]))
    rec_cols = ["event_id", "event", "instrument", "release_utc", "fold", "signal", "confidence", "p_bull", "p_spike",
                "p_doji", "direction", "correct", "open", "high", "low", "close", "body", "range", "expected_range",
                "expected_body", "y_spike", "model_disagreement", "evidence"]
    final[[c for c in rec_cols if c in final]].to_csv(REPORTS / "events" / "EVENT_RECORDS.csv", index=False)
    # 6 instruments, 7 signals
    inst = accuracy.grouped(final, "instrument")
    _w("instruments/INSTRUMENT_PERFORMANCE.md", "# Instrument performance\n\n" + head + md_table(inst[["instrument"] + SCORE_COLS]))
    sig = final[final.signal != "NO TRADE"].groupby("signal").agg(
        count=("correct", "size"), scored=("correct", "count"), accuracy=("correct", "mean"),
        avg_conf=("confidence", "mean"), spike_realised=("y_spike", "mean")).reset_index()
    _w("SIGNAL_PERFORMANCE.md", "# BUY / SELL / SPIKE performance\n\n" + head +
       "`accuracy` = direction correct (dojis excluded). `spike_realised` = share of those calls where the candle "
       "actually exceeded the instrument's spike threshold.\n\n" + md_table(sig))
    # 8 models, 9 walk-forward
    _w("MODEL_COMPARISON.md", "# Model comparison (identical walk-forward folds, holdout excluded)\n\n" + head +
       "Selection rule: lowest walk-forward log loss among non-baseline models. Baselines show what 'no skill' scores.\n\n" + md_table(comp))
    fold_tab = accuracy.grouped(final, "fold")
    _w("WALK_FORWARD_VALIDATION.md", "# Walk-forward validation\n\n" + head +
       "Each fold trains on all releases before the previous year, calibrates on the previous year, tests on the year.\n\n" +
       md_table(fold_tab[["fold"] + SCORE_COLS[:12]]))
    rel = reliability(final[final.correct.notna()].confidence, final[final.correct.notna()].correct)
    _w("CALIBRATION.md", "# Confidence calibration (traded, out-of-sample)\n\n" + head + md_table(rel) +
       "\n## By event\n\n" + md_table(pd.concat([reliability(g[g.correct.notna()].confidence, g[g.correct.notna()].correct).assign(event=e)
                                              for e, g in final.groupby("event")])))

    # 10-12 money management, leverage, equity curves
    cfg = performance.config_summary(trades) if len(trades) else pd.DataFrame()
    plan = performance.user_plan(trades) if len(trades) else {}
    grid = scenario_grid()
    ex = trades[(trades.stop == "exp_range") & trades.target_r.isna() & (trades.exit_s == 60)] if len(trades) else pd.DataFrame()
    lev_rows = []
    for inst_name, g in (ex.groupby("instrument") if len(ex) else []):
        r = final[(final.instrument == inst_name)].iloc[-1]
        sd = float(g.stop_dist.median())
        s1 = size_position(inst_name, float(r.pre_price), 100, sd, "risk", 1000, 300)
        s2 = size_position(inst_name, float(r.pre_price), 100, sd, "margin", 1000, 300)
        losses = g[g.pnl_conservative < 0].pnl_conservative
        lev_rows.append({"instrument": inst_name, "price": float(r.pre_price), "median_stop_dist": sd,
                         "risk_units": s1.units, "risk_margin_usd": s1.margin, "risk_notional_usd": s1.notional,
                         "margin_mode_units": s2.units, "margin_mode_stop_dist": s2.stop_dist,
                         "margin_mode_notional": s2.notional,
                         "worst_measured_loss_usd": float(losses.min()) if len(losses) else None,
                         "losses_over_stake": int((losses < -100.5).sum())})
    _w("money_management/MONEY_MANAGEMENT.md", "# Money management simulation\n\n" + head +
       "## Measured: exit grid on real 1-second bid/ask paths ($100 risk per trade, every traded instrument)\n\n"
       "Ambiguous outcomes (stop and target in the same second) are counted as stops (conservative).\n\n" +
       md_table(cfg.head(25)) +
       "\n## Measured: your plan ($300 account, $100 per release, best-confidence instrument per release, 5-minute max hold)\n\n"
       "```json\n" + json.dumps(_clean({k: {kk: (vv if kk != "fixed" else {x: y for x, y in vv.items() if x != "equity_curve"})
                                          for kk, vv in v.items() if kk in ("trades", "fixed", "outcomes")} for k, v in plan.items()}), indent=1) +
       "\n```\n\n## HYPOTHETICAL projections (Monte Carlo, independent outcomes, 36 releases)\n\n"
       "Not results. Shows what the plan needs to be viable.\n\n" + md_table(grid))
    _w("money_management/LEVERAGE_AND_RISK.md", "# Leverage and risk (hypothetical 1:1000)\n\n" + head +
       "risk mode: $100 is the planned max loss (stop sized to it). margin mode: $100 is posted margin; the stop "
       "distance needed to cap the loss at $100 is shown - usually far tighter than news noise.\n\n" + md_table(pd.DataFrame(lev_rows)))
    curves = {k: v["fixed"]["equity_curve"] for k, v in plan.items()}

    # 13-15 failed predictions, learning, data quality
    from learning import error_analysis, research_memory
    failures = error_analysis.analyse(final)
    dq = data_quality(m)
    _w("DATA_QUALITY.md", "# Data quality\n\n" + head + md_table(dq))
    summary = {
        "generated": now, "model": best, "walk_forward_period": _period(wf), "holdout_period": _period(ho),
        "overall_walk_forward": accuracy.scorecard(wf), "holdout": accuracy.scorecard(ho) if len(ho) else None,
        "yearly": yearly.to_dict("records"), "by_event": ev_tab.to_dict("records"), "by_instrument": inst.to_dict("records"),
        "signals": sig.to_dict("records"), "models": comp.to_dict("records"),
        "calibration": rel.to_dict("records"), "exit_grid_top": cfg.head(15).to_dict("records") if len(cfg) else [],
        "user_plan": {k: {kk: vv for kk, vv in v.items()} for k, v in plan.items()},
        "scenario_grid": grid.to_dict("records"), "leverage": lev_rows, "equity_curves": curves,
        "data_quality": dq.to_dict("records"),
    }
    research_memory.write_research(summary, final, failures, m)
    _w("RESEARCH_REPORT_10Y.md", research_memory.master_report(summary))
    dump_json("summary.json", summary)
    events_json = final[[c for c in rec_cols if c in final]].copy()
    events_json["release_utc"] = events_json.release_utc.astype(str)
    dump_json("history.json", events_json.to_dict("records"))
    return summary


def data_quality(m: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (ev, inst), g in m.groupby(["event", "instrument"]):
        rows.append({"event": ev, "instrument": inst, "releases": len(g), "first": f"{g.release_utc.min():%Y-%m}",
                     "last": f"{g.release_utc.max():%Y-%m}", "ok": int((g.status == "ok").sum()),
                     "late_open": int((g.status == "late_open").sum()), "missing": int((g.status == "missing").sum()),
                     "dojis": int((g.direction == "DOJI").sum()), "median_ticks_1st_min": float(g.ticks.median()),
                     "median_first_tick_lag_s": float(g.first_tick_lag_s.median()),
                     "median_spread_release_x_normal": float((g.spread_release / g.spread_normal).median())})
    return pd.DataFrame(rows)
