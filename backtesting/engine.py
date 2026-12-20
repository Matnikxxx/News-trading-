"""Event-driven historical backtest of NFP / CPI / PPI first-minute predictions.

Pipeline
  1. dataset   : real first-minute candles + pre-release features (collectors/historical_data.py)
  2. compare   : every model in prediction/models.py on identical walk-forward folds (no holdout)
  3. select    : lowest mean walk-forward log loss among non-baseline models
  4. holdout   : selected model evaluated once on the untouched holdout period
  5. evidence  : reasoning, similar events, model disagreement for every OOS prediction
  6. trading   : exit-grid simulation on real 1 s bid/ask paths, account replay of the $300/$100 plan
  7. reports   : yearly/event/instrument/signal reports, research Markdown, dashboard JSON
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from backtesting import accuracy, performance, walk_forward
from collectors.economic_calendar import load_events
from config.settings import ALLOWED_EVENTS, PROCESSED, REPORTS
from intelligence.economic_analysis import build_fundamentals
from intelligence.global_news import news_features
from prediction import explain, models
from prediction.calibration import log_loss
from prediction.feature_engineering import build_matrix, feature_columns


VARIANTS = {"research": "candles.csv", "live": "candles_live.csv"}


def build_dataset(variant: str = "research") -> pd.DataFrame:
    events = load_events()
    candles = pd.read_csv(PROCESSED / VARIANTS[variant])
    candles = candles[candles.event.isin(ALLOWED_EVENTS)]
    fund = build_fundamentals(events)
    news = pd.DataFrame([{"event_id": e.event_id, **news_features(e.release_utc)} for e in events.itertuples()])
    return build_matrix(candles, fund, news)


def compare_models(m: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    rows, oos = [], {}
    for name, (_, groups) in models.MODELS.items():
        if groups and groups[0] == "news" and not [c for c in feature_columns(m, ["news"])]:
            rows.append({"model": name, "status": "untestable: no archived news before collection start"})
            continue
        wf = walk_forward.run(m, name)
        if wf.empty:
            continue
        oos[name] = wf
        b = wf[wf.direction.isin(["BULL", "BEAR"])]
        sc = accuracy.scorecard(wf)
        fold_acc = wf.groupby("fold").apply(lambda g: g.correct.mean(), include_groups=False)
        rows.append({"model": name, "status": "ok", "log_loss": round(log_loss(b.p_bull, b.direction == "BULL"), 4),
                     "brier": sc.get("brier_all"), "accuracy_traded": sc["accuracy"], "trades": sc["trades"],
                     "coverage": round(sc["trades"] / max(1, sc["predictions"]), 3),
                     "p_value": sc["p_value_vs_coinflip"], "folds_beating_50pct": int((fold_acc > 0.5).sum()),
                     "folds": int(fold_acc.notna().sum())})
    return pd.DataFrame(rows), oos


def select(comp: pd.DataFrame) -> str:
    ok = comp[(comp.status == "ok") & ~comp.model.str.startswith("baseline")]
    return ok.sort_values(["log_loss", "accuracy_traded"], ascending=[True, False]).model.iloc[0]


def add_evidence(final: pd.DataFrame, m: pd.DataFrame, preds: dict, oos: dict) -> pd.DataFrame:
    probs = pd.DataFrame({k: v.set_index(["event_id", "instrument"]).p_bull for k, v in oos.items()
                          if not k.startswith("baseline")})
    disagree = probs.std(axis=1).rename("model_disagreement")
    final = final.join(disagree, on=["event_id", "instrument"])
    ev = []
    for _, row in final.iterrows():
        p = preds.get(row.fold)
        train = m[m.release_utc < row.release_utc - pd.Timedelta(days=1)]
        risks, inval = explain.risks_and_invalidation(row, row)
        ev.append(json.dumps({
            "top_features": p.contributions(pd.DataFrame([row])) if p else [],
            "technical_levels": explain.technical_levels(row),
            "fundamental": explain.fundamental_text(row),
            "similar_events": explain.similar_events(row, train),
            "risks": risks, "invalidation": inval}, default=float))
    final["evidence"] = ev
    return final


def run(variant: str = "research", fast: bool = False) -> dict:
    """variant research = features up to the release minute (needs a real-time feed);
    variant live = features cut 30 min before release (what the scheduled GitHub job can see)."""
    from learning.research_memory import read_memory
    print("[backtest] research memory:", read_memory())  # prior lessons/hypotheses inform, never auto-change, the run
    m = build_dataset(variant)
    comp, oos = compare_models(m) if not fast else (pd.DataFrame(), {})
    best = select(comp) if len(comp) else "logreg"
    final, preds = walk_forward.run(m, best, include_holdout=True, keep_predictors=True)
    final = add_evidence(final, m, preds, oos)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    sfx = "" if variant == "research" else "_live"
    keep = [c for c in final.columns if not c.startswith(("ctx_inst_", "ctx_ev_")) and not c.endswith("_x_or")]
    final[keep].to_csv(PROCESSED / f"predictions_oos{sfx}.csv", index=False)
    comp.to_csv(PROCESSED / f"model_comparison{sfx}.csv", index=False)
    if variant == "live":
        from backtesting.yearly_reports import dump_json, md_table
        wf, ho = final[final.fold != "holdout"], final[final.fold == "holdout"]
        live = {"model": best, "walk_forward": accuracy.scorecard(wf), "holdout": accuracy.scorecard(ho) if len(ho) else None,
                "yearly": accuracy.grouped(final, "year").to_dict("records"), "models": comp.to_dict("records")}
        (REPORTS / "LIVE_VARIANT_BACKTEST.md").write_text(
            "# Live-executable variant (features cut 30 min before release)\n\nThis is what the scheduled GitHub "
            "prediction job can actually compute (Dukascopy publishes each hour of ticks ~1 min after it ends).\n\n"
            + md_table(accuracy.grouped(final, "year")[["year", "trades", "correct", "incorrect", "dojis", "skipped", "accuracy", "p_value_vs_coinflip"]])
            + "\n## Models\n\n" + md_table(comp))
        dump_json("live_variant.json", live)
        return live
    for name, wf in oos.items():  # every model's OOS probabilities for research / disagreement
        wf[["event_id", "instrument", "fold", "p_bull", "signal", "correct"]].assign(model=name) \
            .to_csv(PROCESSED / f"oos_{name}.csv", index=False)
    trades = performance.simulate(final)
    trades.to_csv(PROCESSED / "trades.csv", index=False)
    from backtesting import yearly_reports
    return yearly_reports.generate(m, final, comp, best, trades)


def train_production(variant: str = "live") -> str:
    """Fit the selected model on all data (last 12 months = calibration) and register it."""
    from learning import model_registry
    from prediction.signal_generator import Predictor
    comp_p = PROCESSED / f"model_comparison{'' if variant == 'research' else '_live'}.csv"
    best = select(pd.read_csv(comp_p)) if comp_p.exists() else "logreg"
    m = build_dataset(variant)
    v0 = m.release_utc.max() - pd.DateOffset(years=1)
    p = Predictor(best).fit(m[m.release_utc < v0], m[m.release_utc >= v0])
    comp = pd.read_csv(comp_p) if comp_p.exists() else pd.DataFrame()
    metrics = comp[comp.model == best].to_dict("records")[0] if len(comp) and (comp.model == best).any() else {}
    vid = model_registry.register(best, models.MODELS[best][1], metrics,
                                  f"retrain on data to {m.release_utc.max():%Y-%m-%d} ({variant} features)",
                                  f"{m.release_utc.min():%Y-%m-%d}..{m.release_utc.max():%Y-%m-%d}")
    p.variant = variant
    model_registry.save_predictor(p, vid)
    return vid
