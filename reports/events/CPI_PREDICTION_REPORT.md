# CPI prediction report

_Generated 2026-12-20 18:05 UTC. Model: **news_only**. Measured out-of-sample results only. Walk-forward: 2019-01-04 to 2025-06-12. Holdout (untouched until final evaluation, from 2025-07-01): 2025-07-03 to 2026-12-15. Data collected: 2017-01-06 to 2026-12-15._

## Overall

| segment | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy | p_value_vs_coinflip | BUY_accuracy | SELL_accuracy | SPIKE-UP_accuracy | SPIKE-DOWN_accuracy | spike_size_accuracy | avg_confidence | ece_traded | brier_all | avg_actual_range | avg_predicted_range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| holdout | 16 | 176 | 144 | 82 | 59 | 2 | 32 | 0.5816 | 0.0318 | 0.6506 |  | 0.4828 |  | 0.1724 | 0.6788 | 0.0972 | 0.2546 | 87.57 | 56.15 |
| walk-forward | 78 | 858 | 678 | 332 | 321 | 23 | 180 | 0.5084 | 0.3478 | 0.5225 | 0.3592 | 0.6387 | 0.4074 | 0.341 | 0.5854 | 0.0762 | 0.258 | 50.78 | 15.01 |

## By year

| year | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy |
|---|---|---|---|---|---|---|---|---|
| 2019 | 12 | 132 | 96 | 46 | 33 | 17 | 36 | 0.5823 |
| 2020 | 12 | 132 | 60 | 28 | 27 | 3 | 72 | 0.5091 |
| 2021 | 12 | 132 | 132 | 75 | 56 | 1 | 0 | 0.5725 |
| 2022 | 12 | 132 | 84 | 35 | 47 | 2 | 48 | 0.4268 |
| 2023 | 12 | 132 | 132 | 51 | 81 | 0 | 0 | 0.3864 |
| 2024 | 12 | 132 | 108 | 50 | 58 | 0 | 24 | 0.463 |
| 2025 | 10 | 110 | 102 | 82 | 20 | 0 | 8 | 0.8039 |
| 2026 | 12 | 132 | 108 | 47 | 58 | 2 | 24 | 0.4476 |

## By instrument

| instrument | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy |
|---|---|---|---|---|---|---|---|---|
| AUDUSD | 94 | 94 | 94 | 49 | 43 | 2 | 0 | 0.5326 |
| BTCUSD | 94 | 94 | 82 | 38 | 37 | 7 | 12 | 0.5067 |
| EURUSD | 94 | 94 | 82 | 41 | 41 | 0 | 12 | 0.5 |
| GBPUSD | 94 | 94 | 94 | 49 | 41 | 4 | 0 | 0.5444 |
| NAS100 | 94 | 94 | 82 | 42 | 36 | 4 | 12 | 0.5385 |
| NZDUSD | 94 | 94 | 94 | 51 | 40 | 3 | 0 | 0.5604 |
| SPX500 | 94 | 94 | 70 | 36 | 31 | 1 | 24 | 0.5373 |
| US30 | 94 | 94 | 82 | 39 | 39 | 3 | 12 | 0.5 |
| USDCAD | 94 | 94 | 30 | 13 | 17 | 0 | 64 | 0.4333 |
| USDJPY | 94 | 94 | 30 | 13 | 17 | 0 | 64 | 0.4333 |
| XAUUSD | 94 | 94 | 82 | 43 | 38 | 1 | 12 | 0.5309 |
