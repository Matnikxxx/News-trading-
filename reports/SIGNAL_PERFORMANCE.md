# BUY / SELL / SPIKE performance

_Generated 2026-12-20 18:05 UTC. Model: **news_only**. Measured out-of-sample results only. Walk-forward: 2019-01-04 to 2025-06-12. Holdout (untouched until final evaluation, from 2025-07-01): 2025-07-03 to 2026-12-15. Data collected: 2017-01-06 to 2026-12-15._

`accuracy` = direction correct (dojis excluded). `spike_realised` = share of those calls where the candle actually exceeded the instrument's spike threshold.

| signal | count | scored | accuracy | avg_conf | spike_realised |
|---|---|---|---|---|---|
| BUY | 1252 | 1231 | 0.5305 | 0.6076 | 0.3309 |
| SELL | 472 | 432 | 0.4167 | 0.5433 | 0.3326 |
| SPIKE-DOWN | 163 | 155 | 0.3935 | 0.5295 | 0.5215 |
| SPIKE-UP | 358 | 353 | 0.5099 | 0.6172 | 0.4958 |
