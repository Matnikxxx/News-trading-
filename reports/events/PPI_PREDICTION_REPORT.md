# PPI prediction report

_Generated 2026-12-20 18:05 UTC. Model: **news_only**. Measured out-of-sample results only. Walk-forward: 2019-01-04 to 2025-06-12. Holdout (untouched until final evaluation, from 2025-07-01): 2025-07-03 to 2026-12-15. Data collected: 2017-01-06 to 2026-12-15._

## Overall

| segment | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy | p_value_vs_coinflip | BUY_accuracy | SELL_accuracy | SPIKE-UP_accuracy | SPIKE-DOWN_accuracy | spike_size_accuracy | avg_confidence | ece_traded | brier_all | avg_actual_range | avg_predicted_range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| holdout | 17 | 220 | 180 | 61 | 119 | 0 | 40 | 0.3389 | 1 | 0.34 |  | 0.3375 |  | 0.175 | 0.6713 | 0.3324 | 0.3199 | 41.5 | 19.65 |
| walk-forward | 78 | 858 | 594 | 277 | 282 | 32 | 264 | 0.4955 | 0.6002 | 0.588 | 0.381 | 0.4889 | 0.4483 | 0.3398 | 0.5603 | 0.0643 | 0.2541 | 21.97 | 7.472 |

## By year

| year | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy |
|---|---|---|---|---|---|---|---|---|
| 2019 | 12 | 132 | 96 | 39 | 43 | 14 | 36 | 0.4756 |
| 2020 | 12 | 132 | 96 | 28 | 51 | 14 | 36 | 0.3544 |
| 2021 | 12 | 132 | 132 | 73 | 58 | 1 | 0 | 0.5573 |
| 2022 | 12 | 132 | 36 | 18 | 18 | 0 | 96 | 0.5 |
| 2023 | 12 | 132 | 132 | 52 | 78 | 2 | 0 | 0.4 |
| 2024 | 12 | 132 | 36 | 19 | 17 | 0 | 96 | 0.5278 |
| 2025 | 10 | 110 | 102 | 74 | 27 | 1 | 8 | 0.7327 |
| 2026 | 13 | 176 | 144 | 35 | 109 | 0 | 32 | 0.2431 |

## By instrument

| instrument | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy |
|---|---|---|---|---|---|---|---|---|
| AUDUSD | 95 | 98 | 86 | 42 | 43 | 1 | 12 | 0.4941 |
| BTCUSD | 95 | 98 | 74 | 23 | 40 | 11 | 24 | 0.3651 |
| EURUSD | 95 | 98 | 74 | 32 | 39 | 3 | 24 | 0.4507 |
| GBPUSD | 95 | 98 | 86 | 42 | 43 | 1 | 12 | 0.4941 |
| NAS100 | 95 | 98 | 62 | 23 | 38 | 0 | 36 | 0.377 |
| NZDUSD | 95 | 98 | 86 | 41 | 44 | 1 | 12 | 0.4824 |
| SPX500 | 95 | 98 | 74 | 34 | 35 | 4 | 24 | 0.4928 |
| US30 | 95 | 98 | 62 | 24 | 33 | 4 | 36 | 0.4211 |
| USDCAD | 95 | 98 | 54 | 23 | 27 | 4 | 44 | 0.46 |
| USDJPY | 95 | 98 | 54 | 27 | 24 | 3 | 44 | 0.5294 |
| XAUUSD | 95 | 98 | 62 | 27 | 35 | 0 | 36 | 0.4355 |
