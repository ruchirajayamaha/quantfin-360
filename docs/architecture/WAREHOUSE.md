# DuckDB warehouse (Stage 03)

`data/warehouse/quantfin.duckdb` (git-ignored, rebuilt from source) is the single, tested source
for analysis (Stages 04-06) and for the Power BI exports (Stages 07-11).

## Data flow

```
raw snapshots (immutable)  ->  Stage 02 build + validation  ->  data/staging/*.parquet
        |                                                              |
 data/manifests (hashes)                                     sql/staging  (typed copies)
                                                                       |
                                                             sql/core     (star schema, enforced PK/FK)
                                                             sql/core     (audit: lineage, DQ, corrections)
                                                                       |
                                                             sql/marts    (point-in-time macro, risk-free,
                                                                           Power BI export views)
                                                                       |
                                                  data/powerbi/*.csv + _export_manifest.json
```

Commands (from the project root):

```powershell
.\.venv\Scripts\python.exe scripts\run_stage03.py all
```

`all` = `build` (fresh warehouse, swapped in only if every SQL file succeeds) → `test`
(sql/tests) → `export` (contract-checked CSVs) → `docs` (generated dictionary).

## Layers

| Schema | Contents | Rule |
|---|---|---|
| `staging` | Typed copies of the 15 Stage 02 parquet/json inputs | Type normalisation only |
| `core` | `dim_date`, `dim_asset`, `dim_macro_series`; 8 fact tables | Declared grain, enforced PRIMARY/FOREIGN KEY and NOT NULL constraints, `COMMENT ON` documentation |
| `audit` | Stage 02 DQ results, coverage/missing reports, dividend cross-check, raw snapshot provenance, data corrections, build metadata | Lineage; not part of the star schema |
| `mart` | `macro_daily_pit`, `macro_monthly_pit`, `risk_free_daily`; `pbi_*` export views | Derived from core; tested |
| `analytics` (Stage 04, optional layer) | Reference portfolios, KPI validation targets, rolling reference, factor regressions, correlations, risk contributions (loaded from `data/analytics/*.parquet`) | Built when `data/analytics/_manifest.json` exists; PK/FK enforced within the schema; cross-schema keys enforced by `sql/tests/108` (DuckDB does not support cross-schema foreign keys) |
| `backtest` (Stage 05, optional layer) | Strategies, rebalances, target weights, daily strategy returns, month-end weights, strategy KPIs, stress periods and results (loaded from `data/backtest/*.parquet`) | Built when `data/backtest/_manifest.json` exists; PK/FK (incl. composite) within the schema; cross-schema keys enforced by `sql/tests/207` |

## Design decisions

1. **Natural date key.** Facts relate to `dim_date.date` (DATE). It is readable, works directly with
   Power BI's "mark as date table", and needs no lookups; `date_key` (YYYYMMDD) is kept as an
   alternative key.
2. **Surrogate keys for assets and macro series** (`asset_key`, `macro_series_key`): small integers
   make compact, fast relationships; natural keys (`ticker`, `series_id`) are unique attributes.
3. **Enforced constraints.** A missing dimension member, duplicate fact row or null key fails the build
   itself, before any test runs.
4. **Trading-day attributes in the date dimension** (`trading_day_index`, `previous_trading_date`,
   `is_month_end_trading_day`) support rolling N-session windows and month-end snapshots in DAX
   without calculated columns.
5. **Point-in-time macro marts.** For every session and real-time series, the latest observation
   published by that date (`available_date <= date`), via DuckDB `ASOF JOIN` over releases ordered by
   publication date with a running maximum of observation periods. Uses first-release values where
   archived. USREC (ex post) is excluded. Later stages must use these marts (or the same rule) for any
   macro-driven signal.
6. **Risk-free rate** (`mart.risk_free_daily`): DTB3 known on the return date, converted with
   `(1 + y)^(1/252) - 1`. Agrees with the French library RF to 0.03 pp a year on average (test 041).
7. **Warehouse delivers clean keyed tables; Power Query shapes the report.** Export views keep
   technical names and audit columns (`total_return_vendor`, `adj_factor`, `dividend_vendor`, ...)
   so that typing, renaming, column selection, null rules and Merge/Append are genuine Power Query
   work (REQUIREMENTS_POWERBI.md PQ-3, PQ-6). The only export-time change is flattening line breaks
   in FRED notes so each CSV record is one line.
8. **Frozen export contract** (`config/powerbi_export_contract.yaml`): any change to an exported
   column fails the export and the tests until the contract (and Power Query) are updated deliberately.

## Testing

| Layer | What | Where |
|---|---|---|
| Load | PK/FK/NOT NULL constraints enforced while loading | `sql/core/*.sql` |
| SQL data tests (24) | Calendar, complete grids, reconciliation, corrections, compounding, factor coverage, no look-ahead, point-in-time correctness (brute force), risk-free plausibility, row/value lineage vs staging, pinned snapshots, Stage 02 quality gate | `sql/tests/*.sql` |
| Negative controls (6) | Corrupt a copy and confirm the critical tests detect it | `tests/warehouse/test_warehouse.py` |
| Synthetic point-in-time case | Out-of-order publication, not-yet-published, estimated availability, ex-post exclusion | same |
| Export checks | Contract, manifest hashes and row counts, relationship keys verified independently in pandas | same |

## Power BI exports (`data/powerbi/`)

19 CSV files (UTF-8, comma, header, ISO dates, `.` decimal, empty = NULL) plus
`_export_manifest.json` (rows, columns, SHA-256, source view). Dimensions: `dim_date`, `dim_asset`,
`dim_macro_series`. Facts: prices, daily/monthly returns, dividends, daily/monthly factors, macro
observations, daily/monthly point-in-time macro, risk-free. Data quality and audit: `dq_*`,
`audit_*`. Column-level detail: [WAREHOUSE_DICTIONARY.md](../data-dictionary/WAREHOUSE_DICTIONARY.md).

`data/curated/` (Stage 02 direct export) is kept as the Stage 02 audit trail; **Power BI uses
`data/powerbi/`** from Stage 07 onward.
