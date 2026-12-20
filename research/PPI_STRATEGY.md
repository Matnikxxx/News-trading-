# PPI strategy research

Scope: first one-minute candle after the official PPI release (08:30 ET). Model: news_only.

## Verdict

No statistically significant directional edge in walk-forward testing. No rule is promoted to PROVEN.

Walk-forward: 594 trades, 277 correct, 282 incorrect, 32 dojis, 264 skipped (NO TRADE); accuracy 0.4955, p=0.6002. Holdout: 180 trades, accuracy 0.3389, p=1.0.

## How the first minute behaves (all collected releases, descriptive)

| instrument | releases | bull_rate | median_range | median_abs_body | spike_threshold_latest |
|---|---|---|---|---|---|
| AUDUSD | 119 | 0.563 | 0.00066 | 0.00036 | 0.0008 |
| BTCUSD | 98 | 0.5 | 100.6 | 47.8 | 107.8 |
| EURUSD | 119 | 0.513 | 0.00079 | 0.00038 | 0.00107 |
| GBPUSD | 121 | 0.554 | 0.00088 | 0.00047 | 0.00102 |
| NAS100 | 110 | 0.482 | 29.63 | 12.29 | 34.9 |
| NZDUSD | 119 | 0.538 | 0.00067 | 0.00033 | 0.00076 |
| SPX500 | 114 | 0.474 | 5.909 | 2.213 | 7.415 |
| US30 | 109 | 0.477 | 33.98 | 17.5 | 41.93 |
| USDCAD | 117 | 0.53 | 0.00081 | 0.00039 | 0.00098 |
| USDJPY | 118 | 0.517 | 0.099 | 0.0535 | 0.138 |
| XAUUSD | 122 | 0.533 | 3.396 | 1.183 | 3.67 |

## Out-of-sample accuracy by instrument

| instrument | trades | correct | incorrect | dojis | accuracy | p_value_vs_coinflip |
|---|---|---|---|---|---|---|
| AUDUSD | 86 | 42 | 43 | 1 | 0.4941 | 0.5858 |
| BTCUSD | 74 | 23 | 40 | 11 | 0.3651 | 0.9887 |
| EURUSD | 74 | 32 | 39 | 3 | 0.4507 | 0.8288 |
| GBPUSD | 86 | 42 | 43 | 1 | 0.4941 | 0.5858 |
| NAS100 | 62 | 23 | 38 | 0 | 0.377 | 0.9802 |
| NZDUSD | 86 | 41 | 44 | 1 | 0.4824 | 0.6677 |
| SPX500 | 74 | 34 | 35 | 4 | 0.4928 | 0.595 |
| US30 | 62 | 24 | 33 | 4 | 0.4211 | 0.9076 |
| USDCAD | 54 | 23 | 27 | 4 | 0.46 | 0.7601 |
| USDJPY | 54 | 27 | 24 | 3 | 0.5294 | 0.3899 |
| XAUUSD | 62 | 27 | 35 | 0 | 0.4355 | 0.8736 |

## By year

| year | trades | correct | incorrect | accuracy |
|---|---|---|---|---|
| 2019 | 96 | 39 | 43 | 0.4756 |
| 2020 | 96 | 28 | 51 | 0.3544 |
| 2021 | 132 | 73 | 58 | 0.5573 |
| 2022 | 36 | 18 | 18 | 0.5 |
| 2023 | 132 | 52 | 78 | 0.4 |
| 2024 | 36 | 19 | 17 | 0.5278 |
| 2025 | 102 | 74 | 27 | 0.7327 |
| 2026 | 144 | 35 | 109 | 0.2431 |

## Best exit configurations for PPI (measured, $100 risk/trade, conservative ambiguity)

| stop | target_r | exit_s | trades | win_rate | total_pnl | expectancy | profit_factor |
|---|---|---|---|---|---|---|---|
| atr2 | 3 | 900 | 764 | 0.3796 | -1.08e+04 | -14.14 | 0.745 |
| atr2 | 4 | 900 | 764 | 0.3783 | -1.107e+04 | -14.5 | 0.739 |
| atr2 | 2 | 900 | 764 | 0.3887 | -1.148e+04 | -15.03 | 0.725 |
| exp_range | 4 | 900 | 764 | 0.3076 | -1.312e+04 | -17.17 | 0.753 |
| atr2 | 4 | 300 | 764 | 0.3364 | -1.339e+04 | -17.52 | 0.663 |
| atr2 | 3 | 300 | 764 | 0.3377 | -1.349e+04 | -17.66 | 0.659 |
| atr2 |  | 900 | 764 | 0.3783 | -1.353e+04 | -17.71 | 0.681 |
| atr2 |  | 300 | 764 | 0.3364 | -1.407e+04 | -18.42 | 0.645 |

## Supporting inputs used (never predicted)

Latest CPI print, WTI crude, PPI all-commodities, 2y yield, broad USD, VIX.

## Notes

_(qualitative observations go here)_

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
