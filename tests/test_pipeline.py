"""End-to-end run of backtest -> reports -> research docs -> dashboard JSON on RANDOM data in a temp dir.

Purpose: prove the whole pipeline executes, and that on pure noise it does NOT report an edge
(guards against leakage: a leaking pipeline would score far above 50% on random outcomes)."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    import backtesting.engine as engine
    import backtesting.yearly_reports as yr
    import collectors.consensus as cons
    import collectors.economic_calendar as cal
    import collectors.historical_data as hd
    import collectors.news_collector as nc
    import intelligence.economic_analysis as ea
    import learning.model_registry as reg
    import learning.research_memory as rm
    d = {k: tmp_path / k for k in ("processed", "reports", "research", "dash", "econ", "news", "models")}
    for p in d.values():
        p.mkdir()
    for mod, attr, key in [(engine, "PROCESSED", "processed"), (engine, "REPORTS", "reports"), (yr, "REPORTS", "reports"),
                           (yr, "DASHBOARD_DATA", "dash"), (rm, "PROCESSED", "processed"), (rm, "RESEARCH", "research"),
                           (hd, "PROCESSED", "processed"), (cal, "ECON", "econ"), (ea, "ECON", "econ"), (cons, "ECON", "econ"),
                           (nc, "NEWS", "news"), (reg, "MODELS", "models")]:
        monkeypatch.setattr(mod, attr, d[key])
    monkeypatch.setattr(hd, "PATHS", d["processed"] / "paths")
    monkeypatch.setattr(reg, "REG", d["models"] / "registry.json")
    return d


def _make_random_data(d, insts=("EURUSD", "XAUUSD")):
    rng = np.random.default_rng(42)
    rel = []
    for y in range(2017, 2027):
        for mth in range(1, 13):
            for ev, day in (("NFP", 5), ("CPI", 12), ("PPI", 14)):
                rel.append((ev, pd.Timestamp(f"{y}-{mth:02d}-{day} 13:30", tz="UTC")))
    rel = [r for r in rel if r[1] < pd.Timestamp("2026-12-01", tz="UTC")]
    events = pd.DataFrame({"event": [e for e, _ in rel], "release_utc": [t.isoformat() for _, t in rel],
                           "actual": rng.normal(0.2, 0.2, len(rel)).round(1)})
    events["event_id"] = events.event + "_" + events.release_utc.str[:10]
    events.to_csv(d["econ"] / "events.csv", index=False)
    rows = []
    (d["processed"] / "paths").mkdir(exist_ok=True)
    for (ev, t), eid in zip(rel, events.event_id):
        for inst in insts:
            px = 1.1 if inst == "EURUSD" else 2000.0
            s = px * 5e-4
            o = px
            path = (px + np.cumsum(rng.normal(0, s / 10, 930))).astype(np.float32)
            p6 = np.column_stack([path + s / 20, path - s / 20, path, path + s / 10, path + s / 20, path + s / 10 * 0.9])
            (d["processed"] / "paths" / inst).mkdir(exist_ok=True)
            np.save(d["processed"] / "paths" / inst / f"{eid}.npy", p6.astype(np.float32))
            c = float(path[89])
            o = float(path[30])
            body = c - o
            rows.append({"event_id": eid, "event": ev, "instrument": inst, "release_utc": t.isoformat(), "status": "ok",
                         "open": o, "high": float(path[30:90].max()), "low": float(path[30:90].min()), "close": c,
                         "body": body, "abs_body": abs(body), "range": float(path[30:90].max() - path[30:90].min()),
                         "direction": "BULL" if body > 0 else "BEAR", "ticks": 500, "first_tick_lag_s": 0.1,
                         "spread_normal": s / 20, "spread_release": s / 5, "pre_price": float(path[29]), "pa_bars": 400,
                         "vol_atr5_rel_price": 5.0, "pa_ret_15m": rng.normal(), "pa_ret_60m": rng.normal(),
                         "ms_trend_1h": int(rng.integers(-1, 2)), "liq_sweep_net": int(rng.integers(-1, 2)),
                         "ict_judas": int(rng.integers(-1, 2)), "ta_rsi5": rng.uniform(20, 80), "vol_compression": rng.uniform(0.3, 2)})
    pd.DataFrame(rows).to_csv(d["processed"] / "candles.csv", index=False)
    pd.DataFrame(rows).to_csv(d["processed"] / "candles_live.csv", index=False)


def test_full_pipeline_on_noise_reports_no_edge(sandbox):
    from backtesting import engine
    _make_random_data(sandbox)
    s = engine.run("research")
    wf = s["overall_walk_forward"]
    assert wf["predictions"] > 300
    if wf["accuracy"] is not None and wf["trades"] >= 100:
        assert 0.38 < wf["accuracy"] < 0.62, "pipeline found an 'edge' in random data -> leakage"
    for f in ("yearly/YEARLY_ACCURACY.md", "events/NFP_PREDICTION_REPORT.md", "MODEL_COMPARISON.md",
              "WALK_FORWARD_VALIDATION.md", "money_management/MONEY_MANAGEMENT.md", "DATA_QUALITY.md", "RESEARCH_REPORT_10Y.md"):
        assert (sandbox["reports"] / f).exists(), f
    docs = {p.name for p in sandbox["research"].glob("*.md")}
    assert {"NFP_STRATEGY.md", "CPI_STRATEGY.md", "PPI_STRATEGY.md", "COMBINED_NEWS_STRATEGY.md"} <= docs
    assert not any(x in docs for x in ("FOMC_STRATEGY.md", "PCE_STRATEGY.md"))   # scope restriction
    summ = json.loads((sandbox["dash"] / "summary.json").read_text())
    assert summ["holdout"] is not None and summ["user_plan"]
    hist = json.loads((sandbox["dash"] / "history.json").read_text())
    assert {r["event"] for r in hist} <= {"NFP", "CPI", "PPI"}
    vid = engine.train_production("live")
    assert vid.startswith("v001")


def test_improvement_engine_on_noise(sandbox):
    from backtesting.engine import build_dataset
    from learning import improvement_engine as ie
    _make_random_data(sandbox, insts=("EURUSD",))
    m = build_dataset()
    abl = ie.test_ablations(m)
    assert len(abl) and not abl.verdict.str.startswith("ACCEPT").all()
    again = ie.test_ablations(m)          # no new data -> hypotheses are not re-optimised
    assert again.status.str.startswith("skipped").all()
    go = ie.group_only(m)
    assert set(go.verdict) <= {"beats prior", "worse than prior", "no measurable signal"}


def test_paper_trading_execution(tmp_path, monkeypatch):
    from paper_trading import execution as ex
    from tests.test_core import _path
    monkeypatch.setattr(ex, "TRADES", tmp_path / "t.jsonl")
    monkeypatch.setattr(ex, "PORTFOLIO", tmp_path / "p.json")
    monkeypatch.setattr(ex, "PREDICTIONS", tmp_path)
    rel = pd.Timestamp("2024-01-05 13:30", tz="UTC")
    recs = [{"prediction_id": f"NFP_2024-01-05:{i}", "event_id": "NFP_2024-01-05", "instrument": i, "release_utc": rel.isoformat(),
             "created_utc": (rel - pd.Timedelta(minutes=20)).isoformat(), "signal": s, "confidence": c, "expected_range": 0.0010}
            for i, s, c in (("EURUSD", "BUY", 0.7), ("GBPUSD", "SELL", 0.6))]
    recs.append({**recs[0], "prediction_id": "late", "created_utc": rel.isoformat()})  # made at release: must be ignored
    monkeypatch.setattr(ex.live, "records", lambda: recs)
    up = _path([(1.1, 1.1, 1.1)] * 30 + [(1.1012, 1.1, 1.101)] + [(1.101, 1.101, 1.101)] * 900)
    monkeypatch.setattr(ex, "reconstruct", lambda inst, T: ({"status": "ok", "direction": "BULL", "range": 0.0012, "spread_normal": 0.0001}, up, None, None))
    out = ex.execute(now=rel + pd.Timedelta(hours=2))
    assert len(out) == 2
    pf = ex.portfolio()
    assert pf["trades"] == 1 and pf["wins"] == 1 and pf["withdrawn"] > 90      # one trade per release, profit withdrawn
    assert ex.execute(now=rel + pd.Timedelta(hours=3)) == []                    # never executed twice


def test_post_release_on_noise_reports_no_edge(sandbox, monkeypatch):
    """Random-walk paths: following or fading the first seconds cannot have an edge after spread."""
    import backtesting.post_release as pr
    monkeypatch.setattr(pr, "PROCESSED", sandbox["processed"])
    monkeypatch.setattr(pr, "OUT", sandbox["reports"] / "post_release")
    monkeypatch.setattr(pr, "MIN_TRADES", 30)
    _make_random_data(sandbox)
    res = pr.run(workers=2)
    assert res["configs_tested"] > 50
    for k in ("walk_forward", "holdout"):
        assert res[k]["trades"] > 0
        assert res[k]["mean_r"] < 0.1, res[k]
    assert (sandbox["reports"] / "post_release" / "POST_RELEASE_BACKTEST.md").exists()


def test_strategy_search_on_noise_fails(sandbox, monkeypatch):
    """Thousands of candidates on random walks: the best in-sample one must NOT pass out-of-sample."""
    import backtesting.post_release as pr
    import backtesting.strategy_search as ss
    monkeypatch.setattr(pr, "PROCESSED", sandbox["processed"])
    monkeypatch.setattr(ss, "PROCESSED", sandbox["processed"])
    monkeypatch.setattr(ss, "OUT", sandbox["reports"] / "strategy_search")
    monkeypatch.setattr(ss, "MIN_TRADES", 30)
    _make_random_data(sandbox)
    res = ss.run(workers=2)
    assert res["candidates_searched"] > 500
    assert not res["passed"], res
    assert res["walk_forward"]["trades"] > 0 and res["holdout"]["trades"] > 0
    assert (sandbox["reports"] / "strategy_search" / "STRATEGY_SEARCH.md").exists()
