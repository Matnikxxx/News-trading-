# CPI strategy research

Scope: first one-minute candle after the official CPI release (08:30 ET). Model: news_only.

## Verdict

No statistically significant directional edge in walk-forward testing. No rule is promoted to PROVEN.

Walk-forward: 678 trades, 332 correct, 321 incorrect, 23 dojis, 180 skipped (NO TRADE); accuracy 0.5084, p=0.3478. Holdout: 144 trades, accuracy 0.5816, p=0.0318.

## How the first minute behaves (all collected releases, descriptive)

| instrument | releases | bull_rate | median_range | median_abs_body | spike_threshold_latest |
|---|---|---|---|---|---|
| AUDUSD | 116 | 0.595 | 0.002175 | 0.00133 | 0.00266 |
| BTCUSD | 92 | 0.587 | 337.2 | 180.2 | 400.7 |
| EURUSD | 116 | 0.578 | 0.0024 | 0.00151 | 0.003276 |
| GBPUSD | 114 | 0.614 | 0.00257 | 0.001635 | 0.0036 |
| NAS100 | 110 | 0.564 | 61.27 | 29.81 | 109.5 |
| NZDUSD | 115 | 0.617 | 0.00203 | 0.00125 | 0.002486 |
| SPX500 | 112 | 0.571 | 12.48 | 6.468 | 22.42 |
| US30 | 110 | 0.564 | 88.14 | 42.39 | 144.4 |
| USDCAD | 117 | 0.462 | 0.00213 | 0.00114 | 0.002516 |
| USDJPY | 117 | 0.427 | 0.276 | 0.14 | 0.449 |
| XAUUSD | 113 | 0.602 | 6.761 | 3.477 | 9.698 |

## Out-of-sample accuracy by instrument

| instrument | trades | correct | incorrect | dojis | accuracy | p_value_vs_coinflip |
|---|---|---|---|---|---|---|
| AUDUSD | 94 | 49 | 43 | 2 | 0.5326 | 0.3012 |
| BTCUSD | 82 | 38 | 37 | 7 | 0.5067 | 0.5 |
| EURUSD | 82 | 41 | 41 | 0 | 0.5 | 0.5439 |
| GBPUSD | 94 | 49 | 41 | 4 | 0.5444 | 0.2304 |
| NAS100 | 82 | 42 | 36 | 4 | 0.5385 | 0.2858 |
| NZDUSD | 94 | 51 | 40 | 3 | 0.5604 | 0.1472 |
| SPX500 | 70 | 36 | 31 | 1 | 0.5373 | 0.3127 |
| US30 | 82 | 39 | 39 | 3 | 0.5 | 0.545 |
| USDCAD | 30 | 13 | 17 | 0 | 0.4333 | 0.8192 |
| USDJPY | 30 | 13 | 17 | 0 | 0.4333 | 0.8192 |
| XAUUSD | 82 | 43 | 38 | 1 | 0.5309 | 0.3285 |

## By year

| year | trades | correct | incorrect | accuracy |
|---|---|---|---|---|
| 2019 | 96 | 46 | 33 | 0.5823 |
| 2020 | 60 | 28 | 27 | 0.5091 |
| 2021 | 132 | 75 | 56 | 0.5725 |
| 2022 | 84 | 35 | 47 | 0.4268 |
| 2023 | 132 | 51 | 81 | 0.3864 |
| 2024 | 108 | 50 | 58 | 0.463 |
| 2025 | 102 | 82 | 20 | 0.8039 |
| 2026 | 108 | 47 | 58 | 0.4476 |

## Best exit configurations for CPI (measured, $100 risk/trade, conservative ambiguity)

| stop | target_r | exit_s | trades | win_rate | total_pnl | expectancy | profit_factor |
|---|---|---|---|---|---|---|---|
| atr1 |  | 300 | 819 | 0.3211 | 4.467e+04 | 54.54 | 1.6 |
| atr1 |  | 60 | 819 | 0.3407 | 4.323e+04 | 52.78 | 1.615 |
| atr1 |  | 900 | 819 | 0.293 | 3.716e+04 | 45.37 | 1.475 |
| atr2 |  | 60 | 819 | 0.3968 | 2.648e+04 | 32.33 | 1.523 |
| atr2 |  | 300 | 819 | 0.3919 | 2.648e+04 | 32.33 | 1.482 |
| atr2 |  | 900 | 819 | 0.3748 | 2.612e+04 | 31.9 | 1.451 |
| atr2 | 4 | 300 | 819 | 0.3993 | 1.665e+04 | 20.33 | 1.307 |
| atr2 | 4 | 900 | 819 | 0.3871 | 1.579e+04 | 19.28 | 1.277 |

## Supporting inputs used (never predicted)

Latest PPI print, WTI crude, retail gasoline, 5y breakevens, 2y yield, broad USD, VIX.

## Notes

_(qualitative observations go here)_

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
