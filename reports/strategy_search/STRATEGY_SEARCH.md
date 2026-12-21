# Strategy search: post-release signals x ICT/SMC filters (NFP / CPI / PPI only)

Verdict: **FAIL - no strategy survived out-of-sample**

Candidates searched: **47154** (with >= 100 pre-holdout trades). Signals: momentum, fade, surprise, liquidity-sweep reversal, displacement-FVG retrace. Filters: HTF 1h structure, 5m structure, premium/discount, Judas swing, Power of 3, FVG bias, order-block bias, opposite-side liquidity swept, NY-midnight-open side, OTE. Subsets: event x asset class.

Pass rule (fixed before the run): walk-forward AND holdout mean R > 0, each with release-clustered one-sided p < 0.05, holdout >= 20 releases.

## Out-of-sample

| run | trades | releases | win rate | mean R | total R | t (clustered) | p |
|---|---|---|---|---|---|---|---|
| walk-forward (real search) | 338 | 76 | 0.2988 | -0.1447 | -48.89 | -1.326 | 0.9055 |
| holdout (real search) | 78 | 14 | 0.1795 | -0.5947 | -46.38 | -3.496 | 0.998 |
| walk-forward (null: random direction) | 398 | 218 | 0.3116 | 0.0245 | 9.74 | 0.575 | 0.2831 |
| holdout (null) | 28 | 16 | 0.1071 | -3.465 | -97.02 | -2.33 | 0.9829 |

Final candidate (chosen on all pre-holdout data): `{'signal': 'momentum', 'entry_s': '15', 'exit_s': '900', 'stop': 'atr2', 'target_r': '0.0', 'filter': 'premium_discount', 'ev': 'CPI', 'asset_set': 'all'}`
In-sample for that candidate: {'trades': 411, 'releases': 93, 'win_rate': 0.4063, 'mean_r': 0.4249, 'total_r': 174.61, 't_release_clustered': 1.381, 'p_one_sided': 0.0853}

## Walk-forward folds (each chosen from earlier years only)

| fold | signal | entry_s | exit_s | stop | target_r | filter | ev | asset_set | train_t | trades | releases | win_rate | mean_r | total_r | t_release_clustered | p_one_sided |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2019 | momentum | 30 | 900 | atr2 | 0.0 | none | CPI | all | 2.96 | 77 | 12 | 0.2338 | -0.5646 | -43.47 | -2.714 | 0.9899 |
| 2020 | fade | 300 | 900 | atr2 | 2.0 | fvg_bias | NFP | all | 2.88 | 65 | 12 | 0.4308 | -0.2056 | -13.36 | -1.523 | 0.922 |
| 2021 | fade | 300 | 900 | atr2 | 2.0 | liquidity_swept_opposite | NFP | all | 1.98 | 38 | 12 | 0.3421 | -0.122 | -4.64 | 0.033 | 0.4872 |
| 2022 | fade | 300 | 900 | origin | 2.0 | power_of_3 | NFP | all | 3.03 | 24 | 11 | 0.375 | 0.1192 | 2.86 | 0.894 | 0.1963 |
| 2023 | momentum | 2 | 300 | atr2 | 0.0 | below_midnight_open | CPI | all | 4 | 67 | 11 | 0.1791 | -0.4001 | -26.81 | -1.034 | 0.8372 |
| 2024 | momentum | 2 | 900 | atr2 | 0.0 | premium_discount | CPI | all | 3.34 | 43 | 12 | 0.2558 | 0.684 | 29.41 | -0.47 | 0.6764 |
| 2025 | momentum | 15 | 900 | atr2 | 0.0 | below_midnight_open | CPI | all | 3.5 | 24 | 6 | 0.4167 | 0.2963 | 7.11 | -0.113 | 0.5427 |

## Top 15 pre-holdout candidates (IN-SAMPLE; selection bias - not evidence)

| signal | entry_s | exit_s | stop | target_r | filter | ev | asset_set | n | mean_r | t |
|---|---|---|---|---|---|---|---|---|---|---|
| momentum | 15 | 900 | atr2 | 0 | premium_discount | CPI | all | 411 | 0.4249 | 3.587 |
| momentum | 15 | 900 | atr2 | 0 | below_midnight_open | CPI | all | 431 | 0.4092 | 3.579 |
| momentum | 15 | 900 | atr2 | 0 | below_midnight_open | CPI | index | 102 | 1.237 | 3.51 |
| momentum | 15 | 120 | atr2 | 0 | premium_discount | CPI | index | 100 | 0.9406 | 3.489 |
| momentum | 15 | 300 | atr2 | 0 | premium_discount | CPI | index | 100 | 1.108 | 3.461 |
| momentum | 2 | 900 | atr2 | 0 | premium_discount | CPI | all | 339 | 0.5438 | 3.457 |
| momentum | 15 | 900 | atr2 | 0 | premium_discount | CPI | index | 100 | 1.237 | 3.43 |
| momentum | 15 | 120 | atr2 | 0 | below_midnight_open | CPI | index | 102 | 0.8698 | 3.364 |
| momentum | 15 | 900 | atr2 | 0 | none | CPI | index | 192 | 0.7443 | 3.319 |
| momentum | 2 | 300 | origin | 0 | premium_discount | all | index | 220 | 0.8647 | 3.287 |
| momentum | 15 | 300 | atr2 | 0 | below_midnight_open | CPI | index | 102 | 1.022 | 3.286 |
| momentum | 5 | 900 | atr2 | 0 | premium_discount | CPI | all | 373 | 0.4619 | 3.254 |
| momentum | 2 | 900 | atr2 | 0 | below_midnight_open | CPI | all | 355 | 0.482 | 3.223 |
| momentum | 2 | 900 | origin | 0 | premium_discount | all | index | 220 | 0.9406 | 3.179 |
| momentum | 15 | 900 | atr1 | 0 | below_midnight_open | CPI | index | 102 | 2.126 | 3.137 |

## Your plan on the holdout ($300 account, $100 per release)

```json
{
 "fixed": {
  "start": 300,
  "final_balance": 0.0,
  "withdrawn": 0.0,
  "total_wealth": 0.0,
  "net_profit": -300.0,
  "gross_profit": 166.94,
  "gross_loss": 466.94,
  "trades": 6,
  "wins": 1,
  "losses": 5,
  "skipped": 0,
  "win_rate": 0.1667,
  "max_drawdown_pct": 100.0,
  "longest_losing_streak": 3,
  "depleted": true
 },
 "withdraw": {
  "start": 300,
  "final_balance": 0.0,
  "withdrawn": 0.0,
  "total_wealth": 0.0,
  "net_profit": -300.0,
  "gross_profit": 166.94,
  "gross_loss": 466.94,
  "trades": 6,
  "wins": 1,
  "losses": 5,
  "skipped": 0,
  "win_rate": 0.1667,
  "max_drawdown_pct": 100.0,
  "longest_losing_streak": 3,
  "depleted": true
 }
}
```

## Limits

- Fills one second after the signal at the quoted bid/ask; real release fills slip more.
- Surprise is a proxy (no historical consensus).
- Not executable by this repository's scheduled jobs (tick data arrives ~1 h late). Paper research only.