# Power Query layer (Stage 07)

**Project:** `powerbi/QUANTFIN360.pbip` · **Source data:** `data/powerbi/*.csv` only (33 exports, frozen by
`config/powerbi_export_contract.yaml`) · **Queries:** 42 (27 loaded tables + 15 helper queries) ·
**Layer summary:** 47 Power Query queries (32 loaded tables + 15 helper queries)

This document explains *what* every transformation does, *why* it is there, and how it was verified.
Sections 4 and 5 are written for readers who are new to Power Query.

---

## 1. How the layer was built and verified

1. The M code of every query was written as text in the Power BI Project (PBIP) source, a code-first PBIP workflow. No Python
   transformation or pre-computed table was substituted for Power Query: Python only writes the
   *exports* (Stages 02–05), and all shaping below is executed by Power BI Desktop's mashup engine.
2. Offline checks passed: Desktop's own TMDL serializer loaded the model and TOM `Model.Validate()`
   reported no errors; the PBIR report files passed Microsoft's JSON schemas.
3. **Power BI Desktop 2.157** opened the project. It evaluated every query (Apply changes / Refresh)
   **four times** with identical results. The queries were inspected in Power Query Editor
   (applied steps, Advanced Editor, column quality), and the project was saved by Desktop (Ctrl+S).
   Desktop's saved TMDL is the committed source.
4. The loaded model was profiled read-only in Desktop's own Analysis Services engine
   (`scripts/profile_powerbi_model.ps1`): row counts, blank counts per column, data types,
   partition state, relationships and measures. The engine profile (captured locally during validation, excluded from the public repository with other run outputs); pytest compares it with
   the export files (section 8).

Screenshot: ![Power Query Editor](../../assets/screenshots/09_power_query_editor.jpg)

## 2. Query groups and lineage

| Group | Queries | Loaded to model? |
|---|---|---|
| **Parameters** | `DataFolder` (text), `DataStartDate` (date = 2012-01-01) | No |
| **Functions** | `fnLoadCsv(FileName)` | No |
| **Staging** | `src_dim_asset`, `src_dim_portfolio`, `src_dim_strategy`, `src_dim_macro_series`, `src_dq_coverage`, `src_fact_correlation_matrix`, `stg_Series_ETF/Reference/Strategy`, `stg_Returns_ETF/Reference/Strategy` | No (shown in *italics* in Power Query Editor) |
| **Dimensions** | Date, Asset, Series, Macro Series, Factor, Analysis Window, Stress Period | Yes |
| **Facts** | Returns, Prices, Dividends, Risk-Free Rate, Factor Returns, Macro Point-in-Time, Macro Releases, Strategy Rebalances, Strategy Target Weights, Strategy Month-End Weights, Reference Portfolio Weights, Risk Contribution, Correlation Matrix, Factor Regression Coefficients, Factor Regression Fit | Yes |
| **Data Quality** | DQ Checks, DQ Missing Data, Dividend Cross-Check, Data Corrections, Source Snapshots | Yes |

```mermaid
flowchart LR
  P[DataFolder parameter] --> F[fnLoadCsv]
  F --> SA[src_dim_asset] & SP[src_dim_portfolio] & SS[src_dim_strategy] & SM[src_dim_macro_series] & SC[src_dq_coverage] & SX[src_fact_correlation_matrix]
  F --> RE[stg_Returns_ETF] & RR[stg_Returns_Reference] & RS[stg_Returns_Strategy]
  SA --> SE[stg_Series_ETF] --> SER((Series))
  SP --> SR[stg_Series_Reference] --> SER
  SS --> ST[stg_Series_Strategy] --> SER
  RE --> RET((Returns))
  RR --> RET
  RS --> RET
  SA --> AS((Asset))
  SM --> MS((Macro Series))
  SC -- merge --> MS
  SX --> CM((Correlation Matrix))
  SA -- merge x2 --> CM
  D[DataStartDate parameter] --> MR((Macro Releases))
  F --> OT((all other tables))
```

