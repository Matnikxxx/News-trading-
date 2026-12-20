# Model comparison (identical walk-forward folds, holdout excluded)

_Generated 2026-12-20 18:05 UTC. Model: **news_only**. Measured out-of-sample results only. Walk-forward: 2019-01-04 to 2025-06-12. Holdout (untouched until final evaluation, from 2025-07-01): 2025-07-03 to 2026-12-15. Data collected: 2017-01-06 to 2026-12-15._

Selection rule: lowest walk-forward log loss among non-baseline models. Baselines show what 'no skill' scores.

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
