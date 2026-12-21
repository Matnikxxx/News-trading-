# Post-release strategy backtest (NFP / CPI / PPI only)

Trades are entered AFTER the number is public, at the real ask (long) / bid (short) one second after the signal second, on 1-second Dukascopy paths. P&L is in R (1R = $100 risk). Ambiguous stop/target seconds count as stops.

Configurations tested: **684** (signals x entry x exit x stop x target). Selection: best mean R on earlier years only (min 150 trades). Holdout from 2025-07-01 scored once.

## Headline (measured, out-of-sample)

- Final config (chosen on all pre-holdout data): `{'signal': 'momentum', 'entry_s': 2, 'exit_s': 300, 'stop': 'atr2', 'target_r': 0.0}`
- Walk-forward 2019-2025H1: {'trades': 1848, 'win_rate': 0.3479, 'mean_r': -0.0687, 'total_r': -127.04, 'p_win_vs_coin': 1.0}
- Holdout: {'trades': 369, 'win_rate': 0.336, 'mean_r': -0.0921, 'total_r': -33.97, 'p_win_vs_coin': 1.0}

## Walk-forward folds (config re-chosen each year from earlier years only)

| fold | signal | entry_s | exit_s | stop | target_r | trades | win_rate | mean_r | total_r | p_win_vs_coin |
|---|---|---|---|---|---|---|---|---|---|---|
| 2019 | momentum | 2 | 300 | atr2 | 0 | 203 | 0.2463 | -0.4546 | -92.28 | 1 |
| 2020 | fade | 300 | 900 | atr2 | 0 | 275 | 0.4109 | -0.1264 | -34.77 | 0.9987 |
| 2021 | fade | 300 | 900 | atr2 | 2 | 323 | 0.3746 | -0.0727 | -23.5 | 1 |
| 2022 | momentum | 2 | 300 | atr2 | 0 | 256 | 0.5039 | 0.7661 | 196.1 | 0.4751 |
| 2023 | momentum | 2 | 300 | atr2 | 0 | 324 | 0.2901 | -0.2253 | -72.99 | 1 |
| 2024 | momentum | 2 | 300 | atr2 | 0 | 320 | 0.2906 | -0.1431 | -45.79 | 1 |
| 2025 | momentum | 2 | 300 | atr2 | 0 | 147 | 0.2925 | -0.3663 | -53.85 | 1 |
| holdout | momentum | 2 | 300 | atr2 | 0 | 369 | 0.336 | -0.0921 | -33.97 | 1 |

## Out-of-sample by event

| event | trades | win_rate | mean_r | total_r | p_win_vs_coin |
|---|---|---|---|---|---|
| CPI | 768 | 0.3424 | -0.0143 | -11 | 1 |
| NFP | 813 | 0.3432 | 0.041 | 33.35 | 1 |
| PPI | 636 | 0.3538 | -0.2883 | -183.4 | 1 |

## Out-of-sample by instrument

| instrument | trades | win_rate | mean_r | total_r | p_win_vs_coin |
|---|---|---|---|---|---|
| AUDUSD | 217 | 0.3041 | -0.1162 | -25.21 | 1 |
| BTCUSD | 24 | 0.1667 | -0.4601 | -11.04 | 0.9999 |
| EURUSD | 260 | 0.4115 | 0.2008 | 52.2 | 0.9983 |
| GBPUSD | 243 | 0.3416 | -0.038 | -9.24 | 1 |
| NAS100 | 186 | 0.3495 | -0.0074 | -1.37 | 1 |
| NZDUSD | 217 | 0.2166 | -0.413 | -89.62 | 1 |
| SPX500 | 181 | 0.3812 | -0.2743 | -49.65 | 0.9995 |
| US30 | 182 | 0.4121 | 0.2323 | 42.27 | 0.9929 |
| USDCAD | 213 | 0.3615 | -0.134 | -28.55 | 1 |
| USDJPY | 267 | 0.3408 | -0.0053 | -1.4 | 1 |
| XAUUSD | 227 | 0.3656 | -0.1735 | -39.39 | 1 |

## Best in-sample config per signal (pre-holdout, for orientation only - selection bias applies)

