"""Command line for the NFP / CPI / PPI first-minute candle research system.

  python main.py collect-calendar        official release history + upcoming schedule
  python main.py collect-support         supporting FRED series (needs FRED_API_KEY)
  python main.py collect-consensus       archive this week's consensus forecasts
  python main.py collect-news            archive official news feeds
  python main.py collect-prices [--instruments XAUUSD,EURUSD] [--workers 6] [--limit N] [--since 2024-01-01]
  python main.py backtest [--variant research|live] [--fast]
  python main.py research                ablation + feature-family tests (improvement engine)
  python main.py train                   fit + register production model (live features)
  python main.py predict [--window 45]   predictions for releases starting soon (immutable)
  python main.py paper                   paper-trade finished predictions
  python main.py dashboard-data          refresh dashboard JSON (upcoming, live, research)
  python main.py simulate --win-rate 0.55 --multiple 2 --definition total_payout [--events 36]
  python main.py research-control on|off|status
  python main.py verify-predictions      check the prediction hash chain
"""
from __future__ import annotations

import argparse
import json
import sys

import pandas as pd

from config.settings import DATA, PROCESSED, RESEARCH, ensure_dirs

CONTROL = DATA / "research_control.json"


def research_enabled() -> bool:
    return json.loads(CONTROL.read_text()).get("enabled", True) if CONTROL.exists() else True