Every table that reads a file does it through `fnLoadCsv`. Queries that combine data (Series,
Returns, Macro Series, Correlation Matrix) only reference other queries and never open a file
themselves. That separation is what keeps Power Query's privacy firewall (`Formula.Firewall`)
satisfied without lowering any privacy setting.

## 3. Query catalogue

Rows are as loaded by Desktop (profile, 2026-12-16).

| Table | Source export(s) | Main transformations | Rows |
|---|---|---|---|
| Date | dim_date | types, business names, `Quarter` label ("Q1") | 5,448 |
| Asset | dim_asset (via src_dim_asset) | names, `Asset Label` = "SPY - SPDR S&P 500 ETF Trust" | 9 |
| Series | dim_asset + dim_portfolio + dim_strategy | **Append** of three shaped staging queries; one key rule | 17 |
| Macro Series | dim_macro_series + dq_coverage | removed notes/flags, **Merge** (left outer) of coverage | 22 |
| Factor | none (static) | 7 factor definitions entered in Power Query (`#table`) | 7 |
| Analysis Window | dim_analysis_window | types, names | 6 |
| Stress Period | dim_stress_period | types, `Is Recovered` flag (null recovery date kept) | 8 |
| Returns | fact_return_daily + fact_portfolio_return_daily + fact_strategy_return_daily | **Append** of three shaped staging queries | 59,203 |
| Prices | fact_price_daily | removed vendor/audit/always-zero columns | 33,741 |
| Dividends | fact_dividend | types, names | 655 |
| Risk-Free Rate | fact_risk_free_daily | removed French cross-check column | 3,749 |
| Factor Returns | fact_factor_daily | removed RF and FF3 variants, **Unpivot** to long | 22,374 |
| Macro Point-in-Time | fact_macro_daily_pit | removed the hindsight `value_latest` column | 78,729 |
| Macro Releases | fact_macro_observation | **Filter** obs. ≥ DataStartDate, `Revision` = latest − first release | 52,900 |
| Strategy Rebalances | fact_strategy_rebalance | `Series Key`, removed solver message | 858 |
| Strategy Target Weights | fact_strategy_target_weight | `Series Key` | 7,722 |
| Strategy Month-End Weights | fact_strategy_weight_month_end | `Series Key` | 7,722 |
| Reference Portfolio Weights | fact_portfolio_weight | `Series Key` | 11 |
| Risk Contribution | fact_risk_contribution | `Series Key`, names | 33 |
| Correlation Matrix | fact_correlation_matrix + dim_asset | **Merge ×2** (row and column ticker + sort order) | 486 |
| Factor Regression Coefficients | fact_factor_regression_coef | `Is Significant (5%)` flag | 252 |
| Factor Regression Fit | fact_factor_regression_fit | types, names | 36 |
| DQ Checks | dq_check | timestamp kept in UTC, `Status Order` for sorting | 80 |
| DQ Missing Data | dq_missing | types, names | 33 |
| Dividend Cross-Check | dq_dividend_crosscheck | types, names | 537 |
| Data Corrections | audit_data_correction | types, names | 2 |
| Source Snapshots | audit_source_snapshot | timestamp kept in UTC | 6 |

**Added by the compact Stage 06** (same pattern: `fnLoadCsv`, explicit types, business names; no existing query was changed):

| Table | Group | Source export | Rows |
|---|---|---|---|
| Forecast Model | Dimensions | dim_forecast_model | 2 |
| Frontier Portfolio | Dimensions | dim_frontier_portfolio | 84 |
| Volatility Forecasts | Facts | fact_volatility_forecast | 3,124 |
| VaR Backtest | Facts | fact_var_backtest | 32,934 |
| Frontier Weights | Facts | fact_frontier_weight | 486 |

**Exports deliberately not loaded** (still produced and contract-tested, available if a later stage needs them):

| Export | Why not loaded now |
|---|---|
| fact_return_monthly | Monthly returns are compounded from daily returns in DAX (Stage 09), so a second, possibly inconsistent copy is avoided |
| fact_factor_monthly | Report factor analysis uses daily factors; monthly regression *results* are loaded |
| fact_macro_monthly_pit | A month-end subset of Macro Point-in-Time, which is loaded |
| dim_portfolio, dim_strategy (as tables) | Loaded inside the unified **Series** dimension |

