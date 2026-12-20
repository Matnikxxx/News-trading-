# NFP prediction report

_Generated 2026-12-20 18:05 UTC. Model: **news_only**. Measured out-of-sample results only. Walk-forward: 2019-01-04 to 2025-06-12. Holdout (untouched until final evaluation, from 2025-07-01): 2025-07-03 to 2026-12-15. Data collected: 2017-01-06 to 2026-12-15._

## Overall

| segment | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy | p_value_vs_coinflip | BUY_accuracy | SELL_accuracy | SPIKE-UP_accuracy | SPIKE-DOWN_accuracy | spike_size_accuracy | avg_confidence | ece_traded | brier_all | avg_actual_range | avg_predicted_range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| holdout | 17 | 220 | 80 | 48 | 32 | 0 | 140 | 0.6 | 0.0465 | 0.6232 |  | 0.4545 |  | 0.3636 | 0.6686 | 0.0686 | 0.2368 | 63.29 | 50.55 |
| walk-forward | 78 | 857 | 569 | 274 | 284 | 9 | 288 | 0.491 | 0.6793 | 0.5015 | 0.5071 | 0.55 | 0.3023 | 0.2169 | 0.567 | 0.0754 | 0.2555 | 39.45 | 19.85 |

## By year

| year | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy |
|---|---|---|---|---|---|---|---|---|
| 2019 | 12 | 132 | 108 | 49 | 53 | 6 | 24 | 0.4804 |
| 2020 | 12 | 132 | 60 | 24 | 33 | 3 | 72 | 0.4211 |
| 2021 | 12 | 132 | 132 | 71 | 60 | 0 | 0 | 0.542 |
| 2022 | 12 | 132 | 36 | 16 | 20 | 0 | 96 | 0.4444 |
| 2023 | 12 | 131 | 131 | 59 | 71 | 0 | 0 | 0.4538 |
| 2024 | 12 | 132 | 36 | 21 | 15 | 0 | 96 | 0.5833 |
| 2025 | 11 | 154 | 98 | 62 | 36 | 0 | 56 | 0.6327 |
| 2026 | 12 | 132 | 48 | 20 | 28 | 0 | 84 | 0.4167 |

## By instrument

| instrument | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy |
|---|---|---|---|---|---|---|---|---|
| AUDUSD | 95 | 98 | 98 | 53 | 45 | 0 | 0 | 0.5408 |
| BTCUSD | 94 | 97 | 61 | 31 | 25 | 5 | 36 | 0.5536 |
| EURUSD | 95 | 98 | 42 | 18 | 24 | 0 | 56 | 0.4286 |
| GBPUSD | 95 | 98 | 86 | 44 | 41 | 1 | 12 | 0.5176 |
| NAS100 | 95 | 98 | 42 | 21 | 21 | 0 | 56 | 0.5 |
| NZDUSD | 95 | 98 | 98 | 52 | 45 | 1 | 0 | 0.5361 |
| SPX500 | 95 | 98 | 42 | 17 | 24 | 1 | 56 | 0.4146 |
| US30 | 95 | 98 | 54 | 24 | 30 | 0 | 44 | 0.4444 |
| USDCAD | 95 | 98 | 54 | 27 | 26 | 1 | 44 | 0.5094 |
| USDJPY | 95 | 98 | 30 | 16 | 14 | 0 | 68 | 0.5333 |
| XAUUSD | 95 | 98 | 42 | 19 | 21 | 0 | 56 | 0.475 |
