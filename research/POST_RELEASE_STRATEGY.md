# Post-release strategy (NFP / CPI / PPI)

Status: **NOT APPROVED for trading.** The measured out-of-sample result is a loss. Paper research only.

Source of every number below: `reports/post_release/POST_RELEASE_BACKTEST.md` (workflow "7 - Post-release strategy backtest"),
358 releases 2017-01 to 2026-12, 11 instruments, real Dukascopy 1-second bid/ask paths.

## The rules being tested

1. Wait for the release (08:30 ET). Do nothing before it.
2. Measure the first reaction: mid price at T+e seconds minus the mid one second before the release.
   If the move is smaller than 2 normal spreads: no trade.
3. Signal, one of:
   - **momentum**: trade in the direction of the first reaction.
   - **fade**: trade against it.
   - **surprise**: hot print (actual above the 12-release average) means USD up. EURUSD, GBPUSD, AUDUSD, NZDUSD, XAUUSD and BTCUSD are sold, and USDJPY and USDCAD bought. For indices, the direction is learned from earlier years.
4. Enter one second after the signal second at the real ask (buy) or bid (sell).
5. Stop: either back at the pre-release price ("origin"), or 1x the pre-release 5-minute ATR.
   Target: none, 1R or 2R. Time exit at T+2, 5 or 15 minutes.
6. Risk $100 per trade (1R). One trade per release in the $300 account plan.

The best combination was chosen each year from earlier years only. The final pick, made on all data before
July 2025, is **fade, enter T+60s, stop at the pre-release price, target 2R, exit by T+15min**.

## Measured result (out-of-sample)

| period | trades | win rate | mean R | total R |
|---|---|---|---|---|
| walk-forward 2019-2025H1 | 1907 | 26.4% | -0.24 | -449 |
| holdout 2025-07 to 2026-12 | 502 | 41.4% | -0.10 | -51 |

Your plan ($300 account, $100 per release, one instrument per release): the account is **depleted** in the holdout
after 10 trades with the fixed policy. With the withdraw policy, $100 is left in total wealth.

## What the data says

- **The first reaction carries some information, but not enough to pay for the release spread.**
  Pre-holdout, the best version of each signal still loses: fade -0.10R, momentum -0.11R and surprise -0.14R per trade.
  The random-direction baseline loses -0.21R. That -0.21R is the cost of the spread and timing at the release.
- **No setting is stable.** The winning setting changed almost every year. Only 2022 was profitable, at +0.85R per trade.
- **Tight stops amplify the spread.** A stop at the pre-release price is often only a few spreads away. Paying the
  release spread is then a large fraction of 1R.
- **Subgroups that look positive** are post-hoc and are not a strategy until retested:
  - CPI: +0.00R
  - US30: +0.24R
  - NAS100: +0.18R
  - EURUSD: +0.07R
  Choosing them now would be selection on the test data.

## What would have to change before this could be approved

1. **Real consensus forecasts for history.** Today every historical surprise is a proxy (actual vs the 12-release mean),
   not the market's expectation. The true surprise is what moves price, so the surprise signal is untested in its real form.
2. **A pre-registered retest** of a single rule, chosen before looking:
   - **Rule:** surprise or momentum on US30/NAS100 at CPI, with wider (ATR) stops.
   - **Data:** releases after December 2026 only.
   - **Pass:** mean R > 0 with p < 0.05 over at least 100 trades.
3. **Real execution.** These jobs cannot trade it live. Dukascopy ticks arrive about an hour late, and GitHub Actions
   is minute-granular. A live test needs a broker feed with second-level fills, and slippage beyond the quoted
   spread must be measured.

Until then: **no trade** on any post-release signal.

## ICT/SMC strategy search (round 2)

Source: `reports/strategy_search/STRATEGY_SEARCH.md`.

- **Search:** 47,154 candidates. The signals were momentum, fade, surprise, liquidity-sweep reversal and displacement-FVG retrace. Each was combined with ICT/SMC pre-release filters (HTF structure, premium/discount, Judas, PO3, FVG/OB bias, liquidity sweeps, midnight open, OTE) and with event x asset subsets.
- **Verdict: FAIL.** Walk-forward: -0.14R per trade (p 0.91). Holdout: -0.59R (p 0.998). The random-direction null search did no worse.
- **A recurring in-sample pattern, not proven:**
  - **Pattern:** momentum on CPI, entered 2-15 s after the release, stop 2x ATR, exit by T+15 min, mostly in indices.
  - **Filters:** premium/discount or the midnight-open side.
  - **In-sample strength:** release-clustered p = 0.085, so it is not significant even in-sample.
- **Forward test:** the only honest next step is to freeze this exact rule now and score it on CPI releases after 2026-12-21. There is no further tuning.
