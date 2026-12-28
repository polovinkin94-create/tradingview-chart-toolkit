# Chart Context Toolkit

**Verification:** 23/23 local automated tests passed; the initial private GitHub Actions workflow completed successfully. Check Actions for the current workflow status.

**A portable, visual-only Pine Script v6 indicator for TradingView charts.** It brings familiar trend, volatility and price-structure measures into one uncluttered overlay, with an optional illustrated forward scenario anchored to the last confirmed bar and a compact context panel. No orders, alerts, brokerage integration, proprietary trading signals, or automated decisions.

This is an independently implemented, sanitized companion project inspired by prior chart-visual development. The bundled unit tests use locally generated fictional data; a separate close-only Federal Reserve public-data check is documented below. The generic measurement tools are not an export of a private trading engine or a claim of forecast accuracy.

[Design & code walkthrough](docs/PROJECT_GUIDE.md) · [Public data validation](docs/DATA_VALIDATION.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

## Add to a chart

1. Open a regular TradingView chart using a standard chart type.
2. Open **Pine Editor**, create a new **indicator** draft, and copy all of [`pine/chart_toolkit.pine`](pine/chart_toolkit.pine) into it, including the version directive.
3. Select **Add to chart** to compile and run in TradingView. Do not paste over an existing script. If you wish to save it, save a separate personal copy; no publication is required.
4. Open the indicator's **Settings → Inputs** to configure layers, lookbacks, scenario horizon, and colors. Allow the requested history window to warm up. Turn off any layer to declutter.

The source targets Pine Script v6. Independent calculation and static source tests pass locally; actual TradingView compiler/runtime validation is a separate acceptance step. See [verification guide](docs/PROJECT_GUIDE.md) for the exact checklist and boundaries.

## What you see

| Layer | Visual | Meaning |
|---|---|---|
| Trend | Two moving averages | Descriptive relative fast/slow trend; no buy or sell recommendation. |
| Volatility | Shaded standard-deviation channel | Rolling observed close dispersion, not a probability band. |
| Structure | Prior-window high and low | Historical extremes excluding the current anchor bar; not guaranteed support or resistance. |
| Scenario | Dashed center line and dotted fan | Transparent linear extrapolation and symmetric illustrative true-range-scaled endpoints from the last confirmed bar. Not a price target, prediction guarantee, or confidence interval. |
| Context | Compact panel | Confirmed-bar status, warm-up, relative trend, and scenario availability. |

The lookbacks and horizon use bars of the active chart, not a fixed time duration. The project is designed for standard charts with sufficient well-formed OHLC history, not every possible exchange/session/instrument type. It suppresses output on nonstandard charts, invalid data, or insufficient history. A zero true-range estimate omits the scenario rather than creating a misleading fan.

On an open realtime bar, visual levels are based on the immediately preceding closed bar. At the close the anchor and descriptive levels may advance. The fan extends along future bar-index coordinates solely as a drawing from historical data; no future price is read. It is a current moving illustration rather than a preserved record of old forecasts or a strategy backtest.

## Reproducible local demonstration

```sh
python -m unittest discover -s tests -v
python -m reference.render_demo --out illustration.svg
```

No third-party dependencies; Python 3.10+ for reference checks, not required to load the Pine indicator. The SVG is an amount-free **synthetic reference illustration**, not a TradingView screenshot. A fresh path is required to avoid replacing a prior artifact. Reference tests check causal calculations, warm-up and resets, trend/volatility structure, endpoint arithmetic, synthetic scale invariance, realtime-update isolation, and Pine source/defaults contracts. They do not compile or execute Pine or establish actual forecasting performance. CI is configured for Python 3.10–3.12; the initial private hosted reference-test run passed.

## Project layout

- `pine/chart_toolkit.pine` — single paste-ready visual indicator.
- `reference/model.py` — independently specified, causal Python calculation reference.
- `reference/synthetic.py` — deterministic fictional OHLC generator.
- `reference/render_demo.py` — local visual guide generator.
- `tests/` — calculation, source-contract and demo-entrypoint tests.
- [`docs/PROJECT_GUIDE.md`](docs/PROJECT_GUIDE.md) — design, math, configuration, acceptance and extensions.

**Use boundaries:** educational chart context only; no financial advice or order execution. Real chart values, positions, interest, commission, slippage, transaction costs, liquidity, event risk, market settings, and risk tolerance are not modeled. Nothing implies a profitable strategy. Report issues using fictional examples only. No redistribution license has yet been granted; public distribution and licensing remain subject to the owner's review.

Real historical observations and reproduction instructions: [Data validation](docs/DATA_VALIDATION.md). This check is close-only, not OHLC or Pine runtime validation.