## 4. Transformations explained (beginner-friendly)

**Parameter (`DataFolder`).** A named value that queries refer to instead of a hard-coded path.
*Why:* when the project moves to another PC, you change one value (Transform data → Edit
parameters) instead of 27 queries. *What:* `Folder.Files(DataFolder)` lists the export folder.

**Parameter (`DataStartDate`).** The first analysis date (2012-01-01, the same value as
`config/project.yaml`). *Why:* the filter in Macro Releases reads it, so no date is hidden in code.

**Custom function (`fnLoadCsv`).** A reusable recipe: give it a file name, get a clean table back.
*Why:* 30 queries need identical CSV handling (UTF-8, quoted fields, headers, empty → null). Writing
it once means it is fixed once and cannot drift between queries. It also fails loudly
(`error Error.Record(...)`) if an export is missing, instead of silently loading nothing.

**Folder source + select file.** The function lists the folder once and keeps the row whose `Name`
matches. *Why:* every query then uses one data source (the folder), so Desktop asks for one privacy
setting, not one per file.

**Use first row as headers.** The CSV's first line becomes the column names.

**Empty fields → null.** The export contract says an empty field means "no value" (SQL NULL).
Power Query reads it as an empty string `""`. Converting `""` to `null` *before* typing matters,
because a number column cannot convert `""` and would produce an error.

**Set data types (with culture `en-US`).** Every column gets an explicit type (date, whole number,
decimal number, text, true/false). *Why:* types decide what a column can do (sum, filter by date,
join on keys), and type detection on samples can guess wrong. Desktop's automatic type detection is
switched off for this project. The culture argument makes "0.015" mean fifteen thousandths and
"2015-01-02" mean 2 January on any PC, whatever its regional settings.

**Rename to business names.** `total_return` → `Return`, `dtb3_percent` → `T-Bill Yield (%)`.
*Why:* report users see readable field names; the export keeps technical names so the warehouse
contract stays stable.

**Remove columns.** Audit-only or misleading columns are dropped *from the report*, while the
warehouse keeps them:

| Removed | Reason |
|---|---|
| `total_return_vendor`, `is_corrected` (returns) | Vendor reference return and correction flag are audit fields; the corrections are shown in Data Corrections |
| `adj_close`, `adj_factor`, `dividend_vendor` (prices) | Vendor-adjusted values depend on the download date; the project's returns use verified dividends instead |
| `split_ratio`, `capital_gain` (prices) | Zero for every row in this universe and period |
| `rf_daily_french` | Only a cross-check of the T-bill rate, already validated in the warehouse |
| `value_latest` (point-in-time macro) | Hindsight value; removing it prevents look-ahead by mistake |
| `rf`, `smb_ff3`, `hml_ff3` (factors) | RF lives in Risk-Free Rate; FF3 variants are not used by the report |
| `notes`, `uses_vintage`, `missing_values_reported` (macro series) | Long FRED notes and internal flags |
| `optimizer_message` (rebalances) | Solver text; success/fallback flags are kept |

**Add column.** New columns calculated per row from existing ones, for example
`Asset Label = Ticker & " - " & Asset Name`, `Is Recovered = Recovery Date <> null`,
`Is Significant (5%) = p-Value < 0.05`, `Revision = Latest Value - First Release Value`.
These are row-level labels and flags, not portfolio statistics. Statistics stay in Python (validated
targets) or DAX (Stage 09), per requirement PQ-6.

**Append (Series and Returns).** Append stacks tables with the same columns on top of each other
(like SQL `UNION ALL`). ETFs, the two reference portfolios and the six strategies are all "return
series". In one table, a single set of DAX measures (CAGR, volatility, Sharpe, drawdown…) works for
all 17 series, and a slicer can compare an ETF with a strategy directly. Before appending, each
staging query is shaped to the *same* columns. Attributes that do not apply are added as `null`,
for example a strategy's cost for an ETF (see the null rule).

