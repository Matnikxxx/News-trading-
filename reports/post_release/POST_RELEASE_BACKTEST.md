# Post-release strategy backtest (NFP / CPI / PPI only)

Trades are entered AFTER the number is public, at the real ask (long) / bid (short) one second after the signal second, on 1-second Dukascopy paths. P&L is in R (1R = $100 risk). Ambiguous stop/target seconds count as stops.

Configurations tested: **360** (signals x entry x exit x stop x target). Selection: best mean R on earlier years only (min 150 trades). Holdout from 2025-07-01 scored once.

## Headline (measured, out-of-sample)

- Final config (chosen on all pre-holdout data): `{'signal': 'fade', 'entry_s': 60, 'exit_s': 900, 'stop': 'origin', 'target_r': 2.0}`
- Walk-forward 2019-2025H1: {'trades': 1907, 'win_rate': 0.2638, 'mean_r': -0.2357, 'total_r': -449.46, 'p_win_vs_coin': 1.0}
- Holdout: {'trades': 502, 'win_rate': 0.4143, 'mean_r': -0.1025, 'total_r': -51.44, 'p_win_vs_coin': 1.0}

## Walk-forward folds (config re-chosen each year from earlier years only)

| fold | signal | entry_s | exit_s | stop | target_r | trades | win_rate | mean_r | total_r | p_win_vs_coin |
|---|---|---|---|---|---|---|---|---|---|---|
| 2019 | surprise | 2 | 300 | origin | 0 | 393 | 0.2621 | -0.3199 | -125.7 | 1 |
| 2020 | momentum | 15 | 300 | origin | 0 | 185 | 0.1946 | -0.6191 | -114.5 | 1 |
| 2021 | momentum | 30 | 900 | atr1 | 0 | 282 | 0.1879 | -0.3552 | -100.2 | 1 |
| 2022 | momentum | 2 | 300 | atr1 | 0 | 256 | 0.3594 | 0.8499 | 217.6 | 1 |
| 2023 | momentum | 2 | 300 | atr1 | 0 | 324 | 0.1605 | -0.5063 | -164 | 1 |
| 2024 | momentum | 2 | 300 | origin | 0 | 320 | 0.4062 | -0.2041 | -65.31 | 0.9997 |
| 2025 | momentum | 2 | 300 | origin | 0 | 147 | 0.2517 | -0.6617 | -97.27 | 1 |
| holdout | fade | 60 | 900 | origin | 2 | 502 | 0.4143 | -0.1025 | -51.44 | 1 |

## Out-of-sample by event

| event | trades | win_rate | mean_r | total_r | p_win_vs_coin |
|---|---|---|---|---|---|
| CPI | 827 | 0.3374 | 0.0017 | 1.37 | 1 |
| NFP | 847 | 0.2704 | -0.2638 | -223.4 | 1 |
| PPI | 735 | 0.2762 | -0.3794 | -278.9 | 1 |

## Out-of-sample by instrument

| instrument | trades | win_rate | mean_r | total_r | p_win_vs_coin |
|---|---|---|---|---|---|
| AUDUSD | 228 | 0.2368 | -0.4804 | -109.5 | 1 |
| BTCUSD | 79 | 0.1646 | -0.2635 | -20.82 | 1 |
| EURUSD | 265 | 0.3623 | 0.071 | 18.81 | 1 |
| GBPUSD | 246 | 0.2927 | -0.2357 | -57.97 | 1 |
| NAS100 | 217 | 0.341 | 0.1845 | 40.03 | 1 |
| NZDUSD | 224 | 0.2188 | -0.6783 | -151.9 | 1 |
| SPX500 | 199 | 0.3518 | -0.279 | -55.52 | 1 |
| US30 | 224 | 0.3393 | 0.2448 | 54.83 | 1 |
| USDCAD | 227 | 0.2423 | -0.4968 | -112.8 | 1 |
| USDJPY | 266 | 0.3271 | -0.2162 | -57.52 | 1 |
| XAUUSD | 234 | 0.2778 | -0.2072 | -48.47 | 1 |

## Best in-sample config per signal (pre-holdout, for orientation only - selection bias applies)

| signal | entry_s | exit_s | stop | target_r | trades | mean_r | win_rate | t_stat |
|---|---|---|---|---|---|---|---|---|
| fade | 60 | 900 | origin | 2 | 2564 | -0.104 | 0.3966 | -4.895 |
| momentum | 2 | 300 | origin | 0 | 1948 | -0.1073 | 0.3691 | -2.116 |
| surprise | 2 | 300 | origin | 0 | 3142 | -0.1416 | 0.3017 | -2.353 |
| random | 2 | 300 | origin | 0 | 3320 | -0.2089 | 0.2599 | -3.639 |

## Random-direction baseline (same entries/exits; shows the cost of spread and timing)

| signal | entry_s | exit_s | stop | target_r | trades | mean_r | win_rate | t_stat |
|---|---|---|---|---|---|---|---|---|
| random | 2 | 300 | origin | 0 | 3320 | -0.2089 | 0.2599 | -3.639 |
| random | 60 | 120 | origin | 0 | 3323 | -0.2282 | 0.3163 | -17.85 |
| random | 5 | 300 | origin | 0 | 3321 | -0.2304 | 0.2993 | -4.777 |
| random | 60 | 300 | origin | 0 | 3323 | -0.2307 | 0.3322 | -12.89 |
| random | 60 | 120 | origin | 2 | 3323 | -0.2326 | 0.319 | -20.96 |

## Your plan: $300 account, $100 per release, one instrument per release

Instrument per event = best mean R in pre-holdout data under the final config.

```json
{
 "holdout": {
  "releases": 40,
  "fixed": {
   "start": 300,
   "final_balance": 0.0,
   "withdrawn": 0.0,
   "total_wealth": 0.0,
   "net_profit": -300.0,
   "gross_profit": 217.84,
   "gross_loss": 517.84,
   "trades": 10,
   "wins": 3,
   "losses": 7,
   "skipped": 0,
   "win_rate": 0.3,
   "max_drawdown_pct": 100.0,
   "longest_losing_streak": 4,
   "depleted": true
  },
  "withdraw": {
   "start": 300,
   "final_balance": 0.0,
   "withdrawn": 100.0,
   "total_wealth": 100.0,
   "net_profit": -200.0,
   "gross_profit": 203.37,
   "gross_loss": 403.37,
   "trades": 8,
   "wins": 2,
   "losses": 6,
   "skipped": 0,
   "win_rate": 0.25,
   "max_drawdown_pct": 75.0,
   "longest_losing_streak": 4,
   "depleted": true
  }
 },
 "walk_forward_years_instrument_choice_in_sample": {
  "releases": 143,
  "fixed": {
   "start": 300,
   "final_balance": 0.0,
   "withdrawn": 0.0,
   "total_wealth": 0.0,
   "net_profit": -300.0,
   "gross_profit": 0.0,
   "gross_loss": 300.0,
   "trades": 4,
   "wins": 0,
   "losses": 4,
   "skipped": 0,
   "win_rate": 0.0,
   "max_drawdown_pct": 100.0,
   "longest_losing_streak": 4,
   "depleted": true
  },
  "withdraw": {
   "start": 300,
   "final_balance": 0.0,
   "withdrawn": 0.0,
   "total_wealth": 0.0,
   "net_profit": -300.0,
   "gross_profit": 0.0,
   "gross_loss": 300.0,
   "trades": 4,
   "wins": 0,
   "losses": 4,
   "skipped": 0,
   "win_rate": 0.0,
   "max_drawdown_pct": 100.0,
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