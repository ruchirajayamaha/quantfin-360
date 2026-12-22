# Warehouse data dictionary (generated)

Generated from the DuckDB catalogue (`COMMENT ON` metadata, constraints and row counts) by `scripts/run_stage03.py docs`. Do not edit by hand.

Schemas: `core` (star schema), `mart` (point-in-time marts and Power BI export views), `analytics` (Stage 04 reference analytics), `backtest` (Stage 05 walk-forward results), `predictive` (Stage 06 forecasts and frontier), `audit` (lineage and data quality). `staging` holds typed copies of the parquet inputs and is omitted here.

## `analytics.analysis_window` (table, 6 rows)

Named analysis/validation windows (config/analytics.yaml).

Primary key: `[window_code]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| window_code | VARCHAR | no |  |
| start_date | DATE | no |  |
| end_date | DATE | no |  |
| label | VARCHAR | no |  |
| n_sessions | INTEGER | no |  |

## `analytics.correlation_matrix` (table, 486 rows)

Pairwise Pearson correlation of daily total returns per window. Grain: window x asset x asset.

Primary key: `[window_code, asset_key_1, asset_key_2]`
Foreign key: `FOREIGN KEY (window_code) REFERENCES analytics.analysis_window(window_code)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| window_code | VARCHAR | no |  |
| asset_key_1 | SMALLINT | no |  |
| asset_key_2 | SMALLINT | no |  |
| correlation | DOUBLE | no |  |

## `analytics.dim_portfolio` (table, 2 rows)

Fixed-weight reference portfolios (EW9 equal weight, B6040 60/40 SPY/IEF), rebalanced daily. Not optimised (optimisation is Stage 05).

Primary key: `[portfolio_key]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| portfolio_key | SMALLINT | no |  |
| portfolio_code | VARCHAR | no |  |
| portfolio_name | VARCHAR | no |  |
| portfolio_type | VARCHAR | no |  |
| rebalancing | VARCHAR | no |  |

## `analytics.drawdown_episode` (table, 66 rows)

Maximum drawdown with peak, trough and recovery dates per window and series (recovery NULL if not recovered in the window).

Primary key: `[window_code, series_code]`
Foreign key: `FOREIGN KEY (window_code) REFERENCES analytics.analysis_window(window_code)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| window_code | VARCHAR | no |  |
| series_code | VARCHAR | no |  |
| max_drawdown | DOUBLE | no |  |
| peak_date | DATE | yes |  |
| trough_date | DATE | yes |  |
| recovery_date | DATE | yes |  |

## `analytics.factor_regression_coef` (table, 252 rows)

Fama-French 5 factors + momentum regression coefficients with Newey-West standard errors. Grain: asset x frequency x window x term.

Primary key: `[asset_key, frequency, window_code, term]`
Foreign key: `FOREIGN KEY (window_code) REFERENCES analytics.analysis_window(window_code)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| asset_key | SMALLINT | no |  |
| frequency | VARCHAR | no |  |
| window_code | VARCHAR | no |  |
| term | VARCHAR | no |  |
| coefficient | DOUBLE | no |  |
| std_error | DOUBLE | no |  |
| t_stat | DOUBLE | no |  |
| p_value | DOUBLE | no |  |

## `analytics.factor_regression_fit` (table, 36 rows)

Fit statistics of the factor regressions (R2, annualised alpha, Newey-West lags).

Primary key: `[asset_key, frequency, window_code]`
Foreign key: `FOREIGN KEY (window_code) REFERENCES analytics.analysis_window(window_code)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| asset_key | SMALLINT | no |  |
| frequency | VARCHAR | no |  |
| window_code | VARCHAR | no |  |
| start_date | DATE | no |  |
| end_date | DATE | no |  |
| n_obs | INTEGER | no |  |
| r_squared | DOUBLE | no |  |
| adj_r_squared | DOUBLE | no |  |
| alpha_annualized | DOUBLE | no | Intercept x 252 (daily) or x 12 (monthly) |
| alpha_t_stat | DOUBLE | no |  |
| nw_lags | INTEGER | no |  |

## `analytics.metric_reference` (table, 1,242 rows)

Python reference values of every KPI per window and series (ETFs and reference portfolios): validation targets for the DAX measures (Stage 09). Long format.

