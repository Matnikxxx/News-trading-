# NFP strategy research

Scope: first one-minute candle after the official NFP release (08:30 ET). Model: news_only.

## Verdict

No statistically significant directional edge in walk-forward testing. No rule is promoted to PROVEN.

Walk-forward: 569 trades, 274 correct, 284 incorrect, 9 dojis, 288 skipped (NO TRADE); accuracy 0.491, p=0.6793. Holdout: 80 trades, accuracy 0.6, p=0.0465.

## How the first minute behaves (all collected releases, descriptive)

| instrument | releases | bull_rate | median_range | median_abs_body | spike_threshold_latest |
|---|---|---|---|---|---|
| AUDUSD | 122 | 0.566 | 0.00212 | 0.00129 | 0.00257 |
| BTCUSD | 98 | 0.51 | 177.4 | 83.8 | 184.6 |
| EURUSD | 122 | 0.525 | 0.00284 | 0.00175 | 0.00332 |
| GBPUSD | 121 | 0.529 | 0.0028 | 0.00171 | 0.00337 |
| NAS100 | 121 | 0.579 | 47.44 | 20.53 | 59.54 |
| NZDUSD | 121 | 0.562 | 0.00193 | 0.00141 | 0.00237 |
| SPX500 | 120 | 0.583 | 12.45 | 5.6 | 13.96 |
| US30 | 120 | 0.542 | 86.84 | 45.5 | 95.89 |
| USDCAD | 121 | 0.413 | 0.00276 | 0.00185 | 0.00359 |
| USDJPY | 121 | 0.529 | 0.325 | 0.222 | 0.474 |
| XAUUSD | 119 | 0.479 | 8.36 | 4.907 | 9.353 |

## Out-of-sample accuracy by instrument

| instrument | trades | correct | incorrect | dojis | accuracy | p_value_vs_coinflip |
|---|---|---|---|---|---|---|
| AUDUSD | 98 | 53 | 45 | 0 | 0.5408 | 0.2398 |
| BTCUSD | 61 | 31 | 25 | 5 | 0.5536 | 0.2522 |
| EURUSD | 42 | 18 | 24 | 0 | 0.4286 | 0.86 |
| GBPUSD | 86 | 44 | 41 | 1 | 0.5176 | 0.4142 |
| NAS100 | 42 | 21 | 21 | 0 | 0.5 | 0.5612 |
| NZDUSD | 98 | 52 | 45 | 1 | 0.5361 | 0.2713 |
| SPX500 | 42 | 17 | 24 | 1 | 0.4146 | 0.8945 |
| US30 | 54 | 24 | 30 | 0 | 0.4444 | 0.8296 |
| USDCAD | 54 | 27 | 26 | 1 | 0.5094 | 0.5 |
| USDJPY | 30 | 16 | 14 | 0 | 0.5333 | 0.4278 |
| XAUUSD | 42 | 19 | 21 | 0 | 0.475 | 0.6821 |

## By year

| year | trades | correct | incorrect | accuracy |
|---|---|---|---|---|
| 2019 | 108 | 49 | 53 | 0.4804 |
| 2020 | 60 | 24 | 33 | 0.4211 |
| 2021 | 132 | 71 | 60 | 0.542 |
| 2022 | 36 | 16 | 20 | 0.4444 |
| 2023 | 131 | 59 | 71 | 0.4538 |
| 2024 | 36 | 21 | 15 | 0.5833 |
| 2025 | 98 | 62 | 36 | 0.6327 |
| 2026 | 48 | 20 | 28 | 0.4167 |

## Best exit configurations for NFP (measured, $100 risk/trade, conservative ambiguity)

| stop | target_r | exit_s | trades | win_rate | total_pnl | expectancy | profit_factor |
|---|---|---|---|---|---|---|---|
| atr1 |  | 300 | 645 | 0.2186 | 1.275e+04 | 19.77 | 1.215 |
| atr1 |  | 60 | 645 | 0.2465 | 1.176e+04 | 18.23 | 1.211 |
| atr1 |  | 900 | 645 | 0.1907 | 1.048e+04 | 16.24 | 1.171 |
| atr2 |  | 60 | 645 | 0.3566 | 9983 | 15.48 | 1.243 |
| atr2 | 4 | 60 | 645 | 0.3612 | 9324 | 14.46 | 1.229 |
| atr2 |  | 300 | 645 | 0.3147 | 8944 | 13.87 | 1.194 |
| atr2 | 3 | 60 | 645 | 0.369 | 7543 | 11.69 | 1.187 |
| atr2 |  | 900 | 645 | 0.2729 | 6769 | 10.49 | 1.137 |

## Supporting inputs used (never predicted)

ADP private employment, initial and continuing jobless claims, JOLTS openings, 2y yield, broad USD, VIX, latest CPI print.

## Notes

_(qualitative observations go here)_

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
