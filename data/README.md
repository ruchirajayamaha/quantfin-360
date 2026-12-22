# Data Directory

Raw vendor snapshots, cleaned datasets, the DuckDB warehouse, and exported CSVs are **excluded from this public repository** to comply with third-party data redistribution terms (see [`docs/data-dictionary/DATA_SOURCES_AND_LICENSING.md`](../docs/data-dictionary/DATA_SOURCES_AND_LICENSING.md)).

## What IS included

- Empty directory placeholders (`.gitkeep`) matching the pipeline layout.
- `manifests/` — Five SHA-256 provenance manifests recording source URLs, UTC capture timestamps, software versions, row counts, and file hashes for the pinned snapshot build:
  - `yahoo_20261215T064255Z.json`
  - `ken_french_20261215T064325Z.json`
  - `issuer_ishares_20261215T065519Z.json`
  - `reference_nasdaq_20261215T065908Z.json`
  - `fred_20261215T094625Z.json`

## What is NOT included (rebuilt locally)

| Directory | Contents | Rebuilt by |
|---|---|---|
| `raw/` | Raw Yahoo Finance, FRED/ALFRED, and Ken French downloads | `scripts/run_stage02.py download` |
| `staging/` | Typed Parquet tables + dividend audit | `scripts/run_stage02.py build` |
| `curated/` | Audit-trail CSV exports | `scripts/run_stage02.py build` |
| `warehouse/` | `quantfin.duckdb` analytical database | `scripts/run_stage03.py build` |
| `analytics/` | Reference KPIs, rolling series, regressions, correlations, risk contributions | `scripts/run_stage04.py compute` |
| `backtest/` | Walk-forward strategy weights, rebalances, returns, stress results | `scripts/run_stage05.py compute` |
| `predictive/` | EWMA/baseline forecasts, VaR coverage backtest, efficient frontier | `scripts/run_stage06.py compute` |
| `powerbi/` | 38 contract-tested CSV exports + `_export_manifest.json` | `scripts/run_stage03.py export` (also invoked by `all`) |

## Licensing reminder

No open-source licence in this repository covers third-party financial market data. Users reproducing the pipeline must download data directly from authorised sources under each provider's current terms:

- **Yahoo Finance** (`yfinance`) — personal/research use only; do not redistribute.
- **FRED / ALFRED** — requires a free personal API key stored as `FRED_API_KEY` in `.env` (public domain for federal series; third-party notices apply to `VIXCLS`).
- **Kenneth R. French Data Library** — free for research and education with attribution.
- **iShares / Nasdaq** — used solely as validation references to confirm two vendor dividend omissions documented in `config/data_corrections.yaml`.
