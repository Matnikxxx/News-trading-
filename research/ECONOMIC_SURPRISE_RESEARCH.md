# Economic surprise research (event-to-instrument relevance)

Surprise = actual - consensus where a pre-release consensus snapshot exists; otherwise a labelled PROXY (actual vs mean of the previous 12 first prints, in standard deviations). Post-release research only - the actual value is never a prediction input.

`up_when_hot` = share of releases where a hotter-than-expected print coincided with a bullish candle. `relevance` = |up_when_hot - 0.5| * 2.

| event | instrument | n | up_when_hot | corr_surprise_body | mean_abs_range | relevance |
|---|---|---|---|---|---|---|
| CPI | SPX500 | 107 | 0.411 | -0.213 | 18.72 | 0.178 |
| CPI | US30 | 105 | 0.419 | -0.185 | 131.3 | 0.162 |
| CPI | BTCUSD | 92 | 0.435 | -0.174 | 365.6 | 0.13 |
| CPI | USDCAD | 111 | 0.559 | 0.215 | 0.002558 | 0.117 |
| CPI | NZDUSD | 109 | 0.45 | -0.242 | 0.00235 | 0.101 |
| CPI | GBPUSD | 108 | 0.454 | -0.259 | 0.003272 | 0.093 |
| CPI | AUDUSD | 110 | 0.455 | -0.249 | 0.002499 | 0.091 |
| CPI | NAS100 | 105 | 0.457 | -0.214 | 84.6 | 0.086 |
| CPI | EURUSD | 110 | 0.464 | -0.248 | 0.002855 | 0.073 |
| CPI | XAUUSD | 109 | 0.477 | -0.213 | 10.78 | 0.046 |
| CPI | USDJPY | 111 | 0.523 | 0.223 | 0.4007 | 0.045 |
| NFP | USDCAD | 119 | 0.748 | 0.057 | 0.002996 | 0.496 |
| NFP | XAUUSD | 117 | 0.265 | -0.043 | 11.89 | 0.47 |
| NFP | GBPUSD | 119 | 0.269 | -0.044 | 0.003309 | 0.462 |
| NFP | USDJPY | 119 | 0.723 | 0.026 | 0.4456 | 0.445 |
| NFP | NZDUSD | 119 | 0.286 | -0.044 | 0.002153 | 0.429 |
| NFP | AUDUSD | 120 | 0.292 | -0.037 | 0.002289 | 0.417 |
| NFP | EURUSD | 120 | 0.308 | -0.032 | 0.003067 | 0.383 |
| NFP | BTCUSD | 102 | 0.392 | -0.036 | 271.5 | 0.216 |
| NFP | NAS100 | 119 | 0.42 | -0.078 | 64.45 | 0.16 |
| NFP | SPX500 | 118 | 0.449 | -0.099 | 15.1 | 0.102 |
| NFP | US30 | 118 | 0.5 | -0.108 | 108.2 | 0 |
| PPI | SPX500 | 115 | 0.33 | -0.282 | 8.273 | 0.339 |
| PPI | NAS100 | 111 | 0.333 | -0.332 | 38.51 | 0.333 |
| PPI | AUDUSD | 118 | 0.339 | -0.417 | 0.0009283 | 0.322 |
| PPI | EURUSD | 117 | 0.342 | -0.417 | 0.001157 | 0.316 |
| PPI | USDCAD | 115 | 0.652 | 0.225 | 0.001177 | 0.304 |
| PPI | US30 | 108 | 0.352 | -0.27 | 55.47 | 0.296 |
| PPI | USDJPY | 116 | 0.638 | 0.358 | 0.1697 | 0.276 |
| PPI | NZDUSD | 117 | 0.368 | -0.382 | 0.0008864 | 0.265 |
| PPI | XAUUSD | 120 | 0.383 | -0.354 | 4.962 | 0.233 |
| PPI | GBPUSD | 119 | 0.387 | -0.325 | 0.001318 | 0.227 |
| PPI | BTCUSD | 102 | 0.412 | -0.315 | 166.5 | 0.176 |

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
