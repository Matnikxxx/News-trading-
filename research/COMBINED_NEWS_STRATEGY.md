# Combined NFP + CPI + PPI strategy

Model news_only. Walk-forward 2019-01-04 to 2025-06-12; holdout 2025-07-03 to 2026-12-15.

Overall walk-forward: 1841 trades, accuracy 0.4989, p=0.5473, skipped 732.

| event | trades | correct | incorrect | dojis | skipped | accuracy | p_value_vs_coinflip |
|---|---|---|---|---|---|---|---|
| CPI | 822 | 414 | 380 | 25 | 212 | 0.5214 | 0.1208 |
| NFP | 649 | 322 | 316 | 9 | 428 | 0.5047 | 0.4216 |
| PPI | 774 | 338 | 401 | 32 | 304 | 0.4574 | 0.9908 |

## Your $300 / $100-per-release plan (measured replay)

- 2x_total_payout: 284 trades, final balance $0.7, net $-299.3, max drawdown 99.77%, depleted=True
- 2x_profit_multiple: 284 trades, final balance $0.0, net $-300.0, max drawdown 100.0%, depleted=True

## Operating rules (current)

1. Predict every NFP, CPI and PPI release; trade only when calibrated confidence >= the validation-chosen threshold, otherwise NO TRADE.
2. One allocation per release: the instrument with the highest pre-release confidence.
3. Sizing: the allocation is the maximum planned loss (stop-based sizing), never the margin.
4. No other economic release is traded.

## Notes

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
