# Data model (Stage 08)

**Project:** `powerbi/QUANTFIN360.pbip` · **Shape (Stage 08):** 7 dimensions, 15 facts, 5 data-quality tables,
33 relationships; additions by Stage 06 in section 9 · **Model summary:** 9 dimensions, 18 facts, 5 data-quality tables, 40 active relationships (updated after predictive layer additions)

![Model View, returns and strategies](../../assets/screenshots/10_model_view_star_schema.jpg)

## 1. The idea in plain English

- A **fact** table records things that happened or were measured: a daily return, a price, a weight.
  It has many rows.
- A **dimension** table describes things: which date, which ETF, which strategy. It has one row per thing.
- A **relationship** connects a fact to a dimension through a shared key, so choosing "SPY" in a
  slicer keeps only SPY's fact rows.
- A **star schema** puts facts in the middle and dimensions around them. Because several facts share
  the same dimensions (a *constellation* of stars), one Date slicer filters every time-based page.

Every relationship here follows the same three rules:

| Rule | Meaning | Why |
|---|---|---|
| **Many-to-one** (`*` → `1`) | Many fact rows point to one dimension row | The dimension key must be unique, otherwise rows would be double counted |
| **Single direction** | Filters flow from dimension to fact only | Predictable results; no hidden loops between facts |
| **Active** | Used automatically | At most one path between any two tables, so there is never a question of which one applies |

## 2. Dimensions

| Dimension | Key | Rows | Describes |
|---|---|---|---|
| Date | `Date` | 5,448 | Every calendar day 2012-01-01 to 2026-11-30; **marked as the date table** |
| Series | `Series Key` | 17 | Everything that has a return: 9 ETFs (1–9), 2 reference portfolios (101–102), 6 strategies (201–206) |
| Asset | `Asset Key` | 9 | The ETFs as *holdings*: ticker, asset class, exchange |
| Macro Series | `Macro Series Key` | 22 | FRED series: group, units, frequency |
| Factor | `Factor Code` | 7 | Fama-French factors plus alpha |
| Analysis Window | `Window Code` | 6 | Named periods used by pre-computed risk results |
| Stress Period | – (standalone) | 8 | Drawdown episodes with peak and trough dates |

**Series or Asset?** Use **Series** for performance ("how did SPY, 60/40 and Risk Parity do?") and
**Asset** for composition and prices ("what does Risk Parity hold?"). An Asset slicer does *not* filter
Returns, and a Series slicer does not filter Prices. They are separate because strategies have returns
but no ticker. Linking Series to Asset would also create two routes into the weight tables.

## 3. Every relationship explained

### Date (10)

| From | What it lets you do |
|---|---|
| Returns `Date` | Show performance for a year, a month or any period |
| Prices `Date` | Show prices and volume for a period |
| Dividends `Ex-Date` | Place each dividend on the day the ETF started trading without it |
| Risk-Free Rate `Date` | Match each day's T-bill return to the same day's returns (needed for Sharpe) |
| Factor Returns `Date` | Compare factor returns with ETF returns on the same day |
| Macro Point-in-Time `Date` | See what was *known* about the economy on that day (no hindsight) |
| Macro Releases `Observation Date` | Place a release on the period it *measures* (for revision analysis, not for trading signals) |
| Strategy Rebalances `Execution Date` | Show trades and costs on the day they happened; matches the day the cost hits Returns |
| Strategy Target Weights `Signal Date` | Show decisions on the day they were *made* (one session before execution) |
| Strategy Month-End Weights `Date` | Show holdings at each month end |

### Series (5)

| From | What it lets you do |
|---|---|
| Returns `Series Key` | Compare ETFs, reference portfolios and strategies in one chart |
| Strategy Rebalances `Series Key` | Show turnover and cost per strategy |
| Strategy Target Weights `Series Key` | Show what each strategy wanted to hold |
| Strategy Month-End Weights `Series Key` | Show what each strategy actually held |
| Reference Portfolio Weights `Series Key` | Show the fixed weights of EW9 and 60/40 |

