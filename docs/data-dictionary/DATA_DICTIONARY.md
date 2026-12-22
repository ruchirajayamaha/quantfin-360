# Data dictionary

Analysis-ready datasets produced by `scripts/run_stage02.py build`.

- **Staging** (`data/staging/*.parquet`): typed tables for Python and DuckDB.
- **Curated** (`data/curated/*.csv`): the same tables with Power BI naming (`dim_` / `fact_`),
  UTF-8, comma-separated, ISO dates (`YYYY-MM-DD`), decimal point `.`, header row, no index.

Both folders are git-ignored (vendor licensing); rebuild them with the pipeline.
All returns and factor values are **decimals** (0.01 = 1%). Prices are in USD per share.

## Conventions

| Topic | Rule |
|---|---|
| Calendar | NYSE (XNYS) sessions from `exchange_calendars`; 3,749 sessions 2012-01-03 to 2026-11-30 |
| Data window | 2012-01-01 to 2026-11-30; `is_reporting_period` marks 2015-01-01 onward |
| Missing data | Never forward-filled, interpolated or back-filled; absent observations stay absent |
| Total return | `close_t / (close_{t-1} - dividend_t) - 1` (CRSP/Yahoo multiplicative convention), using issuer-verified dividends |
| Look-ahead | Macro values carry `available_date`; use a value only on or after it |
| Corrections | Only evidence-backed, listed in `config/data_corrections.yaml`, flagged per row |

## Dimensions

### `dim_asset` (9 rows, key `ticker`)
| Column | Type | Description |
|---|---|---|
| asset_key | int | Surrogate key 1..9 in config order |
| ticker | text | ETF symbol (SPY, QQQ, IWM, EFA, EEM, TLT, IEF, GLD, VNQ) |
| name | text | Fund name |
| asset_class | text | US Equity, International Equity, Fixed Income, Commodities, Real Estate |
| sub_class | text | e.g. Large Cap, Long Treasury, Gold |
| is_benchmark | bool | True for SPY |
| exchange | text | Listing venue reported by Yahoo (NYSEArca, NasdaqGM, ...) |
| currency | text | USD |
| first_trade_date | date | First trading date reported by Yahoo (all before 2012) |

### `dim_date` (5,448 rows, key `date`)
| Column | Type | Description |
|---|---|---|
| date | date | Every calendar day 2012-01-01 to 2026-11-30 |
| year, quarter, month | int | Calendar parts |
| month_name | text | Jan..Dec |
| year_month | text | `YYYY-MM` (joins to monthly facts) |
| iso_week | int | ISO week number |
| day_of_week | int | 1 = Monday .. 7 = Sunday |
| day_name | text | Mon..Sun |
| is_trading_day | bool | NYSE session |
| is_month_end_trading_day | bool | Last NYSE session of the month |
| is_reporting_period | bool | date >= 2015-01-01 |
| period_label | text | `Estimation warm-up` (2012-2014) or `Reporting` |

## Market facts

### `fact_price_daily` (33,741 rows, key `date`+`ticker`)
| Column | Type | Description |
|---|---|---|
| date | date | NYSE session |
| ticker | text | ETF symbol |
| open, high, low, close | float | Yahoo prices; `close` is split-adjusted, **not** dividend-adjusted |
| adj_close | float | Yahoo split- and dividend-adjusted close (vendor reference; level depends on download date) |
| volume | int | Shares traded |
| dividend | float | Cash distribution per share with ex-date = `date` (0 otherwise), after documented corrections |
| dividend_vendor | float | Distribution as reported by Yahoo |
| dividend_source | text | `yahoo` or `correction C-00x` |
| split_ratio | float | Split factor on the date (none in this window) |
| capital_gain | float | Capital-gain distribution reported by Yahoo (none in this window) |
| adj_factor | float | `adj_close / close` |

### `fact_return_daily` (33,741 rows, key `date`+`ticker`)
| Column | Type | Description |
|---|---|---|
| date, ticker | | Key |
| price_return | float | `close_t / close_{t-1} - 1` |
| total_return | float | **Primary** total return incl. distributions (see conventions) |
| total_return_vendor | float | Return implied by Yahoo `adj_close` (validation reference) |
| is_corrected | bool | True on the 2 rows affected by a documented dividend correction |

The first row (2012-01-03) uses the 2011-12-30 close as its base, so there is no missing first return.