*Key rule:* `Series Key` = asset key (1–9), 100 + portfolio key (101–102), 200 + strategy key (201–206).
The same rule is applied in every fact that refers to a portfolio or strategy, so Stage 08 can relate
them all to Series. A strategy's `Return` is its **net-of-cost** return; `Gross Return`,
`Turnover` and `Transaction Cost` stay visible.

**Merge (Macro Series, Correlation Matrix).** Merge joins two tables on a key, like SQL `JOIN`.
Power Query first adds a column of matching nested tables (`Table.NestedJoin`) and then *expands*
the fields you need.
- *Macro Series* gets each series' coverage (first date, last date, observations) from the Stage 02
  data-quality report. It is a **left outer** join, so a series is never dropped even if its
  coverage row were missing. All 22 matched (0 blanks).
- *Correlation Matrix* is merged **twice** with the asset list, once for the row asset and once
  for the column asset. A correlation grid needs both tickers and their sort order on the same row,
  and one model relationship can only describe one of the two assets.
- The requirement also mentions merging *strategy* attributes. `dim_strategy` already carries
  them, so they enter the model through the Series append; a separate merge would be artificial.

**Unpivot (Factor Returns).** The export has one column per factor (`mkt_rf, smb, hml, rmw, cma, mom`).
Unpivot turns those six columns into rows (`Date, Factor Code, Factor Return`), giving 3,729 dates × 6
= 22,374 rows. *Why:* one measure plus a Factor slicer works for every factor, and new factors would
not need new measures.

**Filter rows (Macro Releases).** Keeps observations on or after `DataStartDate`. The warehouse
also stores 7,066 earlier base-period rows (2010–2011), which it needs for year-over-year transforms.
They precede the report calendar, so they are filtered out.

**Static table (Factor).** Seven factor definitions typed with `#table`. *Why:* this is reference
metadata from the Kenneth R. French library documentation, not observations. The first column also
matches the regression `term` codes (`alpha, mkt_rf, …`).

**UTC conversion (DQ Checks, Source Snapshots).** Timestamps in the exports carry `+00:00`. If a
`datetimezone` is loaded as-is, Power BI converts it to the PC's local time (+05:30 here).
Converting to UTC and removing the zone keeps the value the same on every machine.

**Staging queries (not loaded).** `src_…` and `stg_…` queries feed other queries but are not loaded
as tables ("Enable load" off). This avoids duplicate tables and keeps the model to what the report
uses.

## 5. Null-handling rules

| Rule | Where | Example |
|---|---|---|
| **N1 — Empty export field = null; never zero-fill** | all CSV queries (`fnLoadCsv`) | `rf_daily_french` after 2026-10-30 |
| **N2 — Not applicable = null**, added explicitly with a nullable type | appended staging queries | ETF `Turnover`, `Transaction Cost`; strategy `Price Return`; ETF `Method`; static strategies' `Max Weight` |
| **N3 — Unknown stays unknown** (null propagates: `null - x = null`) | Macro Releases `Revision` | 4,041 observations without an archived first release (e.g. USREC, which is ex-post) |
| **N4 — Meaning-bearing nulls get a flag, not a fill** | Stress Period | 2 drawdowns not recovered by 2026-11-30: `Recovery Date` null, `Is Recovered` = false |
| **N5 — No null keys** | keys and dates | 0 blanks in every Date / key column (profile) |

Blank counts in the loaded model (from the profile) match the source exactly. Examples:
`Returns[Price Return]` 25,462 = 7,498 + 17,964 non-ETF rows; `Returns[Turnover]` 41,239 = 33,741 + 7,498;
`Series[Max Weight]` 13 = 9 ETFs + 2 reference + 2 static strategies; `Date[Trading Day Index]`
1,699 = 5,448 − 3,749 non-trading days.

## 6. Data-lineage and contract protection

- Source files are only read. Nothing in Power Query writes back to `data/`.
- The export contract and its manifest hashes were verified before Stage 07 (33/33 unchanged).
- Each `fnLoadCsv("…")` file name must exist in `data/powerbi/_export_manifest.json` (test).
- Each "Set data types" step types **exactly** the export's header columns (test). A contract change
  therefore fails the test before it can silently break a refresh.
- `Series Key` uses one documented rule everywhere (test).