Risk Contribution also links to Series (listed with Analysis Window below), making 6 in total.

### Asset (9)

| From | What it lets you do |
|---|---|
| Prices, Dividends `Asset Key` | Pick an ETF and see its prices and distributions |
| Strategy Target Weights, Strategy Month-End Weights, Reference Portfolio Weights `Asset Key` | Break a portfolio down by ETF or asset class |
| Risk Contribution `Asset Key` | See which holding causes the portfolio's risk |
| Factor Regression Coefficients, Factor Regression Fit `Asset Key` | See an ETF's factor exposures and fit |
| Correlation Matrix `Row Asset Key` | Filter the *rows* of the correlation grid |

### Macro Series (2), Factor (2), Analysis Window (4), Series for risk (1)

| From → To | What it lets you do |
|---|---|
| Macro Point-in-Time, Macro Releases → Macro Series | Choose a FRED series or a group such as Inflation |
| Factor Returns, Factor Regression Coefficients → Factor | Choose a factor once; filter its returns and the exposures together |
| Risk Contribution, Correlation Matrix, Factor Regression Coefficients, Factor Regression Fit → Analysis Window | Switch pre-computed results between periods such as "Calendar 2020" |
| Risk Contribution → Series | Choose whose risk to break down (EW9 or 60/40) |

Total: 10 + 6 + 9 + 2 + 2 + 4 = **33**.

## 4. What is deliberately not related

| Table or column | Reason |
|---|---|
| Stress Period | An episode is a *date range*, not a key. Stage 09 measures will read its peak and trough dates |
| Data Quality tables (5) | Audit lists shown on their own; filtering them by a market date would hide findings |
| Macro Releases `Available Date` | 179 blanks and 19 dates after the calendar ends (December 2026 publications); relating it would create a blank member in Date |
| Correlation Matrix `Column Asset Key` | Only one active relationship to Asset is possible. The column ticker was merged in Stage 07, so a second, inactive one is unnecessary |
| Analysis Window → Returns | Windows overlap (Calendar 2020 is inside Reporting), so a day belongs to several. Stage 09 measures will filter by the window's dates |

## 5. Design decisions

| Decision | Why |
|---|---|
| Marked `Date` as the date table, auto date/time off | Time-intelligence DAX needs one complete calendar; hidden auto-calendars waste memory and cause confusion |
| Calendar days, not only trading days | Time intelligence needs gap-free dates; `Is Trading Day` identifies sessions |
| Fact-side keys hidden | Users should slice by the dimension; slicing by a fact's own key silently filters only that fact |
| Surrogate keys and sort helpers hidden | Needed by the engine, meaningless to readers |
| Sort-by columns (Month, Weekday, Quarter, tickers, series, factors, status) | Otherwise Power BI sorts text alphabetically: Apr, Aug, Dec… |
| **No default summarisation** except 8 truly additive quantities (volume, row counts, files, bytes) | Adding up returns, prices, weights or correlations gives wrong numbers. Report figures come from explicit measures (Stage 09); `discourageImplicitMeasures` is on |
| Percent formats for returns and weights, ISO dates | 0.0136 reads as 1.36%; 2015-01-02 cannot be misread as 1 February |
| Macro values keep general number formats | Series have different units (percent, index, thousands) |
| Five Model View tabs | 33 lines on one page are hard to follow; each focused tab tells one story |

## 6. Validation

All engine checks ran in Power BI Desktop after a full refresh
(captured via `scripts/profile_powerbi_model.ps1`).

| Check | Result |
|---|---|
| Relationships | 33/33 active, many-to-one, single direction, state Ready |
| Dimension keys | Unique, 0 blanks in all 6 related dimensions |
| Orphan fact rows | **0**; for every relationship matched rows = fact rows |
| Date table | 5,448 rows = 5,448 distinct = 5,448 calendar days |
| Series keys in Returns | All 59,203 rows match one of the 17 series |
| Filters work | Returns by Series Type = 33,741 / 7,498 / 17,964; Prices per ticker = 3,749 |
| Power Query and data | Every query and all row, blank and type checks identical to Stage 07 |
| Boundary | 0 measures, 0 calculated columns, no visuals |