### `fact_return_monthly` (1,611 rows = 9 x 179 months, key `ticker`+`year_month`)
| Column | Type | Description |
|---|---|---|
| ticker | text | ETF symbol |
| year_month | text | `YYYY-MM`, 2012-01 to 2026-11 |
| month_end_date | date | Last NYSE session of the month |
| trading_days | int | Sessions in the month |
| price_return | float | Compounded daily price returns |
| total_return | float | Compounded daily total returns |

### `fact_dividend` (655 rows, key `ticker`+`ex_date`)
| Column | Type | Description |
|---|---|---|
| ticker | text | ETF symbol (GLD has none) |
| ex_date | date | Ex-distribution date |
| dividend_per_share | float | USD per share (after corrections) |
| dividend_source | text | `yahoo` or `correction C-00x` |
| prior_close | float | Close on the session before the ex-date |
| dividend_yield_on_ex | float | `dividend_per_share / prior_close` |

## Factor facts (Kenneth R. French Data Library)

### `fact_factor_daily` (3,729 rows, key `date`) and `fact_factor_monthly` (178 rows, key `year_month`)
| Column | Description |
|---|---|
| date / year_month, month_end_date | Period key (monthly: calendar month end) |
| mkt_rf | Market excess return (CRSP value-weighted market minus T-bill) |
| smb, hml, rmw, cma | Size, value, profitability, investment factors (Fama-French 5-factor 2x3) |
| mom | Momentum factor |
| rf | One-month T-bill return for the period |
| smb_ff3, hml_ff3 | SMB and HML from the 3-factor model (constructed differently from the 5-factor versions) |

Coverage ends **2026-10-30** (library release built on the October 2026 CRSP file).

## Macro (FRED / ALFRED)

### `dim_macro_series` (22 rows, key `series_id`)
| Column | Description |
|---|---|
| series_id, title | FRED identifier and official title |
| group | Rates, Inflation, Risk, Credit, FX, Commodities, Financial Conditions, Labour, Growth, Cycle |
| frequency, frequency_short | Daily (D), Weekly (W), Monthly (M), Quarterly (Q) |
| units, seasonal_adjustment | As published by FRED |
| fred_last_updated, observation_start_fred, observation_end_fred | FRED metadata at download time |
| availability_rule | How `available_date` is determined |
| typical_publication_lag_days | Median days from period end to genuine first publication |
| is_ex_post | True for USREC (NBER recession dates are set after the fact) |
| uses_vintage | True when first-release data were downloaded (all except USREC) |
| missing_values_reported | Count of FRED `.` values (no observation, e.g. market holidays), dropped |
| why_included, notes, source_url | Rationale, FRED notes (incl. copyright), link |

### `fact_macro_observation` (key `series_id`+`observation_date`)
| Column | Description |
|---|---|
| series_id | FRED series |
| observation_date | FRED date (monthly/quarterly: period start; weekly: week-ending date; daily: the day) |
| period_end | End of the period the value describes |
| value_latest | Latest-vintage value (revised) |
| first_release_value | Value as first published (ALFRED), where archived |
| first_release_date | Date the value was first published (ALFRED), where archived |
| available_date | **First date the value may be used** (see below) |
| availability_basis | `first_release`, `typical_lag_estimate`, or `ex_post_label` |

`available_date` rules: the genuine ALFRED first-release date; or, where ALFRED has no vintage
for that observation or the "first release" is a later back-fill (series introduced or rebased
after the fact), `period_end` plus the series' median genuine publication lag
(`typical_lag_estimate`). USREC has no `available_date`. Observations run from 2010 (base for
year-over-year changes) to 2026-11-30.

## Data-quality tables

| Table | Grain | Purpose |
|---|---|---|
| fact_dq_check | one row per check | status (PASS/WARN/FAIL/INFO), metric, detail, run time |
| fact_dq_missing | dataset x item | expected vs present rows, gaps, unpublished periods, treatment |
| fact_dq_coverage | dataset x item | first/last date and row count |
| fact_dq_dividend_crosscheck | reference x ticker x ex-date | Yahoo vs issuer/exchange amounts and match status |

## Suggested Power BI relationships (Stage 08)

| From (many) | To (one) | Key |
|---|---|---|
| fact_price_daily, fact_return_daily | dim_date | date |
| fact_price_daily, fact_return_daily, fact_return_monthly, fact_dividend | dim_asset | ticker |
| fact_factor_daily | dim_date | date |
| fact_return_monthly, fact_factor_monthly | dim_date (month-end row) | month_end_date -> date |