## 7. Requirement traceability

| Req | Implementation | Acceptance evidence |
|---|---|---|
| PQ-1 | `DataFolder` parameter → `fnLoadCsv` → `Folder.Files`; only `data/powerbi` | Four successful refreshes in Desktop; tests `test_datafolder_parameter_points_to_powerbi_exports`, `test_only_the_powerbi_export_folder_is_read`; screenshot 01 |
| PQ-2 | Every query has named applied steps (no Desktop default names) | `test_steps_have_meaningful_names`; screenshots 04, 05, 08, 11, 12 |
| PQ-3 | Explicit types with culture, business names, audit columns removed, null rules N1–N5 | `test_every_csv_query_sets_explicit_types_with_culture`, `test_empty_fields_become_nulls_before_typing`, refresh tests on blanks/types; screenshots 07, 10 |
| PQ-4 | Append (Series, Returns), Merge (Macro Series, Correlation Matrix), plus Unpivot and Filter where the data needs them | `test_append_merge_and_unpivot_are_present`, row counts 17 / 59,203 / 22,374 / 52,900; screenshots 05, 06, 08–11 |
| PQ-5 | Six query groups, a description on all 42 queries, this document | `test_expected_tables_and_query_groups`, `test_every_query_is_described`; screenshots 01, 02 |
| PQ-6 | Power Query only types, names, prunes, appends, merges, unpivots, filters and adds row-level labels; no statistics | Review of the catalogue (section 3); `test_no_calculated_columns_or_tables` |

## 8. Verification results

| Check | Result |
|---|---|
| TMDL (Desktop serializer + TOM `Model.Validate()`) | OK, no errors |
| PBIR schema validation | 5/5 files valid |
| Refreshes in Desktop | 4 (initial apply, after step renames, full refresh); identical profiles |
| Partitions | 27/27 Ready; 0 relationships; 0 measures |
| Row counts vs exports | 27/27 equal to expected (including Append, Unpivot and Filter arithmetic) |
| Blank counts vs export empty fields | Equal for every traceable column (>150 columns compared) |
| pytest `tests/powerbi` | 16 passed |
| Negative controls | Injected blank (simulated conversion error), lost append rows, an added relationship and a wrong data type were each detected |

## 9. Observations and limitations

- **Desktop normalisation on save:** quotes removed from hyphenated column names, a
  `PBI_NavigationStepName` annotation added, diagram layout filled in, and editor settings that are
  off simply omitted. No M code changed.
- **`DataStartDate` result-type annotation (corrected later).** Desktop sometimes records
  `PBI_ResultType = Exception` for this parameter: after the first refresh of a session, not after the second.
  The value and the filter (52,900 rows) are always correct. See [DATA_MODEL.md section 8](DATA_MODEL.md).
- **Absolute path.** `DataFolder` holds the author's local path (Power Query needs absolute paths).
  On another PC change the parameter value; nothing else.
- **Defaults left for Stage 08 (since done, see [DATA_MODEL.md](DATA_MODEL.md)).** In Stage 07, Desktop's default summarisation (sum on numeric columns, including
  keys) and formats are not changed. Relationships, sort-by columns, hidden keys and the date-table
  marking are Stage 08 decisions.
- **Column profiling** in Power Query Editor uses the first 1,000 rows by default. The full-data
  checks are the engine profile and tests, not the editor's percentages.
- **Screenshots 08–10** were captured before four steps were renamed (section 4 of the evidence README).

## Steps added in Stage 10

Four text columns make chart labels short and unique. Each is one `Table.AddColumn` step at the end of an existing query; no row,
value or relationship changed.

| Column | Example | Step |
|---|---|---|
| `Series[Short Name]` | `60/40` and `60/40 (reference)` instead of two identical long names | Added short name |
| `Macro Series[Indicator]` | `10Y Treasury yield (%)` | Added indicator name |
| `Stress Period[Episode]` | `Feb 2020`; `Aug 2020*` is the bond fall | Added episode name |
| `Frontier Portfolio[Chart Label]` | ETF and optimal portfolio names; invisible text for the 25 frontier points | Added chart label |