## 7. Requirement traceability

| Req | Evidence |
|---|---|
| DM-1 star schema | `test_star_schema_facts_connect_only_to_dimensions`; screenshots 01–05 |
| DM-2 validated relationships | `test_engine_dimension_keys_unique_and_no_orphans` (DAX queries in Desktop) |
| DM-3 cardinality, single direction | `test_engine_relationships_match_design`; screenshots 06, 07. No exceptions needed |
| DM-4 date table | `test_engine_date_table`, `test_date_table_is_marked_and_auto_date_time_off`; screenshot 08 |
| DM-5 no ambiguity | `test_filter_paths_are_unambiguous`, `test_no_bidirectional_many_to_many_or_inactive_relationships` |
| DM-6 documentation | This document |

## 8. The `DataStartDate` "Exception" label (from Stage 07)

**Result (updated in Stage 09): harmless, reproducible Desktop behaviour.** The parameter is correct. Two earlier
explanations were wrong: Stage 07 called the label normal for date parameters, and Stage 08 called it leftover
metadata that was resolved.

| Test | Finding |
|---|---|
| Sandbox with six unlabelled queries (`sandbox/stage08_parameter_check`) | Desktop labels Date parameters `Date` |
| Stage 08: label removed, project refreshed and saved | `Date` |
| Stage 09: first refresh after starting Desktop, then save | `Exception` (seen twice) |
| Stage 09: second refresh in the same session, then save | `Date` |
| Desktop trace files of these refreshes | Every evaluation of the parameter succeeds; no exception is logged |

The value (2012-01-01) and the filter that uses it (52,900 rows) were correct every time. Why the first refresh
writes this label is inside Desktop and not known. **Practical rule:** refresh twice before saving. A test fails if
`Exception` is ever committed. In Stage 06 the label was `Date` after both full refreshes, and the data was correct each time.

## 9. Additions by the compact Stage 06

Five tables and seven relationships, with the same rules (many-to-one, single direction, active). The model now has 9 dimensions,
18 facts, 5 data-quality tables and 40 relationships.

![Forecasts and frontier](../../assets/screenshots/12_model_view_forecasts_frontier.jpg)

| From | To | What it lets you do |
|---|---|---|
| Volatility Forecasts `Target Start` | Date | Find the forecasts *for* a period (not the day they were made) |
| Volatility Forecasts `Series Key` | Series | Choose an ETF or reference portfolio |
| Volatility Forecasts `Model Code` | Forecast Model | Compare EWMA with the baseline |
| VaR Backtest `Date`, `Series Key` | Date, Series | Count breaches by year and series |
| Frontier Weights `Point Key` | Frontier Portfolio | Click a point on the curve and see its weights |
| Frontier Weights `Asset Key` | Asset | Split the weights by ETF or asset class |

**Frontier Portfolio** is a dimension although it contains a few numbers: it describes 84 chart points. It is not linked to Analysis
Window, because that would connect two dimensions; its own `Estimation Window` column is used as a slicer. The return and volatility
columns are hidden so that reports use the measures.

## Text columns added in Stage 10

Four text columns make chart labels short and unique. Each is one `Table.AddColumn` step at the end of an existing query; no row,
value or relationship changed.

| Column | Example | Step |
|---|---|---|
| `Series[Short Name]` | `60/40` and `60/40 (reference)` instead of two identical long names | Added short name |
| `Macro Series[Indicator]` | `10Y Treasury yield (%)` | Added indicator name |
| `Stress Period[Episode]` | `Feb 2020`; `Aug 2020*` is the bond fall | Added episode name |
| `Frontier Portfolio[Chart Label]` | ETF and optimal portfolio names; invisible text for the 25 frontier points | Added chart label |