| signal | entry_s | exit_s | stop | target_r | trades | mean_r | win_rate | t_stat |
|---|---|---|---|---|---|---|---|---|
| momentum | 2 | 300 | atr2 | 0 | 1948 | 0.0004098 | 0.3604 | 0.009635 |
| fade | 300 | 900 | origin | 0 | 2729 | -0.05905 | 0.4306 | -2.629 |
| fvg_retrace | 180 | 900 | structure | 1 | 417 | -0.1228 | 0.4269 | -4.309 |
| surprise | 2 | 300 | origin | 0 | 3142 | -0.1416 | 0.3017 | -2.353 |
| sweep_reversal | 30 | 300 | structure | 0 | 720 | -0.1511 | 0.3889 | -4.17 |
| random | 300 | 900 | origin | 0 | 3323 | -0.1604 | 0.3653 | -8.164 |

## Random-direction baseline (same entries/exits; shows the cost of spread and timing)

| signal | entry_s | exit_s | stop | target_r | trades | mean_r | win_rate | t_stat |
|---|---|---|---|---|---|---|---|---|
| random | 300 | 900 | origin | 0 | 3323 | -0.1604 | 0.3653 | -8.164 |
| random | 300 | 900 | origin | 2 | 3323 | -0.1731 | 0.3777 | -11.15 |
| random | 300 | 900 | origin | 1 | 3323 | -0.2037 | 0.4036 | -15.5 |
| random | 2 | 300 | origin | 0 | 3320 | -0.2089 | 0.2599 | -3.639 |
| random | 120 | 300 | origin | 0 | 3323 | -0.2225 | 0.3422 | -13.46 |

## Your plan: $300 account, $100 per release, one instrument per release

Instrument per event = best mean R in pre-holdout data under the final config.

```json
{
 "holdout": {
  "releases": 22,
  "fixed": {
   "start": 300,
   "final_balance": 0.0,
   "withdrawn": 0.0,
   "total_wealth": 0.0,
   "net_profit": -300.0,
   "gross_profit": 1233.18,
   "gross_loss": 1533.29,
   "trades": 21,
   "wins": 6,
   "losses": 15,
   "skipped": 0,
   "win_rate": 0.2857,
   "max_drawdown_pct": 100.0,
   "longest_losing_streak": 6,
   "depleted": true
  },
  "withdraw": {
   "start": 300,
   "final_balance": 0.0,
   "withdrawn": 368.08,
   "total_wealth": 368.08,
   "net_profit": 68.08,
   "gross_profit": 368.08,
   "gross_loss": 302.72,
   "trades": 7,
   "wins": 3,
   "losses": 4,
   "skipped": 0,
   "win_rate": 0.4286,
   "max_drawdown_pct": 44.9,
   "longest_losing_streak": 4,
   "depleted": true
  }
 },
 "walk_forward_years_instrument_choice_in_sample": {
  "releases": 189,
  "fixed": {
   "start": 300,
   "final_balance": 5369.62,
   "withdrawn": 0.0,
   "total_wealth": 5369.62,
   "net_profit": 5069.62,
   "gross_profit": 14318.16,
   "gross_loss": 9248.54,
   "trades": 189,
   "wins": 77,
   "losses": 112,
   "skipped": 0,
   "win_rate": 0.4074,
   "max_drawdown_pct": 46.11,
   "longest_losing_streak": 14,
   "depleted": false
  },
  "withdraw": {
   "start": 300,
   "final_balance": 0.0,
   "withdrawn": 1123.96,
   "total_wealth": 1123.96,
   "net_profit": 823.96,
   "gross_profit": 1695.55,
   "gross_loss": 871.59,
   "trades": 32,
   "wins": 16,
   "losses": 16,
   "skipped": 0,
   "win_rate": 0.5,
   "max_drawdown_pct": 39.02,
   "longest_losing_streak": 4,
   "depleted": true
  }
 }
}
```

## Limits

- Fills assume execution at the quoted price one second after the signal second. Real release fills slip further; the random baseline and the spread already inside the bid/ask paths are the only cost model.
- Surprise uses consensus where a pre-release snapshot exists, otherwise a proxy (actual vs mean of the last 12 first prints). The proxy is not the market's expectation.
- This repository's automated jobs cannot execute this live: Dukascopy publishes each hour of ticks about a minute after the hour ends, and GitHub Actions schedules are minute-granular and often delayed. Live use needs a real-time broker feed.