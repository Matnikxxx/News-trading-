# ICT / Smart-Money concept research

Concepts implemented in analysis/ict_smc.py, liquidity.py, market_structure.py (FVG, IFVG, BPR, order/breaker/mitigation blocks, premium/discount, OTE, Judas swing, Power of Three, PDH/PDL, PWH/PWL, Asia/London ranges, equal highs/lows, sweeps, BOS/CHoCH, displacement). None is assumed to work.

In-sample descriptive screen over all collected releases. `bonferroni_sig` marks features significant after correcting for the number of features tested. Out-of-sample group tests are in BACKTEST_FINDINGS.md.

| feature | n | hit_rate_sign | best_orientation | edge | p_two_sided | reference | bonferroni_sig |
|---|---|---|---|---|---|---|---|
| liq_dist_pdl | 3802 | 0.4548 | against | 0.0452 | 0 | zero | True |
| ict_pd_prevday | 3802 | 0.5452 | with | 0.0452 | 0 | zero | True |
| liq_dist_london_lo | 3802 | 0.4698 | against | 0.0302 | 0.0002 | zero | True |
| liq_swept_london_lo | 1673 | 0.5445 | with | 0.0445 | 0.0003 | zero | True |
| liq_dist_asia_lo | 3673 | 0.4715 | against | 0.0285 | 0.0006 | zero | True |
| ict_fvg_open_balance | 3304 | 0.5285 | with | 0.0285 | 0.0011 | zero | True |
| ict_fvg_open_below_dist | 2390 | 0.469 | against | 0.031 | 0.0026 | median | False |
| ms_bos_5m | 1334 | 0.539 | with | 0.039 | 0.0048 | zero | False |
| ict_fvg_last_dir | 3803 | 0.5227 | with | 0.0227 | 0.0053 | zero | False |
| ict_judas | 1285 | 0.5385 | with | 0.0385 | 0.0062 | zero | False |
| liq_swept_asia_lo | 1200 | 0.5358 | with | 0.0358 | 0.0141 | zero | False |
| ict_pd_day | 3804 | 0.5192 | with | 0.0192 | 0.0187 | median | False |
| ms_choch_5m | 383 | 0.5561 | with | 0.0561 | 0.0317 | zero | False |
| ict_po3 | 1355 | 0.5292 | with | 0.0292 | 0.0341 | zero | False |
| liq_swept_pdh | 577 | 0.5442 | with | 0.0442 | 0.0373 | zero | False |
| liq_swept_asia_hi | 1234 | 0.53 | with | 0.03 | 0.0377 | zero | False |
| ict_ob_last_dir | 2586 | 0.5197 | with | 0.0197 | 0.047 | zero | False |
| ict_ifvg_last_dir | 3803 | 0.5162 | with | 0.0162 | 0.0479 | zero | False |
| liq_dist_pwl | 3793 | 0.4846 | against | 0.0154 | 0.0596 | zero | False |
| liq_eq_lows | 2362 | 0.5178 | with | 0.0178 | 0.0877 | median | False |
| ms_choch_1h | 379 | 0.5435 | with | 0.0435 | 0.1001 | zero | False |
| liq_dist_pdh | 3804 | 0.5134 | with | 0.0134 | 0.1015 | zero | False |
| ict_breaker_last_dir | 1913 | 0.5186 | with | 0.0186 | 0.1095 | zero | False |
| ict_fvg_open_above_dist | 2242 | 0.5161 | with | 0.0161 | 0.1337 | median | False |
| ict_vs_midnight_open | 3799 | 0.5112 | with | 0.0112 | 0.1729 | zero | False |
| ms_displacement_5m | 555 | 0.5297 | with | 0.0297 | 0.1743 | zero | False |
| liq_sweep_net | 2550 | 0.5129 | with | 0.0129 | 0.198 | zero | False |
| liq_dist_pwh | 3793 | 0.5102 | with | 0.0102 | 0.2172 | zero | False |
| ict_ote | 340 | 0.5324 | with | 0.0324 | 0.2547 | zero | False |
| liq_swept_london_hi | 1652 | 0.5109 | with | 0.0109 | 0.3892 | zero | False |
| liq_swept_pdl | 476 | 0.5189 | with | 0.0189 | 0.4359 | zero | False |
| ms_bos_1h | 1266 | 0.5111 | with | 0.0111 | 0.448 | zero | False |
| ms_trend_1h | 2343 | 0.5079 | with | 0.0079 | 0.457 | zero | False |
| ict_bpr_present | 238 | 0.479 | against | 0.021 | 0.5597 | median | False |
| liq_dist_london_hi | 3796 | 0.5047 | with | 0.0047 | 0.57 | zero | False |
| liq_eq_highs | 2407 | 0.4948 | against | 0.0052 | 0.6247 | median | False |
| ms_trend_5m | 2344 | 0.5047 | with | 0.0047 | 0.6645 | zero | False |
| liq_dist_asia_hi | 3673 | 0.4974 | against | 0.0026 | 0.7665 | zero | False |
| ict_mitigation_count | 2767 | 0.5027 | with | 0.0027 | 0.7901 | median | False |
| ict_in_ob_dir | 382 | 0.5 | with | 0 | 1 | zero | False |

## Verdict

Significant after correction: liq_dist_pdl, ict_pd_prevday, liq_dist_london_lo, liq_swept_london_lo, liq_dist_asia_lo, ict_fvg_open_balance

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
