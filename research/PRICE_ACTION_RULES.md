# Price action and indicator research

In-sample descriptive screen over all collected releases. `bonferroni_sig` marks features significant after correcting for the number of features tested. Out-of-sample group tests are in BACKTEST_FINDINGS.md.

| feature | n | hit_rate_sign | best_orientation | edge | p_two_sided | reference | bonferroni_sig |
|---|---|---|---|---|---|---|---|
| pa_dist_lo30 | 3727 | 0.4628 | against | 0.0372 | 0 | zero | True |
| ta_bbpctb5 | 3804 | 0.5376 | with | 0.0376 | 0 | zero | True |
| ta_ema20_50_15m | 3804 | 0.5315 | with | 0.0315 | 0.0001 | zero | True |
| ta_macd5 | 3804 | 0.5273 | with | 0.0273 | 0.0008 | zero | True |
| pa_ret_240m | 3795 | 0.5241 | with | 0.0241 | 0.0031 | zero | False |
| ta_h1_ema_slope | 3793 | 0.5223 | with | 0.0223 | 0.0064 | zero | False |
| ta_rsi5 | 3804 | 0.5208 | with | 0.0208 | 0.0109 | median | False |
| pa_ret_60m | 3791 | 0.5204 | with | 0.0204 | 0.0124 | zero | False |
| ta_price_vs_ema20_15m | 3804 | 0.5189 | with | 0.0189 | 0.0204 | zero | False |
| pa_ret_30m | 3775 | 0.5166 | with | 0.0166 | 0.0436 | zero | False |
| pa_ret_5m | 3763 | 0.4839 | against | 0.0161 | 0.0504 | zero | False |
| ta_vwap_dev | 3804 | 0.515 | with | 0.015 | 0.0669 | zero | False |
| vol_compression | 3804 | 0.4871 | against | 0.0129 | 0.1158 | median | False |
| vol_atr1_over_atr5 | 3804 | 0.4929 | against | 0.0071 | 0.3902 | median | False |
| vol_atr5_over_atrh | 3804 | 0.4934 | against | 0.0066 | 0.4269 | median | False |
| ta_rsi1 | 3804 | 0.5066 | with | 0.0066 | 0.4269 | median | False |
| vol_tickvol_ratio | 3800 | 0.4945 | against | 0.0055 | 0.506 | median | False |
| pa_ret_15m | 3778 | 0.5053 | with | 0.0053 | 0.5258 | zero | False |
| pa_dist_hi30 | 3804 | 0.4976 | against | 0.0024 | 0.7828 | median | False |
| vol_atr5_rel_price | 3804 | 0.4982 | against | 0.0018 | 0.8331 | median | False |
| pa_range30_atr | 3804 | 0.4987 | against | 0.0013 | 0.884 | median | False |

## Proven rules

- pa_dist_lo30: hit 0.4628 (against), n=3727
- ta_bbpctb5: hit 0.5376 (with), n=3804
- ta_ema20_50_15m: hit 0.5315 (with), n=3804
- ta_macd5: hit 0.5273 (with), n=3804

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
