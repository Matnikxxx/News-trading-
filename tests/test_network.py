"""Real-data checks (network). Skipped when the Dukascopy feed is unreachable.
Uses the December-2023 Employment Situation, released 2024-01-05 08:30 ET (13:30 UTC)."""
import pandas as pd
import pytest

from collectors.http import ProviderError

T = pd.Timestamp("2024-01-05 13:30", tz="UTC")


def test_real_first_minute_candle_eurusd():
    from collectors import market_data as md
    from backtesting.event_reconstruction import first_minute_candle
    try:
        ticks = md.ticks_hour("EURUSD", T.floor("h").to_pydatetime())
    except ProviderError as e:
        pytest.skip(f"datafeed unreachable: {e}")
    c = first_minute_candle(ticks, T, 0.00002)
    before = ticks[(ticks.ts >= T - pd.Timedelta(minutes=1)) & (ticks.ts < T)]
    assert c["status"] == "ok" and 1.05 < c["open"] < 1.12
    assert c["ticks"] > 2 * len(before)          # release minute is far busier than the minute before
    assert c["range"] > 3 * (before.bid.max() - before.bid.min())
    print({k: c[k] for k in ("open", "high", "low", "close", "direction", "ticks", "spread_release", "spread_normal")})
