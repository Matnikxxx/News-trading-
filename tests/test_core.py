"""Unit tests. Synthetic ticks/bars are used ONLY here to test logic; no synthetic data enters research outputs."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

from backtesting.event_reconstruction import classify, first_minute_candle, second_path
from collectors import economic_calendar as cal
from collectors.consensus import parse_value
from collectors.news_collector import fingerprint
from config.settings import ALLOWED_EVENTS, EVENTS

UTC = ZoneInfo("UTC")
T = pd.Timestamp("2024-01-05 13:30:00", tz="UTC")


def ticks(rows):
    """rows: (seconds_from_T, bid) -> tick frame with 1-pip spread."""
    return pd.DataFrame({"ts": [T + pd.Timedelta(seconds=s) for s, _ in rows], "bid": [b for _, b in rows],
                         "ask": [b + 0.0001 for _, b in rows], "bidv": 1.0, "askv": 1.0})


# ---------- scope ----------
def test_scope_is_exactly_three_events():
    assert set(ALLOWED_EVENTS) == {"NFP", "CPI", "PPI"} == set(EVENTS)


# ---------- calendar parsing & timezones ----------
def test_parse_embargo_winter_and_summer():
    w = cal.parse_embargo("Transmission of material in this release is embargoed until 8:30 a.m. (ET) Friday, January 5, 2024")
    assert w.astimezone(UTC).hour == 13 and w.minute == 30
    s = cal.parse_embargo("embargoed until 8:30 a.m. (ET) Wednesday, July 10, 2024")
    assert s.astimezone(UTC).hour == 12
    assert cal.parse_embargo("no embargo here") is None


def test_parse_headlines():
    assert cal.parse_nfp("Total nonfarm payroll employment rose by 216,000 in December, and the unemployment rate "
                         "was unchanged at 3.7 percent.")["actual"] == 216.0
    assert cal.parse_nfp("Total nonfarm payroll employment declined by 20,000 in May")["actual"] == -20.0
    assert cal.parse_nfp("Total nonfarm payroll employment changed little (+12,000) in October")["actual"] == 12.0
    c = cal.parse_cpi("The Consumer Price Index for All Urban Consumers (CPI-U) increased 0.3 percent on a seasonally "
                      "adjusted basis in December. The index for all items less food and energy rose 0.3 percent in December.")
    assert c["actual"] == 0.3 and c["core_mom"] == 0.3
    assert cal.parse_cpi("The Consumer Price Index for All Urban Consumers (CPI-U) was unchanged in June")["actual"] == 0.0
    assert cal.parse_ppi("The Producer Price Index for final demand declined 0.1 percent in December")["actual"] == -0.1


def test_parse_schedule_rows():
    html = b"<tr><td>December 2026</td><td>Jan. 08, 2027</td><td>08:30 AM</td></tr>"
    rows = cal.parse_schedule("NFP", html)
    assert rows and rows[0]["release_utc"].startswith("2027-01-08T13:30")


# ---------- candle reconstruction ----------
def test_first_minute_window_boundaries():
    t = ticks([(-5, 1.1000), (0, 1.1001), (30, 1.1010), (59.9, 1.1005), (60, 1.2000)])
    c = first_minute_candle(t, T, doji_tol=0.00002)
    assert c["open"] == 1.1001 and c["close"] == 1.1005 and c["high"] == 1.1010
    assert c["pre_price"] == 1.1000 and c["direction"] == "BULL" and c["status"] == "ok"


def test_doji_missing_and_late():
    assert classify(1.0, 1.00001, 0.00002) == "DOJI"
    assert classify(1.0, 0.9, 0.00002) == "BEAR"
    assert first_minute_candle(ticks([(-5, 1.1), (61, 1.2)]), T, 0.00002)["status"] == "missing"
    assert first_minute_candle(ticks([(7, 1.1), (20, 1.2)]), T, 0.00002)["status"] == "late_open"


def test_second_path_forward_fill():
    p = second_path(ticks([(-30, 1.0), (0.5, 1.1), (3.2, 1.05)]), T, before=30, after=10)
    assert p.shape == (40, 6)
    assert p[31, 2] == pytest.approx(1.1) and p[32, 2] == pytest.approx(1.1)  # carried
    assert p[33, 2] == pytest.approx(1.05)


# ---------- features: no look-ahead ----------
def _candles(n=30, inst="EURUSD"):
    rel = pd.date_range("2017-01-06 13:30", periods=n, freq="30D", tz="UTC")
    rng = np.random.default_rng(0)
    d = rng.choice(["BULL", "BEAR"], n)
    return pd.DataFrame({"event_id": [f"NFP_{r:%Y-%m-%d}" for r in rel], "event": "NFP", "instrument": inst,
                         "release_utc": rel.astype(str), "direction": d, "abs_body": rng.random(n), "body": rng.normal(size=n),
                         "range": rng.random(n) + 1, "pre_price": 1.1, "vol_atr5_rel_price": 5.0, "status": "ok",
                         "pa_ret_15m": rng.normal(size=n), "pa_bars": 300})


def test_history_features_use_only_past():
    from prediction.feature_engineering import build_matrix
    a = _candles()
    b = a.copy()
    b.loc[20:, "direction"] = "BULL"   # change FUTURE outcomes
    b.loc[20:, "abs_body"] = 99.0
    ma, mb = build_matrix(a), build_matrix(b)
    cols = ["hist_prev_dir", "hist_bull_rate", "spike_thr", "hist_prev_absbody_rel"]
    pd.testing.assert_frame_equal(ma.loc[:20, cols], mb.loc[:20, cols])  # row 20 itself only sees rows < 20


def test_fundamentals_ignore_future_and_unpublished():
    from intelligence.economic_analysis import fundamental_features
    ev = pd.DataFrame({"event": ["CPI"] * 8 + ["PPI"] * 2, "event_id": [f"E{i}" for i in range(10)],
                       "release_utc": list(pd.date_range("2020-01-10", periods=8, freq="30D", tz="UTC")) +
                       [pd.Timestamp("2020-03-01", tz="UTC"), pd.Timestamp("2020-12-01", tz="UTC")],
                       "actual": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 9.9, 0.2, 7.7]})
    row = ev.iloc[6]
    sup = {"DCOILWTICO": pd.DataFrame({"date": pd.date_range("2019-01-01", "2021-01-01", freq="D")}).assign(
        value=lambda d: np.where(d.date < "2020-06-01", 50.0, 1000.0), available=lambda d: d.date + pd.Timedelta(days=1))}
    f = fundamental_features(row, ev, sup, pd.DataFrame(columns=["event_id", "forecast"]))
    assert f["fund_prev_actual"] == 0.6           # not 0.7 (itself) or 9.9 (future)
    assert f["fund_last_PPI"] == 0.2              # PPI of 2020-12 is in the future
    assert row.release_utc < pd.Timestamp("2020-06-01", tz="UTC") or f["fund_DCOILWTICO_chg1m"] < 1000


def test_technical_features_only_completed_bars():
    from analysis.price_action import technical_features
    ts = pd.date_range("2024-01-05 00:00", "2024-01-05 13:29", freq="1min", tz="UTC")
    rng = np.random.default_rng(1)
    c = 1.1 + np.cumsum(rng.normal(0, 1e-4, len(ts)))
    m1 = pd.DataFrame({"ts": ts, "open": c, "high": c + 5e-5, "low": c - 5e-5, "close": c, "volume": 10.0})
    h1 = m1.set_index("ts").resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).reset_index()
    f1 = technical_features(m1, h1, T)
    assert f1["pa_bars"] == len(m1) and np.isfinite(f1["pa_ret_15m"])
    assert set(k[:3] for k in f1) <= {"pa_", "vol", "ta_", "ms_", "liq", "ict"}


# ---------- walk-forward ----------
def test_walk_forward_folds_are_chronological():
    from backtesting.walk_forward import HOLD, folds
    rel = pd.date_range("2017-01-01", "2026-06-01", freq="7D", tz="UTC")
    df = pd.DataFrame({"release_utc": rel, "year": rel.year, "y_dir": 1.0})
    for name, tr, va, te in folds(df, include_holdout=True):
        assert tr.release_utc.max() < va.release_utc.min() <= va.release_utc.max() < te.release_utc.min()
        if name != "holdout":
            assert te.release_utc.max() < HOLD
        else:
            assert te.release_utc.min() >= HOLD and va.release_utc.max() < HOLD


# ---------- calibration & signals ----------
def test_calibration_metrics():
    from prediction.calibration import Calibrator, brier, ece, log_loss
    assert brier([0.5, 0.5], [1, 0]) == 0.25
    assert log_loss([0.5], [1]) == pytest.approx(np.log(2))
    rng = np.random.default_rng(2)
    p = rng.random(500)
    y = (rng.random(500) < p).astype(float)
    c = Calibrator().fit(p, y)
    out = c.transform(np.array([0.1, 0.5, 0.9]))
    assert c.kind == "isotonic" and out[0] <= out[1] <= out[2]
    assert ece([0.9, 0.9], [1, 0]) == pytest.approx(0.4)


def test_outcome_counting():
    from prediction.signal_generator import outcome_correct
    assert outcome_correct("BUY", "BULL") == 1 and outcome_correct("SPIKE-DOWN", "BULL") == 0
    assert np.isnan(outcome_correct("BUY", "DOJI")) and np.isnan(outcome_correct("NO TRADE", "BULL"))


def test_scorecard_separates_dojis_and_skips():
    from backtesting.accuracy import scorecard
    df = pd.DataFrame({"event_id": list("abcde"), "signal": ["BUY", "SELL", "BUY", "NO TRADE", "SPIKE-UP"],
                       "direction": ["BULL", "BULL", "DOJI", "BEAR", "BULL"], "correct": [1, 0, np.nan, np.nan, 1],
                       "confidence": [0.6] * 5, "p_bull": [0.6, 0.4, 0.6, 0.45, 0.7], "expected_range": 1.0, "range": 1.0, "y_spike": [0, 0, 0, 0, 1]})
    s = scorecard(df)
    assert (s["correct"], s["incorrect"], s["dojis"], s["skipped"]) == (2, 1, 1, 1)
    assert s["accuracy"] == pytest.approx(2 / 3, abs=1e-4) and s["skipped_lean_accuracy"] == 1.0 and s["spike_size_accuracy"] == 1.0


# ---------- leverage, payouts, execution ----------
def test_leverage_sizing():
    from money_management.leverage import size_position
    s = size_position("EURUSD", 1.10, 100, 0.0010, "risk", 1000)
    assert s.units == pytest.approx(100_000) and s.lots == pytest.approx(1.0)
    assert s.notional == pytest.approx(110_000) and s.margin == pytest.approx(110)
    j = size_position("USDJPY", 150.0, 100, 0.10, "risk", 1000)       # 0.10 JPY move on 150k units = 100 USD
    assert j.units == pytest.approx(150_000) and j.notional == pytest.approx(150_000)
    m = size_position("XAUUSD", 2000.0, 100, 1.0, "margin", 1000)     # $100 margin -> $100k notional = 50 oz
    assert m.units == pytest.approx(50) and m.stop_dist == pytest.approx(2.0)
    assert not size_position("EURUSD", 1.1, 100, 0.00001, "risk", 1000, equity=300).feasible


def test_payout_definitions():
    from money_management.payout_models import target_profit
    assert target_profit(100, 2, "total_payout") == 100   # $100 -> $200 back
    assert target_profit(100, 2, "profit_multiple") == 200  # $100 stake + $200 profit
    assert target_profit(100, 1.5, "total_payout") == 50


def _path(bids, spread=0.0001):
    p = np.zeros((len(bids), 6), np.float32)
    for i, (h, l, c) in enumerate(bids):
        p[i] = [h, l, c, h + spread, l + spread, c + spread]
    return p


def test_trade_target_stop_ambiguous_and_gap():
    from money_management.payout_models import simulate_trade
    flat = [(1.1, 1.1, 1.1)] * 30
    up = _path(flat + [(1.1012, 1.1, 1.101)] + [(1.101, 1.101, 1.101)] * 60)
    r = simulate_trade(up, "EURUSD", 1, 100, 0.0010, 0.0010, exit_at_s=60, entry_offset_s=-10)
    assert r.status == "target" and r.pnl == pytest.approx(100 - 7, abs=0.05)   # 1R minus commission
    gap = _path(flat + [(1.0975, 1.097, 1.0972)] + [(1.097, 1.097, 1.097)] * 60)
    g = simulate_trade(gap, "EURUSD", 1, 100, 0.0010, 0.0010, exit_at_s=60)
    assert g.status == "stop" and g.pnl < -100 - 7 - 1   # gap fill worse than the stop: loss exceeds stake
    amb = _path(flat + [(1.1015, 1.098, 1.1)] + [(1.1, 1.1, 1.1)] * 60)
    a = simulate_trade(amb, "EURUSD", 1, 100, 0.0010, 0.0010, exit_at_s=60)
    assert a.status == "ambiguous" and np.isnan(a.pnl) and a.pnl_conservative < 0
    t = simulate_trade(_path(flat + [(1.1, 1.1, 1.1003)] * 70), "EURUSD", -1, 100, 0.0010, None, exit_at_s=60)
    assert t.status == "time" and t.pnl < 0  # short loses: price rose + spread


# ---------- account simulator ----------
def test_account_replay():
    from money_management.account_simulator import monte_carlo, replay
    r = replay([1, -1, 1], 300, 100, "fixed")
    assert r["final_balance"] == 400 and r["wins"] == 2 and r["longest_losing_streak"] == 1
    w = replay([1, 1, -1], 300, 100, "withdraw")
    assert w["withdrawn"] == 200 and w["final_balance"] == 200 and w["total_wealth"] == 400
    d = replay([-1, -1, -1, 1], 300, 100, "fixed")
    assert d["depleted"] and d["trades"] == 3
    mc = monte_carlo(0.5, 1.0, n_events=10, runs=200)
    assert mc["hypothetical"] and mc["breakeven_win_rate"] == 0.5


# ---------- immutable predictions ----------
def test_prediction_chain(tmp_path, monkeypatch):
    from prediction import live
    monkeypatch.setattr(live, "LIVE", tmp_path / "p.jsonl")
    monkeypatch.setattr(live, "PREDICTIONS", tmp_path)
    live.append({"prediction_id": "a", "signal": "BUY"})
    live.append({"prediction_id": "b", "signal": "SELL"})
    assert live.verify()
    txt = (tmp_path / "p.jsonl").read_text().replace('"SELL"', '"BUY"')
    (tmp_path / "p.jsonl").write_text(txt)
    assert not live.verify()


def test_predict_refuses_after_release():
    from prediction import live
    ev = pd.Series({"event_id": "NFP_2024-01-05", "event": "NFP", "release_utc": T})
    with pytest.raises(RuntimeError, match="passed"):
        live.predict_event(ev, now=T.to_pydatetime())


# ---------- collectors ----------
def test_consensus_and_news_helpers():
    assert parse_value("175K") == 175 and parse_value("0.3%") == 0.3 and parse_value("") is None and parse_value("-1.2M") == -1200
    assert fingerprint("Fed raises rates by 25bp") == fingerprint("Rates: Fed raises by 25bp")


def test_http_retries_then_fails(monkeypatch):
    from collectors import http as h

    class R:
        def __init__(self, code):
            self.status_code, self.content = code, b"ok"

    seq = iter([R(429), R(200)])
    c = h.Http(min_interval=0, retries=3)
    monkeypatch.setattr(h.time, "sleep", lambda s: None)
    monkeypatch.setattr(c.s, "get", lambda *a, **k: next(seq))
    assert c.get("http://x") == b"ok"
    monkeypatch.setattr(c.s, "get", lambda *a, **k: R(403))
    with pytest.raises(h.ProviderError):
        c.get("http://x")
    monkeypatch.setattr(c.s, "get", lambda *a, **k: R(503))
    with pytest.raises(h.ProviderError, match="gave up"):
        c.get("http://x")


def test_load_events_scope_guard(tmp_path, monkeypatch):
    pd.DataFrame({"event": ["NFP", "FOMC", "GDP"], "event_id": ["a", "b", "c"],
                  "release_utc": ["2024-01-05T13:30:00+00:00"] * 3}).to_csv(tmp_path / "events.csv", index=False)
    monkeypatch.setattr(cal, "ECON", tmp_path)
    assert cal.load_events().event.tolist() == ["NFP"]
