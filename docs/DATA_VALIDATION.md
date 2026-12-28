# Real-world data validation

The offline reference math was also exercised on the Federal Reserve Board's daily Nominal Broad U.S. Dollar Index (FRED series DTWEXBGS). The series page identifies it as public domain, with citation requested. This is an observed daily index, not exchange OHLC. It is not sufficient to independently validate ATR, high/low range, or volatility fan width; synthetic OHLC tests exercise those controls. No prices were fabricated to force OHLC tests. An eligible freely usable OHLC source for this portfolio was not established; some free market data offerings restrict use to non-commercial purposes.

## Reproduce independently

Download the official CSV into a local ignored directory; do not commit data or generated files:

```bash
mkdir -p local-data
curl --fail --location 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTWEXBGS&cosd=2024-01-01&coed=2024-06-30' -o local-data/fred.csv
python -m reference.validate_public_data local-data/fred.csv
```

The validator checks schema and unique chronological dates, skips explicitly missing observations without interpolation, and then checks each ready prefix against the full chronological calculation. It checks close-based EMA and descriptive bands for causal prefix invariance, band symmetry and the linear scenario center relationship. Projection horizon here is in observed periods, skipping missing observations, not calendar days.

## Observed outcome

- 129 dated provider rows; 125 observed daily values, 4 explicit missing.
- 94 ready prefixes passed invariance, band symmetry and scenario-center identity.
- Source data were retained privately only. FRED notes that data may be revised; future downloads may differ.
- No trading rules, returns, price forecast accuracy, real-time data connection or Pine compiler compatibility are inferred.

Source: Board of Governors of the Federal Reserve System (US), [Nominal Broad U.S. Dollar Index (DTWEXBGS)](https://fred.stlouisfed.org/series/DTWEXBGS), retrieved from FRED, Federal Reserve Bank of St. Louis, December 2026. See the series page and [FRED legal information](https://fred.stlouisfed.org/legal/) for attribution and terms.