def cmd_dashboard_data(_=None):
    from backtesting.yearly_reports import dump_json
    from paper_trading.execution import TRADES, portfolio
    from prediction import live
    ups = live.upcoming(days=45)
    recs = live.records()
    dump_json("upcoming.json", {"events": [{"event": r.event, "event_id": r.event_id, "release_utc": str(r.release_utc)}
                                           for r in ups.itertuples()],
                                "predictions": [r for r in recs if r["event_id"] in set(ups.event_id)] if len(ups) else []})
    trades = [json.loads(x) for x in TRADES.read_text().splitlines()] if TRADES.exists() else []
    dump_json("live.json", {"predictions": recs[-300:], "paper_trades": trades[-300:], "portfolio": portfolio(),
                            "chain_valid": live.verify()})
    docs = {p.name: p.read_text() for p in sorted(RESEARCH.glob("*.md"))}
    from learning.model_registry import load
    dump_json("research.json", {"documents": docs, "registry": load(), "research_enabled": research_enabled()})
    print(f"[dashboard] upcoming={len(ups)} live_predictions={len(recs)} paper_trades={len(trades)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("collect-calendar", "collect-support", "collect-consensus", "collect-news", "research", "train",
              "paper", "dashboard-data", "verify-predictions"):
        sub.add_parser(c)
    p = sub.add_parser("collect-prices")
    p.add_argument("--instruments", default="")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--limit", type=int)
    p.add_argument("--since")
    p = sub.add_parser("backtest")
    p.add_argument("--variant", default="research", choices=["research", "live"])
    p.add_argument("--fast", action="store_true")
    p = sub.add_parser("post-release")
    p.add_argument("--workers", type=int, default=4)
    p = sub.add_parser("strategy-search")
    p.add_argument("--workers", type=int, default=4)
    p = sub.add_parser("predict")
    p.add_argument("--window", type=int, default=45)
    p = sub.add_parser("simulate")
    p.add_argument("--win-rate", type=float, required=True)
    p.add_argument("--multiple", type=float, default=2.0)
    p.add_argument("--definition", default="total_payout", choices=["total_payout", "profit_multiple"])
    p.add_argument("--events", type=int, default=36)
    p.add_argument("--start", type=float, default=300)
    p.add_argument("--alloc", type=float, default=100)
    p = sub.add_parser("research-control")
    p.add_argument("state", choices=["on", "off", "status"])
    a = ap.parse_args(argv)
    ensure_dirs()

    if a.cmd == "collect-calendar":
        from collectors.economic_calendar import update
        hist, sched = update()
        print(f"[calendar] {len(hist)} releases ({hist.event.value_counts().to_dict()}), {len(sched)} scheduled")
    elif a.cmd == "collect-support":
        from intelligence.economic_analysis import collect_support
        print("[support] collected:", collect_support())
    elif a.cmd == "collect-consensus":
        from collectors.consensus import update
        print(f"[consensus] {len(update())} rows archived")
    elif a.cmd == "collect-news":
        from collectors.news_collector import update
        df = update()
        pd.DataFrame([{"items": len(df), "first": df.published_utc.min() if len(df) else None,
                       "last": df.published_utc.max() if len(df) else None}]).to_csv(PROCESSED / "news_status.csv", index=False)
        print(f"[news] {len(df)} unique items")
    elif a.cmd == "collect-prices":
        from collectors.historical_data import build
        df = build([x for x in a.instruments.split(",") if x] or None, a.workers, a.limit, a.since)
        print(f"[dataset] {len(df)} rows; status: {df.status.value_counts().to_dict() if len(df) else {}}")
    elif a.cmd == "backtest":
        from backtesting.engine import run
        s = run(a.variant, a.fast)
        print(json.dumps({k: s[k] for k in ("model", "walk_forward_period", "holdout_period")} if "holdout_period" in s
                         else {"model": s["model"]}, indent=1))
        print("walk-forward:", json.dumps(s.get("overall_walk_forward") or s.get("walk_forward"), default=str))
    elif a.cmd == "post-release":
        from backtesting.post_release import run as run_post
        r = run_post(a.workers)
        print(json.dumps({k: r[k] for k in ("final_config", "configs_tested", "walk_forward", "holdout")}, default=str))
    elif a.cmd == "strategy-search":
        from backtesting.strategy_search import run as run_search
        r = run_search(a.workers)
        print(json.dumps({k: r[k] for k in ("passed", "candidates_searched", "final", "walk_forward", "holdout",
                                            "null_walk_forward")}, default=str))
    elif a.cmd == "research":
        if not research_enabled():
            print("[research] disabled via research-control")
            return
        from backtesting.engine import build_dataset
        from learning.improvement_engine import group_only, test_ablations
        m = build_dataset()
        test_ablations(m).to_csv(PROCESSED / "ablation.csv", index=False)
        group_only(m).to_csv(PROCESSED / "group_only.csv", index=False)
        print(pd.read_csv(PROCESSED / "ablation.csv").to_string())
        print(pd.read_csv(PROCESSED / "group_only.csv").to_string())
    elif a.cmd == "train":
        from backtesting.engine import train_production
        print("[train] production version", train_production("live"))
    elif a.cmd == "predict":
        from prediction.live import run
        recs = run(a.window)
        for r in recs:
            print(f"{r['event_id']} {r['instrument']:7s} {r['signal']:10s} conf={r['confidence']}")
        print(f"[predict] {len(recs)} new immutable records")
    elif a.cmd == "paper":
        from paper_trading.execution import execute
        print(f"[paper] {len(execute())} predictions executed")
    elif a.cmd == "dashboard-data":
        cmd_dashboard_data()
    elif a.cmd == "verify-predictions":
        from prediction.live import verify
        ok = verify()
        print("[verify] chain", "OK" if ok else "BROKEN")
        sys.exit(0 if ok else 1)
    elif a.cmd == "simulate":
        from money_management.account_simulator import monte_carlo
        from money_management.payout_models import target_profit
        win_r = target_profit(1.0, a.multiple, a.definition)
        print(json.dumps(monte_carlo(a.win_rate, win_r, n_events=a.events, start=a.start, alloc=a.alloc), indent=1))
    elif a.cmd == "research-control":
        if a.state != "status":
            CONTROL.write_text(json.dumps({"enabled": a.state == "on"}))
        print("[research] enabled" if research_enabled() else "[research] disabled")


if __name__ == "__main__":
    main()
