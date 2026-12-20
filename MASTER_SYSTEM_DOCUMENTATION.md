# Master system documentation

## 1. Scope

Prediction targets are **NFP, CPI and PPI only**. This is enforced in four places:
`config/settings.py` (`ALLOWED_EVENTS` plus an assert on `event_config.yaml`),
`load_events()`/`load_schedule()` (other rows are filtered out), the API (`/api/history?event=FOMC` → 400)
and the dashboard (filters: All three, NFP, CPI, PPI). Tests cover each guard.

## 2. Architecture

```
config/            settings.py, instruments.yaml (11 instruments), event_config.yaml (3 events + supporting series)
collectors/        http (retry/backoff/cache), economic_calendar (BLS), fred (ALFRED), consensus (FF weekly feed),
                   news_collector (Fed/BLS RSS), market_data (Dukascopy ticks/candles), historical_data (dataset builder)
intelligence/      economic_analysis (pre-release fundamentals), market_expectations (surprise research), global_news
analysis/          indicators, market_structure, liquidity, ict_smc, price_action (feature assembly)
prediction/        feature_engineering, models (13 models), calibration, signal_generator, explain, live
backtesting/       event_reconstruction, walk_forward, engine, accuracy, performance, yearly_reports
learning/          prediction_review, error_analysis, improvement_engine, model_registry, research_memory
money_management/  leverage, payout_models (trade simulation), account_simulator, risk_analysis
paper_trading/     execution (portfolio + trade history in data/predictions)
dashboard/         backend/app.py (FastAPI), frontend/index.html (static; GitHub Pages)
main.py            CLI. .github/workflows: 8 workflows
```

Changes from the suggested layout: the portfolio, positions and trade history modules are merged
into `paper_trading/execution.py`, and sentiment is merged into `global_news.py`. Each was only a
few lines. FOMC and PCE strategy files are left out by the scope restriction.

## 3. Conventions

- **Time.** UTC is used internally. The dashboard shows the viewer's local time. The release time
  comes from the official BLS embargo line. If it comes from FRED dates, it is the BLS standard
  08:30 ET, flagged `time_source=bls_standard_0830`.
- **Target candle.** It holds the bid ticks with `T <= ts < T+60s`. It is anchored to the release
  timestamp, not to the clock minute. Open = first tick, close = last tick.
- **Direction.** BULL if `close-open > doji_tol`, BEAR if below `-doji_tol`, else DOJI. Each
  instrument has its own `doji_tol` in `instruments.yaml`. A DOJI is never counted as correct or
  as wrong.
- **Spike.** `|body|` at or above the 80th percentile of the same event and instrument's
  *previous* releases (expanding window, at least 8 releases; else pooled). There is no fixed pip
  threshold.
- **Missing data.** A candle with no ticks has status `missing` and is never filled in. A first
  tick more than 5 s after T is flagged `late_open`.
- **Features.** They use only bars completed before T. The *live* variant cuts the bars 30 minutes
  before T, because Dukascopy publishes each hour about one minute after it ends. The production
  model is trained on that variant, so live features match training.
- **Fundamentals.** They use only prints released before T, in first-release values (BLS text or
  ALFRED vintages). Supporting series are filtered by the date they became public.
- **Consensus.** It comes from pre-release snapshots only. Historical consensus is unavailable,
  so it stays NaN. It is never estimated.

## 4. Validation design

- **Walk-forward (expanding).** For test year Y: train on releases before Y-1, calibrate and set
  the confidence threshold on Y-1, test on Y.
- **Holdout.** Releases from 2025-07-01 onwards are used once, after the model is chosen.
- **Model selection.** The rule is the lowest walk-forward log loss. Baselines (coin flip, prior
  frequency) are always reported.
- **Calibration.** Platt scaling, or isotonic with 300 or more validation rows. It is measured
  with Brier score, log loss, ECE and reliability tables.
- **Significance.** The one-sided binomial p-value vs 50% is shown for every accuracy figure.
- **Improvement engine.** Feature-family ablations and single-family tests use a paired
  bootstrap on per-prediction log loss. A hypothesis is retested only after 30 or more new rows.
  The holdout is never used.

## 5. Trading simulation

- **Entry and exit.** Entry is pre-positioned 10 s before the release at the real ask (long) or
  bid (short). The exit uses the opposite side. The real tick spread applies. FX commission is
  $7 per lot round trip.
- **Grid.** Stops: expected range, 1x or 2x the 5-minute ATR. Targets: R 0.5, 1, 2, 3, 4 or a
  time exit. Exits: 60, 300 or 900 s.
- **Fills.** A stop fills at the stop price or worse; a gap uses the price actually traded. If
  the stop and the target are hit in the same second, the result is **ambiguous**. It is
  reported as such and counted as a stop in the conservative P&L.
- **Payout definitions.**
  - `total_payout`: 2x = $100 returns $200, so the profit is 1R.
  - `profit_multiple`: 2x = $100 stake + $200 profit, so the profit is 2R.
- **Sizing.**
  - `risk` mode: the allocation is the maximum planned loss.
  - `margin` mode: the allocation is the margin. The leverage report shows how tight a $100-margin
    stop must be at 1:1000, and the measured losses that exceeded the stake.
- **Your plan.** $300 account, $100 per release, with the highest-confidence instrument picked
  before the release. It is replayed under the fixed, withdraw, partial and compound policies.

## 6. Data source registry

| Provider | Data | Coverage / depth | Timeframe | Limits / cost | Status |
|---|---|---|---|---|---|
| Dukascopy public datafeed | bid/ask ticks, minute and hour bid candles, 11 instruments | FX/metals 2003+, indices CFD ~2017+, BTC ~2017+ | tick | free; rate-limited; files published ~1 min after each hour | **connected, tested** |
| BLS news release archive | release timestamps (embargo line), first-print headline values | all 2017-2026 releases | per release | free; rejects anonymous bots (403) → `NEWSAI_CONTACT` | code ready; blocked in dev sandbox |
| BLS release schedule | upcoming dates and times | current year | per release | same as above | code ready |
| FRED / ALFRED API | release dates, first-print vintages, claims, ADP, JOLTS, oil, gasoline, breakevens, yields, USD, VIX | decades | daily to monthly | free key required (`FRED_API_KEY`) | code ready; needs key |
| BLS public API v1 | series values (revised) | 10 years per query, 25 queries a day | monthly | keyless | reachable; not used for targets (revised data = look-ahead) |
| ForexFactory weekly JSON feed | consensus forecasts for the current week | current week only | per release | free | **connected**: archived weekly from now on |
| Federal Reserve RSS | press releases, speeches | rolling | items | free | **connected** |
| Historical news 2017-2026 | - | none free with timestamps | - | - | **unavailable**: news-only model marked untestable |
| Historical consensus 2017-2026 | - | none free | - | - | **unavailable**: consensus features NaN historically |

## 7. Known limitations

- Retail sales, claims and other releases often share the 08:30 slot with CPI or PPI. The
  first-minute reaction is a mix of all of them. The release time is recorded, but co-releases
  are not separately identified.
- Index CFDs at 08:30 ET are pre-market. Dukascopy CFD prices can differ from exchange futures.
- The calibration map is fitted on the pre-refit model and then applied to the model refitted on
  train+valid (standard practice, small mismatch).
- The live variant loses the final 30 minutes of pre-news price action. A real-time broker feed
  would remove this gap.
- GitHub cron can start late. Predictions are refused after the release, so a late start skips
  that release. It never back-fills a prediction.
