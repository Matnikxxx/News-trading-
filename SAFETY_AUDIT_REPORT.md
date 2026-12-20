# Safety audit report

| Area | Risk | Control | Verified by |
|---|---|---|---|
| Look-ahead (price) | Features see the release candle or later bars | Bars are kept only if `ts + bar length <= T`. The live variant cuts at T-30 min | `test_technical_features_only_completed_bars`, code review |
| Look-ahead (history) | Spike threshold or outcome history uses the current or later releases | Expanding statistics are shifted by one release | `test_history_features_use_only_past` |
| Look-ahead (fundamentals) | Revised data or later releases leak in | First prints only; `release_utc < T`; supporting series filtered by publication date | `test_fundamentals_ignore_future_and_unpublished` |
| Look-ahead (news) | News published after T | `published_utc < T` filter; NaN before collection began | code review |
| Train/test leakage | Random splits, calibration on test data | Chronological folds; calibration and threshold set on the validation year only; holdout used once | `test_walk_forward_folds_are_chronological`; noise test |
| Overall leakage | Pipeline finds an "edge" in noise | The full pipeline is run on random outcomes and must score about 50% | `test_full_pipeline_on_noise_reports_no_edge` |
| Fabricated data | Missing prices or releases filled with guesses | Missing data stays missing (status `missing`, NaN); no synthetic data outside `tests/` | code review, data quality report |
| Prediction tampering | Editing a prediction after the outcome | Append-only JSONL, SHA-256 hash chain, refused after the release, committed before it | `test_prediction_chain`, `test_predict_refuses_after_release` |
| Overfitting | Repeated tuning against the same events | Holdout excluded from selection and hypothesis tests; retest only on new data; bootstrap CIs; Bonferroni in screens | code review |
| Accuracy inflation | Dojis or skips counted as wins | Dojis and NO TRADE reported separately | `test_scorecard_separates_dojis_and_skips` |
| Execution realism | Fills at mid, no spread, perfect stops | Real ask/bid ticks, gap fills, ambiguous same-second outcomes not resolved in our favour | `test_trade_target_stop_ambiguous_and_gap` |
| Money | "$100 margin = $100 max loss" assumption | Risk mode and margin mode kept separate; losses above the stake are reported | `test_leverage_sizing`, leverage report |
| Real orders | Accidental live trading | There is no broker order code. Paper trading only simulates | code review |
| Secrets | Keys in code or logs | Keys only through GitHub Secrets / env (`FRED_API_KEY`); the key is sent only as an API query parameter to api.stlouisfed.org and is never printed | code review |
| Impersonation | Spoofed browser User-Agent | Honest UA; optional user-chosen contact for BLS | code review |
| Pickle loading | A malicious model file | `data/models/production.pkl` is written only by this repo's workflows. Only accounts with write access can change it | documented risk |
| Scope | Other releases traded | Scope guards in the config, loaders, API and dashboard | `test_scope_is_exactly_three_events`, `test_load_events_scope_guard`, `test_api_endpoints` |
