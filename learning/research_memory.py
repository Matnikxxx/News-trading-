"""Persistent research memory: Markdown files in research/ regenerated from measured evidence.

Rules
  * Only measured numbers are written. A rule is labelled PROVEN only when it passed an
    out-of-sample test with p < 0.05 after multiple-testing correction; everything else is
    an OBSERVATION or HYPOTHESIS.
  * read_memory() is called before new backtests/strategy changes: it returns prior lessons,
    tested hypotheses and the production version so work is not repeated or over-optimised.
  * Scope: NFP, CPI, PPI only. No other release gets a strategy file.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from config.settings import ALLOWED_EVENTS, PROCESSED, RESEARCH
from learning import model_registry
from money_management.risk_analysis import binomial_p_value


def md(df: pd.DataFrame) -> str:
    from backtesting.yearly_reports import md_table
    return md_table(df)


def _w(name: str, body: str) -> None:
    RESEARCH.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    (RESEARCH / name).write_text(body.rstrip() + f"\n\n---\n_Regenerated from measured data on {stamp}. "
                                 "Do not hand-edit numbers; add qualitative notes under 'Notes'._\n", encoding="utf-8")


def read_memory() -> dict:
    reg = model_registry.load()
    lessons = (RESEARCH / "LEARNED_LESSONS.md").read_text() if (RESEARCH / "LEARNED_LESSONS.md").exists() else ""
    return {"production": reg.get("production"), "hypotheses_tested": len(reg.get("hypotheses", {})),
            "versions": len(reg.get("versions", [])), "lessons_chars": len(lessons)}


def univariate(m: pd.DataFrame, prefixes: tuple[str, ...]) -> pd.DataFrame:
    """In-sample descriptive test: does sign(feature) agree with candle direction?"""
    d = m[m.direction.isin(["BULL", "BEAR"])]
    y = np.where(d.direction == "BULL", 1, -1)
    cols = [c for c in d.columns if c.startswith(prefixes) and not c.endswith("_x_or") and c not in ("pa_bars", "pa_stale_min")]
    rows = []
    for c in cols:
        x = pd.to_numeric(d[c], errors="coerce").to_numpy()
        ok = np.isfinite(x)
        if ok.sum() < 30:
            continue
        ref = 0.0 if np.nanmin(x) < 0 else np.nanmedian(x)
        s = np.sign(x - ref)
        use = ok & (s != 0)
        n = int(use.sum())
        if n < 30:
            continue
        hit = float((s[use] == y[use]).mean())
        k = int(round(max(hit, 1 - hit) * n))
        rows.append({"feature": c, "n": n, "hit_rate_sign": round(hit, 4), "best_orientation": "with" if hit >= 0.5 else "against",
                     "edge": round(abs(hit - 0.5), 4), "p_two_sided": round(min(1.0, 2 * binomial_p_value(k, n)), 4),
                     "reference": "zero" if ref == 0 else "median"})
    out = pd.DataFrame(rows)
    if len(out):
        out["bonferroni_sig"] = out.p_two_sided < 0.05 / len(out)
        out = out.sort_values("p_two_sided")
    return out


def _load_csv(name):
    p = PROCESSED / name
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def _strategy_doc(ev: str, summary: dict, final: pd.DataFrame, m: pd.DataFrame) -> str:
    from backtesting import accuracy
    g, gm = final[final.event == ev], m[m.event == ev]
    if g.empty:
        return f"# {ev} strategy research\n\nNo out-of-sample predictions yet (data not collected).\n"
    sc = accuracy.scorecard(g[g.fold != "holdout"])
    ho = accuracy.scorecard(g[g.fold == "holdout"]) if (g.fold == "holdout").any() else None
    base = gm[gm.direction.isin(["BULL", "BEAR"])].groupby("instrument").agg(
        releases=("direction", "size"), bull_rate=("direction", lambda s: round((s == "BULL").mean(), 3)),
        median_range=("range", "median"), median_abs_body=("abs_body", "median"),
        spike_threshold_latest=("spike_thr", "last")).reset_index()
    per_inst = accuracy.grouped(g, "instrument")[["instrument", "trades", "correct", "incorrect", "dojis", "accuracy", "p_value_vs_coinflip"]]
    per_year = accuracy.grouped(g, "year")[["year", "trades", "correct", "incorrect", "accuracy"]]
    trades = _load_csv("trades.csv")
    tr = trades[(trades.event == ev)] if len(trades) else trades
    best_exit = pd.DataFrame()
    if len(tr):
        from backtesting.performance import config_summary
        best_exit = config_summary(tr).head(8)[["stop", "target_r", "exit_s", "trades", "win_rate", "total_pnl", "expectancy", "profit_factor"]]
    edge = sc.get("p_value_vs_coinflip") is not None and sc["p_value_vs_coinflip"] < 0.05 and (sc.get("accuracy") or 0) > 0.5
    verdict = ("Walk-forward accuracy is statistically above 50% (one-sided binomial p < 0.05). Treat as a CANDIDATE edge "
               "until the holdout confirms it." if edge else
               "No statistically significant directional edge in walk-forward testing. No rule is promoted to PROVEN.")
    ho_txt = (f"Holdout: {ho['trades']} trades, accuracy {ho['accuracy']}, p={ho['p_value_vs_coinflip']}." if ho else "Holdout: no releases yet.")
    return (f"# {ev} strategy research\n\nScope: first one-minute candle after the official {ev} release "
            f"(08:30 ET). Model: {summary['model']}.\n\n## Verdict\n\n{verdict}\n\n"
            f"Walk-forward: {sc['trades']} trades, {sc['correct']} correct, {sc['incorrect']} incorrect, {sc['dojis']} dojis, "
            f"{sc['skipped']} skipped (NO TRADE); accuracy {sc['accuracy']}, p={sc['p_value_vs_coinflip']}. {ho_txt}\n\n"
            f"## How the first minute behaves (all collected releases, descriptive)\n\n{md(base)}\n"
            f"## Out-of-sample accuracy by instrument\n\n{md(per_inst)}\n## By year\n\n{md(per_year)}\n"
            f"## Best exit configurations for {ev} (measured, $100 risk/trade, conservative ambiguity)\n\n{md(best_exit)}\n"
            "## Supporting inputs used (never predicted)\n\n" +
            {"NFP": "ADP private employment, initial and continuing jobless claims, JOLTS openings, 2y yield, broad USD, VIX, latest CPI print.",
             "CPI": "Latest PPI print, WTI crude, retail gasoline, 5y breakevens, 2y yield, broad USD, VIX.",
             "PPI": "Latest CPI print, WTI crude, PPI all-commodities, 2y yield, broad USD, VIX."}[ev] +
            "\n\n## Notes\n\n_(qualitative observations go here)_\n")


def write_research(summary: dict, final: pd.DataFrame, failures: dict, m: pd.DataFrame) -> None:
    from backtesting import accuracy
    from collectors.economic_calendar import load_events
    from intelligence.market_expectations import relevance

    for ev in ALLOWED_EVENTS:
        _w(f"{ev}_STRATEGY.md", _strategy_doc(ev, summary, final, m))
    wf = summary["overall_walk_forward"]
    ev_tab = accuracy.grouped(final, "event")[["event", "trades", "correct", "incorrect", "dojis", "skipped", "accuracy", "p_value_vs_coinflip"]]
    plan = summary.get("user_plan", {})
    plan_txt = "\n".join(f"- {k}: {v['trades']} trades, final balance ${v['fixed']['final_balance']}, net ${v['fixed']['net_profit']}, "
                         f"max drawdown {v['fixed']['max_drawdown_pct']}%, depleted={v['fixed']['depleted']}" for k, v in plan.items())
    _w("COMBINED_NEWS_STRATEGY.md",
       "# Combined NFP + CPI + PPI strategy\n\n"
       f"Model {summary['model']}. Walk-forward {summary['walk_forward_period']}; holdout {summary['holdout_period']}.\n\n"
       f"Overall walk-forward: {wf['trades']} trades, accuracy {wf['accuracy']}, p={wf['p_value_vs_coinflip']}, "
       f"skipped {wf['skipped']}.\n\n{md(ev_tab)}\n## Your $300 / $100-per-release plan (measured replay)\n\n{plan_txt or '_no trades_'}\n\n"
       "## Operating rules (current)\n\n1. Predict every NFP, CPI and PPI release; trade only when calibrated confidence >= the "
       "validation-chosen threshold, otherwise NO TRADE.\n2. One allocation per release: the instrument with the highest pre-release confidence.\n"
       "3. Sizing: the allocation is the maximum planned loss (stop-based sizing), never the margin.\n"
       "4. No other economic release is traded.\n\n## Notes\n\n")

    pa = univariate(m, ("pa_", "vol_", "ta_"))
    ict = univariate(m, ("ict_", "liq_", "ms_"))
    note = ("In-sample descriptive screen over all collected releases. `bonferroni_sig` marks features significant after "
            "correcting for the number of features tested. Out-of-sample group tests are in BACKTEST_FINDINGS.md.\n\n")
    _w("PRICE_ACTION_RULES.md", "# Price action and indicator research\n\n" + note + md(pa) +
       "\n## Proven rules\n\n" + ("\n".join(f"- {r.feature}: hit {r.hit_rate_sign} ({r.best_orientation}), n={r.n}" for r in pa[pa.bonferroni_sig].itertuples())
                                   if len(pa) and pa.bonferroni_sig.any() else "None. No price-action feature passed the corrected significance test.") + "\n")
    _w("ICT_SMC_RESEARCH.md", "# ICT / Smart-Money concept research\n\nConcepts implemented in analysis/ict_smc.py, "
       "liquidity.py, market_structure.py (FVG, IFVG, BPR, order/breaker/mitigation blocks, premium/discount, OTE, Judas swing, "
       "Power of Three, PDH/PDL, PWH/PWL, Asia/London ranges, equal highs/lows, sweeps, BOS/CHoCH, displacement). "
       "None is assumed to work.\n\n" + note + md(ict) +
       "\n## Verdict\n\n" + ("Significant after correction: " + ", ".join(ict[ict.bonferroni_sig].feature)
                              if len(ict) and ict.bonferroni_sig.any() else "No ICT/SMC feature showed a significant relationship with the first-minute direction after correction.") + "\n")
    news = _load_csv("news_status.csv")
    _w("GLOBAL_NEWS_ANALYSIS.md", "# Global news analysis\n\nSources: Federal Reserve press releases and speeches RSS, BLS latest releases RSS "
       "(collector: collectors/news_collector.py). Themes: geopolitics, trade, banking stress, energy, Fed tone.\n\n"
       "Historical limitation: no free archive provides timestamped news for 2017-2026, so news features start when "
       "collection started; the news-only model is reported as untestable for earlier years rather than faked.\n\n" + md(news))
    try:
        rel = relevance(m, load_events())
    except Exception as e:  # research doc must still be written
        rel = pd.DataFrame([{"error": str(e)[:200]}])
    _w("ECONOMIC_SURPRISE_RESEARCH.md", "# Economic surprise research (event-to-instrument relevance)\n\n"
       "Surprise = actual - consensus where a pre-release consensus snapshot exists; otherwise a labelled PROXY "
       "(actual vs mean of the previous 12 first prints, in standard deviations). Post-release research only - "
       "the actual value is never a prediction input.\n\n`up_when_hot` = share of releases where a hotter-than-expected print "
       "coincided with a bullish candle. `relevance` = |up_when_hot - 0.5| * 2.\n\n" + md(rel))
    reg = final.assign(vol_regime=np.where(pd.to_numeric(final.vol_atr5_rel_price, errors="coerce") >
                                           pd.to_numeric(final.vol_atr5_rel_price, errors="coerce").median(), "high_vol", "low_vol"),
                       trend_regime=pd.to_numeric(final.ms_trend_1h, errors="coerce").map({1: "uptrend", -1: "downtrend", 0: "mixed"}))
    _w("MARKET_REGIME_RESEARCH.md", "# Market regime research (out-of-sample)\n\n## Volatility regime\n\n" +
       md(accuracy.grouped(reg, "vol_regime")[["vol_regime", "trades", "correct", "incorrect", "accuracy", "p_value_vs_coinflip"]]) +
       "\n## 1h structure regime\n\n" + md(accuracy.grouped(reg.dropna(subset=["trend_regime"]), "trend_regime")
                                          [["trend_regime", "trades", "correct", "incorrect", "accuracy", "p_value_vs_coinflip"]]))
    pat, fail = failures.get("patterns", pd.DataFrame()), failures.get("failures", pd.DataFrame())
    _w("FAILED_PREDICTIONS.md", f"# Failed predictions\n\n{len(fail)} wrong directional calls out-of-sample.\n\n"
       "## Failure patterns (flag present vs absent)\n\n" + md(pat) + "\n## Most recent 60 failures\n\n" + md(fail.tail(60)))
    lessons = []
    for r in pat.itertuples() if len(pat) else []:
        if r.n_with_flag >= 30 and abs(r.gap) >= 0.05:
            lessons.append(f"- OBSERVATION: when `{r.flag}` is present accuracy is {r.accuracy_with_flag} vs {r.accuracy_without} "
                           f"without (n={r.n_with_flag}). HYPOTHESIS to test out-of-sample: filter or flip on `{r.flag}`.")
    ablation = _load_csv("ablation.csv")
    _w("LEARNED_LESSONS.md", "# Learned lessons\n\nLessons are observations from many events, never from a single loss. A lesson "
       "changes production only after passing the improvement engine's out-of-sample test (see MODEL_CHANGELOG.md).\n\n" +
       ("\n".join(lessons) or "- No failure pattern with >= 30 cases and a >= 5 point accuracy gap yet.") + "\n")
    reg_ = model_registry.load()
    _w("MODEL_CHANGELOG.md", "# Model changelog\n\n## Versions\n\n" + md(pd.DataFrame(reg_["versions"]).drop(columns=["metrics"], errors="ignore")) +
       "\n## Hypotheses tested (ablation, paired bootstrap on walk-forward log loss, holdout excluded)\n\n" + md(ablation))
    go = _load_csv("group_only.csv")
    comp = pd.DataFrame(summary["models"])
    _w("BACKTEST_FINDINGS.md", "# Backtest findings\n\n" + master_report(summary) +
       "\n## Feature families alone vs prior baseline (out-of-sample)\n\n" + md(go) + "\n## Models\n\n" + md(comp))
    _w("MASTER_STRATEGY.md", "# Master strategy (NFP, CPI, PPI only)\n\n" + master_report(summary) +
       "\nSee COMBINED_NEWS_STRATEGY.md and the per-event strategy files.\n")


def master_report(s: dict) -> str:
    wf, ho = s["overall_walk_forward"], s.get("holdout") or {}
    yr = pd.DataFrame(s["yearly"])
    cols = [c for c in ("year", "trades", "correct", "incorrect", "dojis", "skipped", "accuracy", "p_value_vs_coinflip") if c in yr]
    return (f"## Headline (measured)\n\n- Model: {s['model']}\n- Walk-forward period: {s['walk_forward_period']}\n"
            f"- Walk-forward: {wf.get('trades')} trades, {wf.get('correct')} correct, {wf.get('incorrect')} incorrect, "
            f"accuracy {wf.get('accuracy')}, p vs coin flip {wf.get('p_value_vs_coinflip')}\n"
            f"- Holdout {s['holdout_period']}: {ho.get('trades')} trades, accuracy {ho.get('accuracy')}, p {ho.get('p_value_vs_coinflip')}\n\n"
            f"### Yearly\n\n{md(yr[cols]) if len(yr) else '_none_'}\n")
