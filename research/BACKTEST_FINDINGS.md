# Backtest findings

## Headline (measured)

- Model: news_only
- Walk-forward period: 2019-01-04 to 2025-06-12
- Walk-forward: 1841 trades, 883 correct, 887 incorrect, accuracy 0.4989, p vs coin flip 0.5473
- Holdout 2025-07-03 to 2026-12-15: 404 trades, accuracy 0.4763, p 0.841

### Yearly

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


## Feature families alone vs prior baseline (out-of-sample)

| group | traded_accuracy | trades | delta_logloss_vs_prior | ci_low | ci_high | verdict |
|---|---|---|---|---|---|---|
| price_action | 0.5075 | 1925 | 0.02987 | 0.01785 | 0.04266 | worse than prior |
| volatility | 0.5044 | 1915 | 0.03071 | 0.0187 | 0.04327 | worse than prior |
| indicators | 0.5127 | 2003 | 0.00442 | -0.00318 | 0.01229 | no measurable signal |
| structure | 0.4748 | 1763 | 0.01837 | 0.00883 | 0.0289 | worse than prior |
| liquidity | 0.4964 | 1515 | 0.01428 | 0.00538 | 0.02443 | worse than prior |
| ict_smc | 0.485 | 1701 | 0.00245 | -0.00318 | 0.00881 | no measurable signal |
| fundamental | 0.527 | 1979 | 0.00481 | -0.00446 | 0.01478 | no measurable signal |
| news | 0.4989 | 1770 | 0.00174 | -0.00254 | 0.00578 | no measurable signal |
| history | 0.4857 | 1814 | 0.00965 | 0.00065 | 0.01953 | worse than prior |

## Models

| model | status | log_loss | brier | accuracy_traded | trades | coverage | p_value | folds_beating_50pct | folds |
|---|---|---|---|---|---|---|---|---|---|
| baseline_coin | ok | 0.6969 | 0.2518 | 0.5167 | 2573 | 1 | 0.0498 | 5 | 7 |
| baseline_prior | ok | 0.7036 | 0.2551 | 0.5058 | 1925 | 0.748 | 0.3143 | 4 | 7 |
| history_ts | ok | 0.7133 | 0.257 | 0.4857 | 1858 | 0.722 | 0.8933 | 3 | 7 |
| logreg | ok | 0.7072 | 0.2542 | 0.5295 | 2095 | 0.814 | 0.0043 | 3 | 7 |
| rf | ok | 0.7235 | 0.2587 | 0.4855 | 2055 | 0.799 | 0.9043 | 4 | 7 |
| hgb | ok | 0.7263 | 0.2615 | 0.5017 | 2110 | 0.82 | 0.4473 | 4 | 7 |
| lgbm | ok | 0.7209 | 0.2598 | 0.4987 | 2083 | 0.81 | 0.5534 | 3 | 7 |
| mlp | ok | 0.7181 | 0.2571 | 0.5089 | 2033 | 0.79 | 0.2219 | 3 | 7 |
| ensemble | ok | 0.7332 | 0.2606 | 0.4752 | 1991 | 0.774 | 0.9859 | 2 | 7 |
| fundamental_only | ok | 0.7084 | 0.2538 | 0.527 | 2053 | 0.798 | 0.0086 | 3 | 7 |
| technical_only | ok | 0.706 | 0.2545 | 0.4891 | 2086 | 0.811 | 0.8414 | 3 | 7 |
| ict_only | ok | 0.7067 | 0.255 | 0.4857 | 2229 | 0.866 | 0.91 | 4 | 7 |
| news_only | ok | 0.7054 | 0.2559 | 0.4989 | 1841 | 0.716 | 0.5473 | 3 | 7 |

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