Primary key: `[window_code, series_code, metric]`
Foreign key: `FOREIGN KEY (window_code) REFERENCES analytics.analysis_window(window_code)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| window_code | VARCHAR | no |  |
| series_code | VARCHAR | no |  |
| series_type | VARCHAR | no |  |
| metric | VARCHAR | no | Metric name as defined in docs/analytics/METRIC_DEFINITIONS.md |
| value | DOUBLE | no |  |

## `analytics.portfolio_return_daily` (table, 7,498 rows)

Daily-rebalanced reference portfolio returns: sum of weight x asset total return. Grain: session x portfolio.

Primary key: `[date, portfolio_key]`
Foreign key: `FOREIGN KEY (portfolio_key) REFERENCES analytics.dim_portfolio(portfolio_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no |  |
| portfolio_key | SMALLINT | no |  |
| portfolio_return | DOUBLE | no |  |

## `analytics.portfolio_weight` (table, 11 rows)

Target weights of the reference portfolios (sum to 1 per portfolio). Grain: portfolio x asset.

Primary key: `[portfolio_key, asset_key]`
Foreign key: `FOREIGN KEY (portfolio_key) REFERENCES analytics.dim_portfolio(portfolio_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| portfolio_key | SMALLINT | no |  |
| asset_key | SMALLINT | no |  |
| weight | DOUBLE | no |  |

## `analytics.risk_contribution` (table, 33 rows)

Euler risk contribution of each asset to reference-portfolio volatility (annualised); components sum to portfolio volatility.

Primary key: `[portfolio_key, window_code, asset_key]`
Foreign key: `FOREIGN KEY (portfolio_key) REFERENCES analytics.dim_portfolio(portfolio_key)`
Foreign key: `FOREIGN KEY (window_code) REFERENCES analytics.analysis_window(window_code)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| portfolio_key | SMALLINT | no |  |
| window_code | VARCHAR | no |  |
| asset_key | SMALLINT | no |  |
| weight | DOUBLE | no |  |
| marginal_contribution | DOUBLE | no |  |
| component_contribution | DOUBLE | no |  |
| pct_contribution | DOUBLE | no | Share of portfolio volatility (components sum to 1) |
| portfolio_volatility | DOUBLE | no |  |

## `analytics.rolling_reference` (table, 41,239 rows)

Trailing 63/252-session volatility, beta and correlation vs SPY, cumulative return and drawdown from 2012-01-03: validation targets for the rolling DAX measures.

Primary key: `[date, series_code]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no |  |
| series_code | VARCHAR | no |  |
| series_type | VARCHAR | no |  |
| rolling_vol_63 | DOUBLE | yes |  |
| rolling_beta_63 | DOUBLE | yes |  |
| rolling_corr_63 | DOUBLE | yes |  |
| rolling_vol_252 | DOUBLE | yes |  |
| rolling_beta_252 | DOUBLE | yes |  |
| rolling_corr_252 | DOUBLE | yes |  |
| cumulative_return | DOUBLE | no |  |
| drawdown | DOUBLE | no |  |

## `audit.analytics_run` (table, 1 rows)

Stage 04 analytics computation metadata (data/analytics/_manifest.json)


| Column | Type | Nullable | Description |
|---|---|---|---|
| computed_at_utc | TIMESTAMP WITH TIME ZONE | yes |  |
| git_commit | VARCHAR | yes |  |
| config | VARCHAR | yes |  |
| input_warehouse_built_at_utc | TIMESTAMP WITH TIME ZONE | yes |  |
| input_warehouse_git_commit | VARCHAR | yes |  |

## `audit.backtest_run` (table, 1 rows)

Stage 05 backtest run metadata (data/backtest/_manifest.json) including the approved assumptions


| Column | Type | Nullable | Description |
|---|---|---|---|
| computed_at_utc | TIMESTAMP WITH TIME ZONE | yes |  |
| git_commit | VARCHAR | yes |  |
| backtest_window | DATE[] | yes |  |
| input_warehouse_built_at_utc | TIMESTAMP WITH TIME ZONE | yes |  |
| input_warehouse_layers | VARCHAR | yes |  |
| assumptions_json | JSON | yes |  |

## `audit.data_correction` (table, 2 rows)

Documented vendor-data corrections (config/data_corrections.yaml)

Primary key: `[correction_id]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| correction_id | VARCHAR | no |  |
| ticker | VARCHAR | no |  |
| date | DATE | no |  |
| field | VARCHAR | no |  |
| vendor_value | DOUBLE | no |  |
| corrected_value | DOUBLE | no |  |
| evidence_source | VARCHAR | no |  |
| evidence_url | VARCHAR | no |  |
| evidence_snapshot | VARCHAR | no |  |
| verified_on | DATE | no |  |

## `audit.dq_check` (table, 80 rows)

Stage 02 data-quality check results (PASS/WARN/FAIL/INFO)


| Column | Type | Nullable | Description |
|---|---|---|---|
| dataset | VARCHAR | yes |  |
| check_id | VARCHAR | yes |  |
| description | VARCHAR | yes |  |
| status | VARCHAR | yes |  |
| metric | VARCHAR | yes |  |
| detail | VARCHAR | yes |  |
| run_at_utc | VARCHAR | yes |  |

## `audit.dq_coverage` (table, 33 rows)

Stage 02 coverage report


| Column | Type | Nullable | Description |
|---|---|---|---|
| dataset | VARCHAR | yes |  |
| item | VARCHAR | yes |  |
| frequency | VARCHAR | yes |  |
| first_date | DATE | yes |  |
| last_date | DATE | yes |  |
| row_count | BIGINT | yes |  |

## `audit.dq_dividend_crosscheck` (table, 537 rows)

Yahoo distributions vs issuer/exchange references


| Column | Type | Nullable | Description |
|---|---|---|---|
| reference | VARCHAR | yes |  |
| ticker | VARCHAR | yes |  |
| ex_date | DATE | yes |  |
| dividend_per_share | DOUBLE | yes |  |
| total_distribution | DOUBLE | yes |  |
| abs_difference | DOUBLE | yes |  |
| status | VARCHAR | yes |  |
| corrected | BOOLEAN | yes |  |

## `audit.dq_missing` (table, 33 rows)

Stage 02 missing-data report


| Column | Type | Nullable | Description |
|---|---|---|---|
| dataset | VARCHAR | yes |  |
| item | VARCHAR | yes |  |
| expected | DOUBLE | yes |  |
| present | BIGINT | yes |  |
| missing_in_coverage | BIGINT | yes |  |
| not_yet_published | DOUBLE | yes |  |
| null_values | BIGINT | yes |  |
| treatment | VARCHAR | yes |  |

## `audit.source_snapshot` (table, 6 rows)

Raw snapshot manifests; is_pinned marks the snapshots used by the build

Primary key: `[source, snapshot_id]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| source | VARCHAR | no |  |
| snapshot_id | VARCHAR | no |  |
| completed_at | VARCHAR | no |  |
| file_count | INTEGER | no |  |
| total_bytes | BIGINT | no |  |
| is_pinned | BOOLEAN | no |  |
| raw_dir | VARCHAR | no |  |

## `audit.stage02_build` (table, 1 rows)

Stage 02 build metadata (snapshots, commit, row counts)


| Column | Type | Nullable | Description |
|---|---|---|---|
| built_at_utc | TIMESTAMP WITH TIME ZONE | yes |  |
| git_commit | VARCHAR | yes |  |
| snapshots | STRUCT(yahoo VARCHAR, ken_french VARCHAR, fred VARCHAR) | yes |  |
| date_window | STRUCT(data_start DATE, reporting_start DATE, "end" DATE) | yes |  |
| tables | STRUCT(prices_daily BIGINT, returns_daily BIGINT, returns_monthly BIGINT, dividends BIGINT, dim_asset BIGINT, factors_daily BIGINT, factors_monthly BIGINT, macro_series BIGINT, macro_observations BIGINT, dim_date BIGINT) | yes |  |

## `audit.warehouse_build` (table, 1 rows)

Warehouse build run metadata


| Column | Type | Nullable | Description |
|---|---|---|---|
| built_at_utc | VARCHAR | no |  |
| git_commit | VARCHAR | yes |  |
| duckdb_version | VARCHAR | no |  |
| sql_files | VARCHAR | no |  |
| note | VARCHAR | yes |  |
| layers | VARCHAR | no |  |

## `backtest.dim_strategy` (table, 6 rows)

Six walk-forward strategies (S6040, SEW, SIV, SMV, SMS, SRP) with their approved assumptions (monthly, 36-month window, t+1 session execution, 10 bp one-way cost).

Primary key: `[strategy_key]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| strategy_key | SMALLINT | no |  |
| strategy_code | VARCHAR | no |  |
| strategy_name | VARCHAR | no |  |
| family | VARCHAR | no |  |
| method | VARCHAR | no |  |
| rebalancing | VARCHAR | no |  |
| estimation_window_months | SMALLINT | no |  |
| execution_lag_sessions | SMALLINT | no |  |
| transaction_cost_bps | DOUBLE | no |  |
| max_weight | DOUBLE | yes |  |
| covariance | VARCHAR | yes |  |
| expected_returns | VARCHAR | yes |  |

## `backtest.strategy_metric` (table, 136 rows)

Python reference KPIs of strategies (net of costs) and SPY (cost-free market-index benchmark) over the BACKTEST window 2015-01-05..2026-11-30, measured from the common inception at the close of 2015-01-02 (Stage 04 definitions): validation targets for DAX.

Primary key: `[window_code, series_code, metric]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| window_code | VARCHAR | no |  |
| series_code | VARCHAR | no |  |
| metric | VARCHAR | no |  |
| value | DOUBLE | no |  |

## `backtest.strategy_rebalance` (table, 858 rows)

One row per strategy and month-end signal: estimation window, execution date, turnover, cost, solver status, fallback and cap flags, shrinkage intensities, ex-ante volatility.

Primary key: `[strategy_key, signal_date]`
Foreign key: `FOREIGN KEY (strategy_key) REFERENCES backtest.dim_strategy(strategy_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| strategy_key | SMALLINT | no |  |
| signal_date | DATE | no |  |
| execution_date | DATE | no |  |
| est_window_start | DATE | no |  |
| est_window_end | DATE | no |  |
| n_obs | INTEGER | no |  |
| turnover | DOUBLE | no |  |
| cost | DOUBLE | no |  |
| optimizer_success | BOOLEAN | no |  |
| optimizer_message | VARCHAR | no |  |
| fallback_used | BOOLEAN | no |  |
| cap_binding | BOOLEAN | no |  |
| lw_shrinkage | DOUBLE | yes |  |
| bayes_stein_phi | DOUBLE | yes |  |
| ex_ante_volatility | DOUBLE | no |  |

## `backtest.strategy_return_daily` (table, 17,964 rows)

Daily strategy returns: gross (drifted weights), turnover and cost on execution days, net = (1 + gross)(1 - cost) - 1. Grain: session x strategy. Common inception at the close of 2015-01-02: returns start 2015-01-05, and the first return also carries the 10 bp formation cost (turnover 1).

Primary key: `[date, strategy_key]`
Foreign key: `FOREIGN KEY (strategy_key) REFERENCES backtest.dim_strategy(strategy_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no |  |
| strategy_key | SMALLINT | no |  |
| gross_return | DOUBLE | no |  |
| turnover | DOUBLE | no |  |
| cost | DOUBLE | no |  |
| net_return | DOUBLE | no |  |

## `backtest.strategy_stress_result` (table, 56 rows)

Total return and maximum drawdown of each strategy and SPY from the close of the peak date to the close of the trough date.

Primary key: `[stress_code, series_code]`
Foreign key: `FOREIGN KEY (stress_code) REFERENCES backtest.stress_period(stress_code)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| stress_code | VARCHAR | no |  |
| series_code | VARCHAR | no |  |
| total_return | DOUBLE | no |  |
| max_drawdown | DOUBLE | no |  |
| n_sessions | INTEGER | no |  |

## `backtest.strategy_target_weight` (table, 7,722 rows)

Target weights decided at each signal date (executed the next session) with ex-ante risk contribution shares. Grain: strategy x signal x asset.

Primary key: `[strategy_key, signal_date, asset_key]`
Foreign key: `FOREIGN KEY (strategy_key, signal_date) REFERENCES backtest.strategy_rebalance(strategy_key, signal_date)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| strategy_key | SMALLINT | no |  |
| signal_date | DATE | no |  |
| asset_key | SMALLINT | no |  |
| target_weight | DOUBLE | no |  |
| ex_ante_risk_contribution | DOUBLE | no |  |

## `backtest.strategy_weight_month_end` (table, 7,722 rows)

End-of-day (post-trade, drifted) weights on month-end sessions. Grain: month-end x strategy x asset.

Primary key: `[date, strategy_key, asset_key]`
Foreign key: `FOREIGN KEY (strategy_key) REFERENCES backtest.dim_strategy(strategy_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no |  |
| strategy_key | SMALLINT | no |  |
| asset_key | SMALLINT | no |  |
| weight | DOUBLE | no |  |

## `backtest.stress_period` (table, 8 rows)

Stress episodes found from the data: SPY and IEF peak-to-trough drawdowns beyond -10% inside the backtest window.

Primary key: `[stress_code]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| stress_code | VARCHAR | no |  |
| stress_type | VARCHAR | no |  |
| label | VARCHAR | no |  |
| series | VARCHAR | no |  |
| peak_date | DATE | no |  |
| trough_date | DATE | no |  |
| recovery_date | DATE | yes |  |
| depth | DOUBLE | no |  |

## `core.dim_asset` (table, 9 rows)

ETF universe (9 funds). SPY is the benchmark.

Primary key: `[asset_key]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| asset_key | SMALLINT | no | Surrogate key (config order) |
| ticker | VARCHAR | no | ETF symbol (natural key) |
| asset_name | VARCHAR | no |  |
| asset_class | VARCHAR | no | US Equity, International Equity, Fixed Income, Commodities, Real Estate |
| sub_class | VARCHAR | no |  |
| is_benchmark | BOOLEAN | no | True for SPY |
| exchange | VARCHAR | yes | Listing venue reported by Yahoo |
| currency | VARCHAR | no |  |
| first_trade_date | DATE | no | First trading date reported by Yahoo (all before 2012) |
| sort_order | SMALLINT | no | Display order |

## `core.dim_date` (table, 5,448 rows)

Calendar dimension, one row per day 2012-01-01..2026-11-30, with NYSE trading-day attributes. Marked as the date table in Power BI.

Primary key: `[date]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no | Calendar date (primary key; relationship key for all facts) |
| date_key | INTEGER | no | Integer YYYYMMDD surrogate (alternative key) |
| year | SMALLINT | no |  |
| quarter | TINYINT | no |  |
| month | TINYINT | no |  |
| month_name | VARCHAR | no |  |
| year_month | VARCHAR | no | YYYY-MM label |
| year_quarter | VARCHAR | no | YYYY-Qn label |
| month_start_date | DATE | no | First calendar day of the month |
| month_end_date | DATE | no | Last calendar day of the month |
| iso_week | TINYINT | no |  |
| day_of_week | TINYINT | no | 1 = Monday .. 7 = Sunday |
| day_name | VARCHAR | no |  |
| is_trading_day | BOOLEAN | no | True on NYSE sessions (exchange_calendars XNYS) |
| trading_day_index | INTEGER | yes | Sequential number of the NYSE session (1 = 2012-01-03); NULL on non-trading days. Supports rolling N-session windows in DAX. |
| previous_trading_date | DATE | yes | Last NYSE session strictly before this date |
| is_month_end_trading_day | BOOLEAN | no | True on the last NYSE session of each month |
| is_reporting_period | BOOLEAN | no | True from 2015-01-01 (reporting period); earlier dates are estimation warm-up |
| period_label | VARCHAR | no | "Estimation warm-up" (2012-2014) or "Reporting" |

## `core.dim_macro_series` (table, 22 rows)

FRED series catalogue (22 series) with availability rules for point-in-time use.

Primary key: `[macro_series_key]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| macro_series_key | SMALLINT | no |  |
| series_id | VARCHAR | no | FRED identifier (natural key) |
| title | VARCHAR | no |  |
| series_group | VARCHAR | no | Rates, Inflation, Risk, Credit, FX, Commodities, Financial Conditions, Labour, Growth, Cycle |
| frequency | VARCHAR | no |  |
| frequency_code | VARCHAR | no | D, W, M or Q |
| units | VARCHAR | yes |  |
| seasonal_adjustment | VARCHAR | yes |  |
| availability_rule | VARCHAR | no |  |
| typical_publication_lag_days | DOUBLE | yes | Median days from period end to genuine first publication (ALFRED) |
| is_ex_post | BOOLEAN | no | True for USREC: NBER recession dates are set after the fact; never usable in real time |
| uses_vintage | BOOLEAN | no |  |
| missing_values_reported | INTEGER | no | Count of FRED "." values (no observation), dropped in Stage 02 |
| why_included | VARCHAR | no |  |
| fred_last_updated | VARCHAR | yes |  |
| source_url | VARCHAR | no |  |
| notes | VARCHAR | yes |  |

## `core.fact_dividend` (table, 655 rows)

Cash distributions per share (after documented corrections). Grain: ex-date x ETF.

Primary key: `[ex_date, asset_key]`
Foreign key: `FOREIGN KEY (ex_date) REFERENCES core.dim_date(date)`
Foreign key: `FOREIGN KEY (asset_key) REFERENCES core.dim_asset(asset_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| ex_date | DATE | no |  |
| asset_key | SMALLINT | no |  |
| dividend_per_share | DOUBLE | no |  |
| dividend_source | VARCHAR | no |  |
| prior_close | DOUBLE | no |  |
| dividend_yield_on_ex | DOUBLE | no |  |

## `core.fact_factor_daily` (table, 3,729 rows)

Fama-French 5 factors, momentum, risk-free and FF3 SMB/HML (decimals). Grain: session. Ends 2026-10-30.

Primary key: `[date]`
Foreign key: `FOREIGN KEY (date) REFERENCES core.dim_date(date)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no |  |
| mkt_rf | DOUBLE | no |  |
| smb | DOUBLE | no |  |
| hml | DOUBLE | no |  |
| rmw | DOUBLE | no |  |
| cma | DOUBLE | no |  |
| mom | DOUBLE | no |  |
| rf | DOUBLE | no | One-month T-bill return for the day (French library) |
| smb_ff3 | DOUBLE | no |  |
| hml_ff3 | DOUBLE | no |  |

## `core.fact_factor_monthly` (table, 178 rows)

Monthly factors (decimals). Grain: calendar month; month_end_date = calendar month end. Ends 2026-10.

Primary key: `[month_end_date]`
Foreign key: `FOREIGN KEY (month_end_date) REFERENCES core.dim_date(date)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| month_end_date | DATE | no |  |
| year_month | VARCHAR | no |  |
| mkt_rf | DOUBLE | no |  |
| smb | DOUBLE | no |  |
| hml | DOUBLE | no |  |
| rmw | DOUBLE | no |  |
| cma | DOUBLE | no |  |
| mom | DOUBLE | no |  |
| rf | DOUBLE | no |  |
| smb_ff3 | DOUBLE | no |  |
| hml_ff3 | DOUBLE | no |  |

## `core.fact_macro_observation` (table, 59,966 rows)

FRED observations with first-release values and availability dates. Grain: series x observation date.

Primary key: `[macro_series_key, observation_date]`
Foreign key: `FOREIGN KEY (macro_series_key) REFERENCES core.dim_macro_series(macro_series_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| macro_series_key | SMALLINT | no |  |
| observation_date | DATE | no | FRED date (monthly/quarterly: period start; weekly: week end; daily: the day) |
| period_end | DATE | no | End of the period the value describes |
| value_latest | DOUBLE | no | Latest-vintage (revised) value |
| first_release_value | DOUBLE | yes | Value as first published (ALFRED), where archived |
| first_release_date | DATE | yes |  |
| available_date | DATE | yes | First date the value may be used (NULL for ex-post USREC) |
| availability_basis | VARCHAR | no | first_release, typical_lag_estimate or ex_post_label |

## `core.fact_price_daily` (table, 33,741 rows)

Daily OHLCV, adjusted close and cash distributions. Grain: session x ETF.

Primary key: `[date, asset_key]`
Foreign key: `FOREIGN KEY (date) REFERENCES core.dim_date(date)`
Foreign key: `FOREIGN KEY (asset_key) REFERENCES core.dim_asset(asset_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no |  |
| asset_key | SMALLINT | no |  |
| open | DOUBLE | no |  |
| high | DOUBLE | no |  |
| low | DOUBLE | no |  |
| close | DOUBLE | no | Split-adjusted close (not dividend-adjusted) |
| adj_close | DOUBLE | no | Yahoo split+dividend adjusted close (vendor reference; level depends on download date) |
| adj_factor | DOUBLE | no |  |
| volume | BIGINT | no |  |
| dividend | DOUBLE | no | Cash distribution per share with ex-date = date, after documented corrections |
| dividend_vendor | DOUBLE | no | Distribution as reported by Yahoo |
| dividend_source | VARCHAR | no | yahoo or correction C-00x (see audit.data_correction) |
| split_ratio | DOUBLE | no |  |
| capital_gain | DOUBLE | no |  |

## `core.fact_return_daily` (table, 33,741 rows)

Daily simple returns. Grain: session x ETF.

Primary key: `[date, asset_key]`
Foreign key: `FOREIGN KEY (date) REFERENCES core.dim_date(date)`
Foreign key: `FOREIGN KEY (asset_key) REFERENCES core.dim_asset(asset_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no |  |
| asset_key | SMALLINT | no |  |
| price_return | DOUBLE | no | close_t / close_(t-1) - 1 |
| total_return | DOUBLE | no | Primary total return: close_t / (close_(t-1) - dividend_t) - 1, using verified dividends |
| total_return_vendor | DOUBLE | no | Return implied by Yahoo adjusted close (audit reference) |
| is_corrected | BOOLEAN | no | True on the rows affected by a documented dividend correction |

## `core.fact_return_monthly` (table, 1,611 rows)

Monthly returns compounded from daily returns. Grain: month x ETF.

Primary key: `[month_end_date, asset_key]`
Foreign key: `FOREIGN KEY (month_end_date) REFERENCES core.dim_date(date)`
Foreign key: `FOREIGN KEY (asset_key) REFERENCES core.dim_asset(asset_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| month_end_date | DATE | no | Last NYSE session of the month (relationship key to dim_date) |
| asset_key | SMALLINT | no |  |
| year_month | VARCHAR | no |  |
| trading_days | SMALLINT | no |  |
| price_return | DOUBLE | no |  |
| total_return | DOUBLE | no |  |

## `mart.macro_daily_pit` (table, 78,729 rows)

Point-in-time macro values: for each NYSE session x real-time series, the latest observation published by that date. Grain: session x series.


| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | yes | As-of date (NYSE session) |
| macro_series_key | SMALLINT | yes |  |
| observation_date | DATE | yes | Observation period of the value known on that date |
| period_end | DATE | yes |  |
| available_date | DATE | yes | Publication (availability) date of that observation; always <= date |
| value_pit | DOUBLE | yes | Value usable on that date: first-release value where archived, else latest value |
| value_vintage | VARCHAR | yes | first_release (genuine), first_archived (back-filled history), or latest_revised (no archived first release) |
| value_latest | DOUBLE | yes | Latest revised value of the same observation (hindsight; do not use for real-time signals) |
| availability_basis | VARCHAR | yes |  |
| days_since_observation | INTEGER | yes | Calendar days between the as-of date and the observation date (staleness) |

## `mart.macro_monthly_pit` (table, 3,759 rows)

Point-in-time macro values as known on the last NYSE session of each month. Grain: month-end session x series.


| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | yes |  |
| macro_series_key | SMALLINT | yes |  |
| observation_date | DATE | yes |  |
| period_end | DATE | yes |  |
| available_date | DATE | yes |  |
| value_pit | DOUBLE | yes |  |
| value_vintage | VARCHAR | yes |  |
| value_latest | DOUBLE | yes |  |
| availability_basis | VARCHAR | yes |  |
| days_since_observation | INTEGER | yes |  |

## `mart.risk_free_daily` (table, 3,749 rows)

Daily risk-free return from the 3-month T-bill (DTB3), point-in-time. Grain: NYSE session.


| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | yes |  |
| dtb3_percent | DOUBLE | yes | DTB3 value (percent p.a.) known on the date |
| dtb3_observation_date | DATE | yes |  |
| rf_daily | DOUBLE | yes | Daily risk-free return: (1 + DTB3/100)^(1/252) - 1 |
| rf_daily_french | DOUBLE | yes | French library daily RF for comparison (NULL after 2026-10-30) |

## `predictive.dim_forecast_model` (table, 2 rows)

Volatility forecast models (EWMA and the historical baseline)

Primary key: `[model_code]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| model_code | VARCHAR | no |  |
| model_name | VARCHAR | no |  |
| sort_order | SMALLINT | no |  |

## `predictive.forecast_summary` (table, 22 rows)

Python reference: MAE, RMSE and bias per series and model (validation target for DAX)


| Column | Type | Nullable | Description |
|---|---|---|---|
| series_key | BIGINT | yes |  |
| model_code | VARCHAR | yes |  |
| n_forecasts | BIGINT | yes |  |
| mae | DOUBLE | yes |  |
| rmse | DOUBLE | yes |  |
| bias | DOUBLE | yes |  |

## `predictive.frontier_portfolio` (table, 84 rows)

In-sample efficient frontier, single ETFs, and the out-of-sample strategies for comparison

Primary key: `[point_key]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| point_key | SMALLINT | no |  |
| window_code | VARCHAR | no |  |
| window_label | VARCHAR | no |  |
| basis | VARCHAR | no | In-sample (illustrative) or out-of-sample backtest; the two must not be confused |
| point_type | VARCHAR | no |  |
| point_name | VARCHAR | no |  |
| point_order | SMALLINT | no |  |
| expected_return | DOUBLE | no |  |
| volatility | DOUBLE | no |  |
| sharpe_ratio | DOUBLE | no |  |

## `predictive.frontier_weight` (table, 486 rows)

Asset weights of the frontier, minimum-variance and maximum-Sharpe portfolios

Primary key: `[point_key, asset_key]`
Foreign key: `FOREIGN KEY (point_key) REFERENCES predictive.frontier_portfolio(point_key)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| point_key | SMALLINT | no |  |
| asset_key | SMALLINT | no |  |
| weight | DOUBLE | no |  |

## `predictive.var_backtest` (table, 32,934 rows)

One-day-ahead historical VaR from the 252 previous returns, and whether the day's return was below it

Primary key: `[date, series_key]`

| Column | Type | Nullable | Description |
|---|---|---|---|
| date | DATE | no |  |
| series_key | SMALLINT | no |  |
| var_95 | DOUBLE | no |  |
| breach_95 | BOOLEAN | no |  |
| var_99 | DOUBLE | no |  |
| breach_99 | BOOLEAN | no |  |

## `predictive.var_summary` (table, 22 rows)

Python reference: breach counts, rates and Kupiec test (validation target for DAX)


| Column | Type | Nullable | Description |
|---|---|---|---|
| series_key | BIGINT | yes |  |
| confidence | DOUBLE | yes |  |
| n_days | BIGINT | yes |  |
| breaches | BIGINT | yes |  |
| breach_rate | DOUBLE | yes |  |
| kupiec_lr | DOUBLE | yes |  |
| kupiec_p_value | DOUBLE | yes |  |

## `predictive.volatility_forecast` (table, 3,124 rows)

Walk-forward volatility forecasts for the next 21 sessions and the realised volatility; non-overlapping targets

Primary key: `[series_key, model_code, origin_date]`
Foreign key: `FOREIGN KEY (model_code) REFERENCES predictive.dim_forecast_model(model_code)`

| Column | Type | Nullable | Description |
|---|---|---|---|
| series_key | SMALLINT | no |  |
| model_code | VARCHAR | no |  |
| origin_date | DATE | no | Last day whose return was used by the forecast |
| target_start | DATE | no |  |
| target_end | DATE | no |  |
| forecast_volatility | DOUBLE | no | Annualised forecast made at the close of origin_date |
| realised_volatility | DOUBLE | no | sqrt(252 x mean squared return) over target_start..target_end |

## Power BI export views

Each `mart.pbi_*` view is exported to `data/powerbi/<name>.csv` (name without the `pbi_` prefix). Columns are frozen in `config/powerbi_export_contract.yaml`.

| View | Rows | Export file |
|---|---|---|
| mart.pbi_audit_data_correction | 2 | data/powerbi/audit_data_correction.csv |
| mart.pbi_audit_source_snapshot | 6 | data/powerbi/audit_source_snapshot.csv |
| mart.pbi_dim_analysis_window | 6 | data/powerbi/dim_analysis_window.csv |
| mart.pbi_dim_asset | 9 | data/powerbi/dim_asset.csv |
| mart.pbi_dim_date | 5,448 | data/powerbi/dim_date.csv |
| mart.pbi_dim_forecast_model | 2 | data/powerbi/dim_forecast_model.csv |
| mart.pbi_dim_frontier_portfolio | 84 | data/powerbi/dim_frontier_portfolio.csv |
| mart.pbi_dim_macro_series | 22 | data/powerbi/dim_macro_series.csv |
| mart.pbi_dim_portfolio | 2 | data/powerbi/dim_portfolio.csv |
| mart.pbi_dim_strategy | 6 | data/powerbi/dim_strategy.csv |
| mart.pbi_dim_stress_period | 8 | data/powerbi/dim_stress_period.csv |
| mart.pbi_dq_check | 80 | data/powerbi/dq_check.csv |
| mart.pbi_dq_coverage | 33 | data/powerbi/dq_coverage.csv |
| mart.pbi_dq_dividend_crosscheck | 537 | data/powerbi/dq_dividend_crosscheck.csv |
| mart.pbi_dq_missing | 33 | data/powerbi/dq_missing.csv |
| mart.pbi_fact_correlation_matrix | 486 | data/powerbi/fact_correlation_matrix.csv |
| mart.pbi_fact_dividend | 655 | data/powerbi/fact_dividend.csv |
| mart.pbi_fact_factor_daily | 3,729 | data/powerbi/fact_factor_daily.csv |
| mart.pbi_fact_factor_monthly | 178 | data/powerbi/fact_factor_monthly.csv |
| mart.pbi_fact_factor_regression_coef | 252 | data/powerbi/fact_factor_regression_coef.csv |
| mart.pbi_fact_factor_regression_fit | 36 | data/powerbi/fact_factor_regression_fit.csv |
| mart.pbi_fact_frontier_weight | 486 | data/powerbi/fact_frontier_weight.csv |
| mart.pbi_fact_macro_daily_pit | 78,729 | data/powerbi/fact_macro_daily_pit.csv |
| mart.pbi_fact_macro_monthly_pit | 3,759 | data/powerbi/fact_macro_monthly_pit.csv |
| mart.pbi_fact_macro_observation | 59,966 | data/powerbi/fact_macro_observation.csv |
| mart.pbi_fact_portfolio_return_daily | 7,498 | data/powerbi/fact_portfolio_return_daily.csv |
| mart.pbi_fact_portfolio_weight | 11 | data/powerbi/fact_portfolio_weight.csv |
| mart.pbi_fact_price_daily | 33,741 | data/powerbi/fact_price_daily.csv |
| mart.pbi_fact_return_daily | 33,741 | data/powerbi/fact_return_daily.csv |
| mart.pbi_fact_return_monthly | 1,611 | data/powerbi/fact_return_monthly.csv |
| mart.pbi_fact_risk_contribution | 33 | data/powerbi/fact_risk_contribution.csv |
| mart.pbi_fact_risk_free_daily | 3,749 | data/powerbi/fact_risk_free_daily.csv |
| mart.pbi_fact_strategy_rebalance | 858 | data/powerbi/fact_strategy_rebalance.csv |
| mart.pbi_fact_strategy_return_daily | 17,964 | data/powerbi/fact_strategy_return_daily.csv |
| mart.pbi_fact_strategy_target_weight | 7,722 | data/powerbi/fact_strategy_target_weight.csv |
| mart.pbi_fact_strategy_weight_month_end | 7,722 | data/powerbi/fact_strategy_weight_month_end.csv |
| mart.pbi_fact_var_backtest | 32,934 | data/powerbi/fact_var_backtest.csv |
| mart.pbi_fact_volatility_forecast | 3,124 | data/powerbi/fact_volatility_forecast.csv |
