# Live-executable variant (features cut 30 min before release)

This is what the scheduled GitHub prediction job can actually compute (Dukascopy publishes each hour of ticks ~1 min after it ends).

| year | trades | correct | incorrect | dojis | skipped | accuracy | p_value_vs_coinflip |
|---|---|---|---|---|---|---|---|
| 2019 | 300 | 134 | 129 | 37 | 96 | 0.5095 | 0.4026 |
| 2020 | 216 | 80 | 111 | 20 | 180 | 0.4188 | 0.9898 |
| 2021 | 396 | 219 | 174 | 2 | 0 | 0.5573 | 0.0132 |
| 2022 | 156 | 69 | 85 | 2 | 240 | 0.4481 | 0.9147 |
| 2023 | 395 | 162 | 230 | 2 | 0 | 0.4133 | 0.9998 |
| 2024 | 180 | 90 | 90 | 0 | 216 | 0.5 | 0.5297 |
| 2025 | 302 | 218 | 83 | 1 | 72 | 0.7243 | 0 |
| 2026 | 300 | 102 | 195 | 2 | 140 | 0.3434 | 1 |

## Models

| model | status | log_loss | brier | accuracy_traded | trades | coverage | p_value | folds_beating_50pct | folds |
|---|---|---|---|---|---|---|---|---|---|
| baseline_coin | ok | 0.6969 | 0.2518 | 0.5167 | 2573 | 1 | 0.0498 | 5 | 7 |
| baseline_prior | ok | 0.7036 | 0.2551 | 0.5058 | 1925 | 0.748 | 0.3143 | 4 | 7 |
| history_ts | ok | 0.7133 | 0.257 | 0.4857 | 1858 | 0.722 | 0.8933 | 3 | 7 |
| logreg | ok | 0.7256 | 0.2557 | 0.5325 | 1760 | 0.684 | 0.004 | 4 | 7 |
| rf | ok | 0.7396 | 0.2621 | 0.5008 | 2030 | 0.789 | 0.4819 | 3 | 7 |
| hgb | ok | 0.731 | 0.2588 | 0.5186 | 2188 | 0.85 | 0.0463 | 4 | 7 |
| lgbm | ok | 0.7217 | 0.258 | 0.5084 | 1977 | 0.768 | 0.2394 | 4 | 7 |
| mlp | ok | 0.706 | 0.2552 | 0.503 | 2081 | 0.809 | 0.403 | 4 | 7 |
| ensemble | ok | 0.7323 | 0.2595 | 0.4988 | 2154 | 0.837 | 0.5525 | 4 | 7 |
| fundamental_only | ok | 0.7084 | 0.2538 | 0.527 | 2053 | 0.798 | 0.0086 | 3 | 7 |
| technical_only | ok | 0.7119 | 0.2573 | 0.4962 | 2043 | 0.794 | 0.6406 | 3 | 7 |
| ict_only | ok | 0.7153 | 0.2577 | 0.4868 | 1871 | 0.727 | 0.8748 | 3 | 7 |
| news_only | ok | 0.7054 | 0.2559 | 0.4989 | 1841 | 0.716 | 0.5473 | 3 | 7 |
