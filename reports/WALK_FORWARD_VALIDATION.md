# Walk-forward validation

_Generated 2026-12-20 18:05 UTC. Model: **news_only**. Measured out-of-sample results only. Walk-forward: 2019-01-04 to 2025-06-12. Holdout (untouched until final evaluation, from 2025-07-01): 2025-07-03 to 2026-12-15. Data collected: 2017-01-06 to 2026-12-15._

Each fold trains on all releases before the previous year, calibrates on the previous year, tests on the year.

| fold | events_evaluated | predictions | trades | correct | incorrect | dojis | skipped | accuracy | p_value_vs_coinflip | BUY_accuracy | SELL_accuracy | SPIKE-UP_accuracy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2019 | 36 | 396 | 300 | 134 | 129 | 37 | 96 | 0.5095 | 0.4026 | 0.5266 | 0.4655 | 0.5385 |
| 2020 | 36 | 396 | 216 | 80 | 111 | 20 | 180 | 0.4188 | 0.9898 | 0.5 | 0.4087 |  |
| 2021 | 36 | 396 | 396 | 219 | 174 | 2 | 0 | 0.5573 | 0.0132 | 0.5568 |  | 0.561 |
| 2022 | 36 | 396 | 156 | 69 | 85 | 2 | 240 | 0.4481 | 0.9147 | 0.4404 |  | 0.4667 |
| 2023 | 36 | 395 | 395 | 162 | 230 | 2 | 0 | 0.4133 | 0.9998 |  | 0.4093 |  |
| 2024 | 36 | 396 | 180 | 90 | 90 | 0 | 216 | 0.5 | 0.5297 | 0.4493 |  | 0.6667 |
| 2025 | 18 | 198 | 198 | 129 | 68 | 1 | 0 | 0.6548 | 0 | 0.6567 |  | 0.6508 |
| holdout | 50 | 616 | 404 | 191 | 210 | 2 | 212 | 0.4763 | 0.841 | 0.5198 |  | 0.4027 |
