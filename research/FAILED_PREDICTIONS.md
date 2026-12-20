# Failed predictions

1097 wrong directional calls out-of-sample.

## Failure patterns (flag present vs absent)

| flag | n_with_flag | accuracy_with_flag | accuracy_without | share_of_failures | gap |
|---|---|---|---|---|---|
| sweep_against | 776 | 0.4652 | 0.5111 | 0.3783 | -0.0459 |
| momentum_contradiction | 747 | 0.4793 | 0.5028 | 0.3546 | -0.0235 |
| structure_contradiction | 651 | 0.4793 | 0.5013 | 0.309 | -0.022 |
| compressed_vol | 25 | 0.48 | 0.4949 | 0.0119 | -0.0149 |
| overconfident | 887 | 0.487 | 0.5 | 0.4148 | -0.013 |
| high_disagreement | 317 | 0.4858 | 0.4962 | 0.1486 | -0.0104 |
| extended_pre_move | 248 | 0.496 | 0.4945 | 0.1139 | 0.0015 |

## Most recent 60 failures

| event_id | instrument | fold | signal | confidence | direction | body | range | flag_momentum_contradiction | flag_structure_contradiction | flag_overconfident | flag_sweep_against | flag_high_disagreement | flag_compressed_vol | flag_extended_pre_move | range_error_ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PPI_2026-09-10 | BTCUSD | holdout | BUY | 0.6667 | BEAR | -44.5 | 575.4 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 6.597 |
| PPI_2026-09-10 | AUDUSD | holdout | BUY | 0.6806 | BEAR | -0.00024 | 0.00083 | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 1.409 |
| PPI_2026-09-10 | NAS100 | holdout | BUY | 0.6667 | BEAR | -16.08 | 53.08 | 1 | 0 | 1 | 1 | 0 | 0 | 1 | 1.131 |
| CPI_2026-09-11 | XAUUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -44.46 | 55.72 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2.4 |
| CPI_2026-09-11 | SPX500 | holdout | BUY | 0.6806 | BEAR | -26.18 | 28.77 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1.856 |
| CPI_2026-09-11 | NZDUSD | holdout | BUY | 0.6806 | BEAR | -0.00168 | 0.00192 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1.207 |
| CPI_2026-09-11 | GBPUSD | holdout | BUY | 0.6806 | BEAR | -0.00298 | 0.00378 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2.279 |
| CPI_2026-09-11 | EURUSD | holdout | BUY | 0.6667 | BEAR | -0.00217 | 0.00247 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 1.725 |
| CPI_2026-09-11 | BTCUSD | holdout | BUY | 0.6806 | BEAR | -659.1 | 1109 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2.661 |
| CPI_2026-09-11 | AUDUSD | holdout | BUY | 0.6806 | BEAR | -0.00175 | 0.0023 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1.443 |
| CPI_2026-09-11 | NAS100 | holdout | BUY | 0.6806 | BEAR | -8.446 | 47.47 | 0 | 1 | 1 | 0 | 0 | 0 | 1 | 0.447 |
| CPI_2026-10-14 | US30 | holdout | SPIKE-UP | 0.6787 | BEAR | -15.93 | 109.5 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0.94 |
| CPI_2026-10-14 | NZDUSD | holdout | BUY | 0.6806 | BEAR | -0.00221 | 0.00221 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1.746 |
| CPI_2026-10-14 | XAUUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -24.47 | 37.25 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1.906 |
| CPI_2026-10-14 | GBPUSD | holdout | BUY | 0.6806 | BEAR | -0.00439 | 0.00453 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 3.014 |
| CPI_2026-10-14 | EURUSD | holdout | BUY | 0.6667 | BEAR | -0.00398 | 0.00403 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 2.169 |
| CPI_2026-10-14 | BTCUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -937.6 | 1175 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 3.5 |
| CPI_2026-10-14 | AUDUSD | holdout | BUY | 0.6806 | BEAR | -0.00228 | 0.00238 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1.68 |
| CPI_2026-10-14 | NAS100 | holdout | SPIKE-UP | 0.6806 | BEAR | -197 | 198 | 0 | 1 | 1 | 0 | 0 | 0 | 1 | 1.765 |
| PPI_2026-10-15 | XAUUSD | holdout | SPIKE-UP | 0.6667 | BEAR | -9.5 | 24.34 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 3.42 |
| PPI_2026-10-15 | US30 | holdout | SPIKE-UP | 0.6667 | BEAR | -49.44 | 135.5 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2.31 |
| PPI_2026-10-15 | SPX500 | holdout | SPIKE-UP | 0.6667 | BEAR | -11.01 | 23.14 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2.763 |
| PPI_2026-10-15 | NZDUSD | holdout | BUY | 0.6806 | BEAR | -0.00028 | 0.00104 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1.865 |
| PPI_2026-10-15 | GBPUSD | holdout | BUY | 0.6806 | BEAR | -0.00049 | 0.00161 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 2.926 |
| PPI_2026-10-15 | EURUSD | holdout | BUY | 0.6667 | BEAR | -0.0005 | 0.00183 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 2.75 |
| PPI_2026-10-15 | BTCUSD | holdout | SPIKE-UP | 0.6667 | BEAR | -232.5 | 475.9 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 4.562 |
| PPI_2026-10-15 | AUDUSD | holdout | BUY | 0.6806 | BEAR | -0.00038 | 0.00114 | 0 | 1 | 1 | 1 | 0 | 0 | 1 | 2.375 |
| PPI_2026-10-15 | NAS100 | holdout | SPIKE-UP | 0.6667 | BEAR | -67.57 | 127.6 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 1.994 |
| NFP_2026-11-06 | GBPUSD | holdout | BUY | 0.6667 | BEAR | -0.00153 | 0.0028 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 1.07 |
| NFP_2026-11-06 | BTCUSD | holdout | SPIKE-UP | 0.6667 | BEAR | -279.1 | 440.8 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1.658 |
| NFP_2026-11-06 | AUDUSD | holdout | BUY | 0.6745 | BEAR | -0.00112 | 0.00203 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0.839 |
| NFP_2026-11-06 | NZDUSD | holdout | BUY | 0.6667 | BEAR | -0.00097 | 0.00178 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0.97 |
| CPI_2026-11-10 | US30 | holdout | BUY | 0.6787 | BEAR | -220 | 263.5 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1.667 |
| CPI_2026-11-10 | SPX500 | holdout | BUY | 0.6806 | BEAR | -31.15 | 47.4 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1.997 |
| CPI_2026-11-10 | NZDUSD | holdout | BUY | 0.6806 | BEAR | -0.0012 | 0.00203 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 1.436 |
| CPI_2026-11-10 | XAUUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -20.64 | 35.33 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 1.774 |
| CPI_2026-11-10 | GBPUSD | holdout | BUY | 0.6806 | BEAR | -0.00266 | 0.00326 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 2.221 |
| CPI_2026-11-10 | EURUSD | holdout | BUY | 0.6667 | BEAR | -0.00275 | 0.00352 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 2.189 |
| CPI_2026-11-10 | BTCUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -362.4 | 1022 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 2.708 |
| CPI_2026-11-10 | AUDUSD | holdout | BUY | 0.6806 | BEAR | -0.00185 | 0.00235 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 1.401 |
| CPI_2026-11-10 | NAS100 | holdout | SPIKE-UP | 0.6806 | BEAR | -22.5 | 104.6 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0.579 |
| PPI_2026-11-13 | US30 | holdout | BUY | 0.6667 | BEAR | -6.976 | 70.94 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 1.537 |
| CPI_2026-12-10 | XAUUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -3.795 | 34.2 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 1.084 |
| CPI_2026-12-10 | US30 | holdout | SPIKE-UP | 0.6787 | BEAR | -56.44 | 167.9 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1.348 |
| CPI_2026-12-10 | SPX500 | holdout | SPIKE-UP | 0.6806 | BEAR | -9.644 | 33.52 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1.61 |
| CPI_2026-12-10 | NZDUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -0.00063 | 0.00171 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 0.915 |
| CPI_2026-12-10 | GBPUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -0.00091 | 0.0028 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1.379 |
| CPI_2026-12-10 | EURUSD | holdout | SPIKE-UP | 0.6667 | BEAR | -0.00087 | 0.0027 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1.154 |
| CPI_2026-12-10 | BTCUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -383.7 | 727.8 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1.592 |
| CPI_2026-12-10 | AUDUSD | holdout | SPIKE-UP | 0.6806 | BEAR | -0.0007 | 0.0022 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 1.042 |
| CPI_2026-12-10 | NAS100 | holdout | SPIKE-UP | 0.6806 | BEAR | -58.11 | 152.4 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1.127 |
| PPI_2026-12-15 | AUDUSD | holdout | BUY | 0.6806 | BEAR | -0.00027 | 0.00043 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0.946 |
| PPI_2026-12-15 | BTCUSD | holdout | SPIKE-UP | 0.6667 | BEAR | -100.9 | 306.6 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2.004 |
| PPI_2026-12-15 | EURUSD | holdout | BUY | 0.6667 | BEAR | -0.00019 | 0.00043 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0.874 |
| PPI_2026-12-15 | GBPUSD | holdout | BUY | 0.6806 | BEAR | -0.00025 | 0.00042 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0.927 |
| PPI_2026-12-15 | NAS100 | holdout | SPIKE-UP | 0.6667 | BEAR | -34.13 | 52.47 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0.867 |
| PPI_2026-12-15 | NZDUSD | holdout | BUY | 0.6806 | BEAR | -0.00023 | 0.00036 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0.942 |
| PPI_2026-12-15 | SPX500 | holdout | SPIKE-UP | 0.6667 | BEAR | -7.777 | 10.72 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 1.126 |
| PPI_2026-12-15 | US30 | holdout | SPIKE-UP | 0.6667 | BEAR | -28.52 | 33.98 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0.597 |
| PPI_2026-12-15 | XAUUSD | holdout | SPIKE-UP | 0.6667 | BEAR | -7.66 | 10.61 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1.356 |

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
