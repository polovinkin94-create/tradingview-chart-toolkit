# Chart Context Toolkit — project guide

## Problem statement

Visual chart analysis can become noisy when separately configured technical indicators obscure their data timing or suggest precision they cannot establish. This toolkit is a standalone, inspectable companion to combine common descriptive measures without trading automation. It emphasizes confirmed bars, transparent formulas, user-configurable visuals, and a scenario fan explicitly separated from observed historical prices.

## Design and inputs

```mermaid
flowchart LR
  A[Current chart OHLC] --> B[Valid standard-chart guard and warm-up]
  B --> C[EMA trend]
  B --> D[Observed volatility and prior extremes]
  B --> E[Rolling slope and mean true range]
  C --> F[Confirmed snapshot]
  D --> F
  E --> F
  F --> G[Descriptive chart layers]
  F --> H[Illustrative scenario endpoints]
  F --> I[Read-only context panel]
```

- Trend inputs control two recursive exponential averages; the fast window must be shorter. Average recurrence is seeded at the first valid close, and resets after invalid bars.
- Volatility window and multiplier define rolling mean ± multiplier × population standard deviation. This descriptive channel is not a statistical forecast.
- Prior range spans only preceding bars, excluding the anchor itself. These highs/lows may offer visual context, not guaranteed levels.
- True range is the maximum of the intrabar range and distances from the prior valid close. Contiguous first valid bar uses its own high-low range only. Average true range is seeded by a simple mean of the initial contiguous window, then Wilder-style recursive smoothing.
- Slope uses fitted-point difference from the same historical least-squares regression window. It is estimated per bar using only past and current confirmed observations.
- The scenario is an optional mathematical illustration. For anchor close `C`, slope `m`, horizon `h`, true-range average `a`, and user width `k`:

  `center_endpoint = C + m × h`

  `radius = k × a × sqrt(h)`

  `upper_endpoint = center_endpoint + radius`

  `lower_endpoint = center_endpoint - radius`

  The three lines share the anchor. The fan boundaries interpolate linearly to the endpoints; the radius formula is used only at the horizon endpoint. It is not a fitted price distribution or calibrated confidence interval. The true-range average is not a standard deviation, so square-root scaling is an illustrative visual heuristic, not a probabilistic assumption or evidence of accuracy. Negative projected values are not clipped or converted into advice. Flat true range disables the fan.

- Default inputs let all layers share a common required history length: the maximum of the slow-average history, band window, prior-range window plus one, true-range window, and regression window. Nonstandard chart types, malformed/missing OHLC, invalid EMA order, and inadequate contiguous data suppress output. The context panel explains the status.
- `barstate.isconfirmed` selects either current closed bar or immediately previous closed-bar values. Scenario drawings are updated only on `barstate.islast`. Exactly three persistent line objects and one line fill are reused, within the configured maximum 100-bar horizon and TradingView's 500-future-bar index drawing limit.

## Manual TradingView acceptance checklist

Local reference tests are not a Pine compiler. Validate the source separately in a private disposable Pine Editor indicator draft, and do not publish, modify existing scripts, or connect a broker.

| Check | Expected result |
|---|---|
| Add indicator to ordinary candles | No compiler/runtime error; after warm-up, enabled levels and one scenario fan visible. |
| Switch to distinct ordinary timeframe/instrument | Recomputes from that chart, with lookbacks and horizon in bars. No off-chart ticker requests. |
| Set fast EMA equal to or greater than slow | Clearly invalid configuration; no overlay or fan. |
| Short chart history or malformed/missing observations | No valid scenario before contiguous warm-up; no divide-by-zero or invalid endpoints. |
| Nonstandard chart (e.g., Heikin-Ashi/Renko) | Standard-chart warning; layers suppressed. |
| Disable each layer | Only that layer disappears. Disabling panel removes the table. |
| Realtime open candle | Levels and scenario anchor remain at preceding closed bar; on genuine close they advance. |
| Bar replay | On each replayed close the current illustration may move; it must not use a future close or backfill historical signals. |
| Horizon minimum and maximum | Endpoint remains within the permitted drawing range; object count bounded. |
| Flat series when available | Descriptive layers may remain coincident; no scenario fan when average true range is zero. |

Before declaring verified platform compatibility, record the actual Pine compiler result, chart type, symbol/timeframe (non-sensitive), and whether the realtime/replay checks were completed. Local test status does not establish cross-market performance. Historical data corrections, feed revisions, changed chart history, EMA seeding history, user settings and session definitions may change past calculations. Do not claim universal non-repainting under all data revisions. The code deliberately avoids futures information, negative plot offsets, multi-timeframe requests, future-dependent pivots, and `varip` intrabar state.

## Extensibility

The indicator is intentionally one file for copy/paste. Add independent descriptive overlays only after defining data units, required chart inputs, warm-up and invalid-data behavior. A corresponding reference calculation and synthetic prefix-invariance test should demonstrate that appending future observations does not change earlier computed snapshots. New visuals should have independent toggles and resource bounds. If a higher-timeframe layer is ever proposed, specify confirmed-data synchronization separately and verify in Pine Editor; it is not implemented here. Keep execution, broker credentials, trading logs, proprietary engine logic, portfolio data and third-party licensed indicators outside this project. No strategy optimization or prediction edge is claimed.

## Official Pine references

- [Pine v6 reference manual](https://www.tradingview.com/pine-script-reference/v6/)
- [Bar states](https://www.tradingview.com/pine-script-docs/concepts/bar-states/)
- [Chart information and standard-chart guards](https://www.tradingview.com/pine-script-docs/concepts/chart-information/)
- [Lines and boxes, object limits](https://www.tradingview.com/pine-script-docs/visuals/lines-and-boxes/)
- [Fills and linefill behavior](https://www.tradingview.com/pine-script-docs/visuals/fills/)
- [Tables](https://www.tradingview.com/pine-script-docs/visuals/tables/)
- [Execution model](https://www.tradingview.com/pine-script-docs/language/execution-model/)
- [Repainting](https://www.tradingview.com/pine-script-docs/concepts/repainting/)

Default reference tests use fictional dimensionless bars. The renderer creates a labeled local illustration with no absolute price or monetary values. No public distribution, live account configuration, or grant of redistribution rights is implied.

For real-observation QA and limitations, see [Data validation](DATA_VALIDATION.md).
