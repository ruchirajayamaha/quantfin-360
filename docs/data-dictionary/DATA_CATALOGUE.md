# Data catalogue

Every dataset of QUANTFIN 360: what it is, where it came from, whether it is published here, and why.
All files are the original project files. Nothing is synthetic, sampled, shortened or rounded.

**At a glance**

| | Files |
|---|--:|
| Power BI input CSV files | 38 |
| – published, byte-identical | **22** |
| – kept local because of provider terms | 16 |
| Original files published in total (CSV and Parquet) | 53 |
| CSV conversions of Parquet-only outputs | 6 |
| CSV files you can open on GitHub | **33** |

- Reasons and provider terms: [DATA_SOURCES_AND_LICENSING.md](DATA_SOURCES_AND_LICENSING.md)
- Every column and its type: [DATASET_SCHEMAS.md](DATASET_SCHEMAS.md)
- SHA-256 of every file, published or not: [PUBLICATION_MANIFEST.json](../../data/PUBLICATION_MANIFEST.json)
- Check the published files yourself: `python scripts/verify_published_data.py`

**Contents:** [1. Power BI input tables](#1-power-bi-input-tables) · [2. Original raw data](#2-original-raw-data) ·
[3. Cleaned and transformed data](#3-cleaned-and-transformed-data) · [4. Calculated analytical outputs](#4-calculated-analytical-outputs) ·
[5. Restricted source data](#5-restricted-source-data) · [6. Warehouse and archive](#6-warehouse-and-archive) · [7. How to rebuild the local files](#7-how-to-rebuild-the-local-files)

## 1. Power BI input tables

The 38 CSV files exported from the warehouse for Power BI. All 38 match the export manifest and the column contract.
Power Query loads 35 of them; the three monthly files (`fact_return_monthly`, `fact_factor_monthly`, `fact_macro_monthly_pit`)
are exported but not loaded.

### Files

| Dataset Name | Source | Format | Rows | Columns | Date Range | Purpose | Publication Status | Download Link | Processing Code |
|---|---|---|--:|--:|---|---|---|---|---|
| `audit_data_correction.csv` | Project audit | CSV | 2 | 10 | 2012-11-01 to 2020-09-21 | Log of the two verified dividend corrections | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/audit_data_correction.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `audit_source_snapshot.csv` | Project audit | CSV | 6 | 7 | – | Which raw snapshots were used, with file counts and sizes | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/audit_source_snapshot.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_analysis_window.csv` | Project configuration | CSV | 6 | 5 | 2012-01-03 to 2026-11-30 | Six fixed analysis periods | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dim_analysis_window.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_asset.csv` | Project configuration; Yahoo metadata | CSV | 9 | 10 | – | The nine ETFs: name, asset class, benchmark flag | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dim_asset.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_date.csv` | NYSE calendar (exchange_calendars) | CSV | 5,448 | 19 | 2012-01-01 to 2026-11-30 | Calendar with NYSE trading-day flags | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dim_date.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_forecast_model.csv` | Project configuration | CSV | 2 | 3 | – | The two volatility models | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dim_forecast_model.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_frontier_portfolio.csv` | Calculated from Yahoo Finance; FRED | CSV | 84 | 10 | Periods within 2015-01-02 to 2026-11-30 | Efficient-frontier points: return, volatility, Sharpe ratio | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dim_frontier_portfolio.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_portfolio.csv` | Project configuration | CSV | 2 | 5 | – | The two reference portfolios | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dim_portfolio.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_strategy.csv` | Project configuration | CSV | 6 | 12 | – | The six rule-based strategies and their settings | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dim_strategy.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_stress_period.csv` | Calculated from Yahoo Finance | CSV | 8 | 8 | 2015-07-20 to 2026-11-20 | Eight stress episodes with dates and depth | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dim_stress_period.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dq_check.csv` | Checks on all sources | CSV | 80 | 7 | – | Results of all 80 data-quality checks | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dq_check.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dq_coverage.csv` | Checks on all sources | CSV | 33 | 6 | 2012-01-01 to 2026-11-30 | Date coverage per series | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dq_coverage.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dq_missing.csv` | Checks on all sources | CSV | 33 | 8 | – | Missing-value counts per series | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/dq_missing.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_correlation_matrix.csv` | Calculated from Yahoo Finance | CSV | 486 | 4 | Periods within 2012-01-03 to 2026-11-30 | Pairwise ETF correlations for six periods | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_correlation_matrix.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_factor_regression_coef.csv` | Calculated from Yahoo Finance; Kenneth French | CSV | 252 | 8 | Periods within 2012-01-03 to 2026-10-31 | Factor regression coefficients with Newey-West errors | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_factor_regression_coef.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_factor_regression_fit.csv` | Calculated from Yahoo Finance; Kenneth French | CSV | 36 | 11 | Periods within 2012-01-03 to 2026-10-31 | Factor regression fit: R-squared, alpha, observations | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_factor_regression_fit.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_frontier_weight.csv` | Calculated from Yahoo Finance; FRED | CSV | 486 | 3 | Periods within 2015-01-02 to 2026-11-30 | ETF weights of every frontier portfolio | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_frontier_weight.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_portfolio_weight.csv` | Project configuration | CSV | 11 | 3 | – | Fixed weights of the two reference portfolios | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_portfolio_weight.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_risk_contribution.csv` | Calculated from Yahoo Finance | CSV | 33 | 8 | Periods within 2012-01-03 to 2026-11-30 | Share of portfolio risk per ETF | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_risk_contribution.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_strategy_rebalance.csv` | Calculated from Yahoo Finance; FRED | CSV | 858 | 15 | 2014-12-31 to 2026-11-02 | Every rebalance: dates, turnover, cost, optimizer status | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_strategy_rebalance.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_strategy_target_weight.csv` | Calculated from Yahoo Finance; FRED | CSV | 7,722 | 5 | 2014-12-31 to 2026-10-30 | Target weights chosen at each rebalance | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_strategy_target_weight.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_volatility_forecast.csv` | Calculated from Yahoo Finance | CSV | 3,124 | 7 | 2015-01-02 to 2026-11-11 | 21-day volatility forecasts and outcomes | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/powerbi/fact_volatility_forecast.csv) | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dim_macro_series.csv` | FRED / ALFRED | CSV | 22 | 17 | – | Names, units and notes of 22 macro series | Kept local | [Official source](https://fred.stlouisfed.org/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `dq_dividend_crosscheck.csv` | Yahoo Finance, iShares, Nasdaq | CSV | 537 | 8 | 2012-02-01 to 2026-11-02 | Yahoo dividends compared with iShares and Nasdaq | Kept local | [Yahoo](https://finance.yahoo.com/) · [iShares](https://www.ishares.com/us) · [Nasdaq](https://www.nasdaq.com/market-activity/etf/qqq/dividend-history); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_dividend.csv` | Yahoo Finance | CSV | 655 | 6 | 2012-02-01 to 2026-11-02 | ETF distributions with prior close | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_factor_daily.csv` | Kenneth French | CSV | 3,729 | 10 | 2012-01-03 to 2026-10-30 | Daily Fama-French factors, momentum and risk-free rate | Kept local | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_factor_monthly.csv` | Kenneth French | CSV | 178 | 11 | 2012-01-31 to 2026-10-31 | Monthly Fama-French factors, momentum and risk-free rate | Kept local | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_macro_daily_pit.csv` | FRED / ALFRED | CSV | 78,729 | 10 | 2012-01-03 to 2026-11-30 | Macro values known on each trading day | Kept local | [Official source](https://fred.stlouisfed.org/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_macro_monthly_pit.csv` | FRED / ALFRED | CSV | 3,759 | 10 | 2012-01-31 to 2026-11-30 | Macro values known at each month end | Kept local | [Official source](https://fred.stlouisfed.org/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_macro_observation.csv` | FRED / ALFRED | CSV | 59,966 | 8 | 2010-01-01 to 2026-11-30 | All macro observations with first release and latest value | Kept local | [Official source](https://fred.stlouisfed.org/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_portfolio_return_daily.csv` | Calculated from Yahoo Finance | CSV | 7,498 | 3 | 2012-01-03 to 2026-11-30 | Daily returns of the two reference portfolios | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_price_daily.csv` | Yahoo Finance | CSV | 33,741 | 14 | 2012-01-03 to 2026-11-30 | Daily open, high, low, close, adjusted close, volume | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_return_daily.csv` | Yahoo Finance | CSV | 33,741 | 6 | 2012-01-03 to 2026-11-30 | Daily price and total returns per ETF | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_return_monthly.csv` | Yahoo Finance | CSV | 1,611 | 6 | 2012-01-31 to 2026-11-30 | Monthly returns per ETF | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_risk_free_daily.csv` | FRED; Kenneth French | CSV | 3,749 | 5 | 2012-01-03 to 2026-11-30 | Daily risk-free rate | Kept local | [FRED](https://fred.stlouisfed.org/series/DTB3) · [French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_strategy_return_daily.csv` | Calculated from Yahoo Finance; FRED | CSV | 17,964 | 6 | 2015-01-05 to 2026-11-30 | Daily gross and net returns of six strategies | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_strategy_weight_month_end.csv` | Calculated from Yahoo Finance; FRED | CSV | 7,722 | 4 | 2015-01-30 to 2026-11-30 | Actual weights at each month end | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |
| `fact_var_backtest.csv` | Calculated from Yahoo Finance | CSV | 32,934 | 6 | 2015-01-05 to 2026-11-30 | Daily value-at-risk limits and breaches | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [290_powerbi_export_views.sql](https://github.com/ruchirajayamaha/quantfin-360/blob/main/sql/marts/290_powerbi_export_views.sql) |

### Where each file is used

"Model only" means the table is loaded into the Power BI model but no visual on a page uses it.

| CSV file | Data class | Power BI tables | Dashboard pages |
|---|---|---|---|
| `audit_data_correction.csv` | Calculated Analytical Output | Data Corrections | Model only |
| `audit_source_snapshot.csv` | Calculated Analytical Output | Source Snapshots | Model only |
| `dim_analysis_window.csv` | Transformed Data | Analysis Window | All six pages (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `dim_asset.csv` | Transformed Data | Asset, Correlation Matrix, Series | All six pages (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `dim_date.csv` | Transformed Data | Date | Market Intelligence, Portfolio Analytics, Risk Intelligence, Predictive Analytics, Strategy & Backtesting (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `dim_forecast_model.csv` | Transformed Data | Forecast Model | Predictive Analytics |
| `dim_frontier_portfolio.csv` | Calculated Analytical Output | Frontier Portfolio | Portfolio Optimization |
| `dim_macro_series.csv` | Cleaned Data | Macro Series | Market Intelligence |
| `dim_portfolio.csv` | Transformed Data | Series | Market Intelligence, Portfolio Analytics, Risk Intelligence, Predictive Analytics, Strategy & Backtesting (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `dim_strategy.csv` | Transformed Data | Series | Market Intelligence, Portfolio Analytics, Risk Intelligence, Predictive Analytics, Strategy & Backtesting (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `dim_stress_period.csv` | Calculated Analytical Output | Stress Period | Market Intelligence, Portfolio Analytics, Risk Intelligence, Predictive Analytics, Strategy & Backtesting (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `dq_check.csv` | Calculated Analytical Output | DQ Checks | Model only |
| `dq_coverage.csv` | Calculated Analytical Output | Macro Series | Market Intelligence |
| `dq_dividend_crosscheck.csv` | Restricted Source Data | Dividend Cross-Check | Model only |
| `dq_missing.csv` | Calculated Analytical Output | DQ Missing Data | Model only |
| `fact_correlation_matrix.csv` | Calculated Analytical Output | Correlation Matrix | Market Intelligence |
| `fact_dividend.csv` | Cleaned Data | Dividends | Model only |
| `fact_factor_daily.csv` | Cleaned Data | Factor Returns | Model only |
| `fact_factor_monthly.csv` | Cleaned Data | None | Not loaded |
| `fact_factor_regression_coef.csv` | Calculated Analytical Output | Factor Regression Coefficients | Model only |
| `fact_factor_regression_fit.csv` | Calculated Analytical Output | Factor Regression Fit | Model only |
| `fact_frontier_weight.csv` | Calculated Analytical Output | Frontier Weights | Portfolio Optimization |
| `fact_macro_daily_pit.csv` | Transformed Data | Macro Point-in-Time | Market Intelligence |
| `fact_macro_monthly_pit.csv` | Transformed Data | None | Not loaded |
| `fact_macro_observation.csv` | Cleaned Data | Macro Releases | Model only |
| `fact_portfolio_return_daily.csv` | Calculated Analytical Output | Returns | Market Intelligence, Portfolio Analytics, Risk Intelligence, Predictive Analytics, Strategy & Backtesting (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `fact_portfolio_weight.csv` | Transformed Data | Reference Portfolio Weights | Portfolio Analytics, Risk Intelligence |
| `fact_price_daily.csv` | Cleaned Data | Prices | Model only |
| `fact_return_daily.csv` | Transformed Data | Returns | Market Intelligence, Portfolio Analytics, Risk Intelligence, Predictive Analytics, Strategy & Backtesting (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `fact_return_monthly.csv` | Transformed Data | None | Not loaded |
| `fact_risk_contribution.csv` | Calculated Analytical Output | Risk Contribution | Model only |
| `fact_risk_free_daily.csv` | Transformed Data | Risk-Free Rate | Market Intelligence, Portfolio Analytics, Strategy & Backtesting (+ 2 hidden: Series Detail, Series tooltip) |
| `fact_strategy_rebalance.csv` | Calculated Analytical Output | Strategy Rebalances | Model only |
| `fact_strategy_return_daily.csv` | Calculated Analytical Output | Returns | Market Intelligence, Portfolio Analytics, Risk Intelligence, Predictive Analytics, Strategy & Backtesting (+ 3 hidden: Series Detail, Series tooltip, Stress tooltip) |
| `fact_strategy_target_weight.csv` | Calculated Analytical Output | Strategy Target Weights | Risk Intelligence |
| `fact_strategy_weight_month_end.csv` | Calculated Analytical Output | Strategy Month-End Weights | Portfolio Analytics, Risk Intelligence |
| `fact_var_backtest.csv` | Calculated Analytical Output | VaR Backtest | Predictive Analytics |
| `fact_volatility_forecast.csv` | Calculated Analytical Output | Volatility Forecasts | Predictive Analytics |

### Original SHA-256 and size

For published files, the copy here has exactly this hash.

| CSV file | Size | SHA-256 of the original | Published copy |
|---|--:|---|---|
| `audit_data_correction.csv` | 581 B | `a635fb8c6bcfc31dfac013bdf4330c342d0ad3ddb2cca97636ceb371ccc04cdf` | Identical |
| `audit_source_snapshot.csv` | 695 B | `7b2587698a1b050506e8a540c7286fd528844eb05c5c7e8bf094a2ece9041688` | Identical |
| `dim_analysis_window.csv` | 345 B | `a734a7154cdaa25a39fe92a0206269d549ca8efb1a83a81c16d78de5f8edcb13` | Identical |
| `dim_asset.csv` | 927 B | `dcb02b6defbebf7266be2757efde02f674db5533becd876afaee8d4be81a2bea` | Identical |
| `dim_date.csv` | 654 KB | `ba7cbdebcf5c74cc6c291fc946f4138c897b41e6fb0d78133c6bb570d140c7a4` | Identical |
| `dim_forecast_model.csv` | 91 B | `77f52a6a53ae77bb100b67340c0881dfca3d9a65e7e754c4f6d21dc2ee6acc97` | Identical |
| `dim_frontier_portfolio.csv` | 12 KB | `3e3f2faa2d8f9a3d8348c3afd6af0de5bb94a9f86f6883ab9013043151eb581e` | Identical |
| `dim_macro_series.csv` | 21 KB | `7b3a4e28f70abf3cded4f49002a287e4597b00c38889c0b259e06a9c648bb0ae` | Not published |
| `dim_portfolio.csv` | 157 B | `85545f467dbd479d4606b755bab894cd9e4e10afc5fd6c4f27e9fa3309601641` | Identical |
| `dim_strategy.csv` | 667 B | `4cfd5be92bc760632fe634c705ba85a48807a84c20ccfb453bbc5ef7168d97dd` | Identical |
| `dim_stress_period.csv` | 989 B | `47da3c91961e89e35cbc67694eb92c206c1dece3b2f8da3539292064c61e56d9` | Identical |
| `dq_check.csv` | 14 KB | `9973761183b155b62e4594eb9a3ac3b070b3d3d7831846c8495ee015ee44c119` | Identical |
| `dq_coverage.csv` | 2 KB | `7d1723d12e03f3398c679774b57686ce6c0a86526abfb40ee1498df285a628a3` | Identical |
| `dq_dividend_crosscheck.csv` | 43 KB | `8e782e245ab2246d9e3a8beb9d0adc1b226e66dcc0c504ed0d9da0e9c15dd6df` | Not published |
| `dq_missing.csv` | 3 KB | `544194eb4947b63198025b6dba431778a93b390d511f09258d084ad29d80f23a` | Identical |
| `fact_correlation_matrix.csv` | 14 KB | `128aa6d9a8a64017e535018a9a105c3b7ac2e5a39fd29904403dc7b908c523cf` | Identical |
| `fact_dividend.csv` | 37 KB | `4ea472a18c10cde954e4b9cc233ec334871b308292dbc7710bbcbf021934898d` | Not published |
| `fact_factor_daily.csv` | 368 KB | `658029653274fb5a9ec47eb851450e040bd17d5b92aad25390c3f71e45812bb3` | Not published |
| `fact_factor_monthly.csv` | 20 KB | `5572af25b951ca45141986249db067efc71d2d1e7b3cfe7d6dbc87d5a094640d` | Not published |
| `fact_factor_regression_coef.csv` | 25 KB | `71a406e2c889680c7abfdd65c0e14da7325f51f8e126966b7fafd765c6f6bf3b` | Identical |
| `fact_factor_regression_fit.csv` | 5 KB | `bd4273e9e4c44018fde30b66aedb2e7154cd441f9c2a87a2ee6f4f8010e64e16` | Identical |
| `fact_frontier_weight.csv` | 8 KB | `a17b4fc3488da3ac9b705bc4a90a7199812807595abb6216ab9baae3a5a7ff81` | Identical |
| `fact_macro_daily_pit.csv` | 6.8 MB | `13fe8f7cb758e6e1e4672b39300e058d766270cec2b147a0a60ff8e2b197fef1` | Not published |
| `fact_macro_monthly_pit.csv` | 330 KB | `ea465cba35f92e16a9d4c7db6a1ca884f244037ed19d0c4e6468026ff196fd19` | Not published |
| `fact_macro_observation.csv` | 4.0 MB | `302fe609eb3624a4805327aa1139d43a41fe7a9b4eba5254d11c5e2fdd8f1be4` | Not published |
| `fact_portfolio_return_daily.csv` | 255 KB | `3fee2877e78a4403e32341571512f298becccfa8e2f8e4648d2717cef4eb8759` | Not published |
| `fact_portfolio_weight.csv` | 254 B | `5962a0ac1fd28e9f1f7429397f402aa4f8a37a8f83c381a15570f5322eca3142` | Identical |
| `fact_price_daily.csv` | 3.8 MB | `e39a86b8f7fa436189777251047030f3cdac417ae307af6c2546e08a0599a26e` | Not published |
| `fact_return_daily.csv` | 2.7 MB | `eb293495ad09c66f2a2d710bc989f1531ea3c5866eff2b1926b63b0b7dabeab6` | Not published |
| `fact_return_monthly.csv` | 104 KB | `7c58959f42a9faeb2455643df05f25b6a64b383473d15da13ac024c30f1a61d4` | Not published |
| `fact_risk_contribution.csv` | 4 KB | `59c72bfb63df0e3310a90312930dd5e0adee3775e10585e02039d2c59435d113` | Identical |
| `fact_risk_free_daily.csv` | 200 KB | `7654044c3e08494c77f4e982b7942e83f4d8e792a5937d46e29ce1f64f033106` | Not published |
| `fact_strategy_rebalance.csv` | 143 KB | `914bf289082a7eb8a4d15b40fd53b306c9830584757530c18350a70f054289c5` | Identical |
| `fact_strategy_return_daily.csv` | 1.1 MB | `d8d5ea2ce53793f8fd08b9b1f130b77a4e639e8fba74963f20f4ad05f8f497b6` | Not published |
| `fact_strategy_target_weight.csv` | 337 KB | `14d60fda6033cfb231f05f9f1df68f66086175b235ae3511cabbe13719094795` | Identical |
| `fact_strategy_weight_month_end.csv` | 229 KB | `a91e866e1bcc6418a971caab995fbadd5e3d5179e23789f97aa7993b2e0dbc8e` | Not published |
| `fact_var_backtest.csv` | 2.2 MB | `d37827dac9b8a207b9b53c101a3dbc44ff7b5e2f20bf4e6943e896bd41d4407d` | Not published |
| `fact_volatility_forecast.csv` | 250 KB | `456775df59e2bf7442bbd931e7513924e06edea15dcaa3a64dd94d1f8f32ba56` | Identical |

## 2. Original raw data

Downloads exactly as received, stored in time-stamped snapshots. **None is published**: every provider restricts redistribution.
Each manifest lists every file with its SHA-256 (all re-checked on 2026-12-23).

| Dataset Name | Source | Format | Files | Rows | Columns | Date Range | Purpose | Publication Status | Download Link | Processing Code | Manifest |
|---|---|---|--:|--:|---|---|---|---|---|---|---|
| 22 macro series: latest values, first releases, series notes, snapshot `20261215T092607Z` (first attempt, not used) | FRED / ALFRED | JSON | 52 | 65,069 | See manifest | 2010-01-01 to 2026-11-30 | Macro and rate observations | Kept local | [Official source](https://fred.stlouisfed.org/) | [fred.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/fred.py) | [JSON](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/manifests/fred_20261215T092607Z.json) |
| 22 macro series: latest values, first releases, series notes, snapshot `20261215T094625Z` | FRED / ALFRED | JSON | 241 | 117,076 | See manifest | 2010-01-01 to 2026-11-30 | Macro and rate observations | Kept local | [Official source](https://fred.stlouisfed.org/) | [fred.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/fred.py) | [JSON](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/manifests/fred_20261215T094625Z.json) |
| Distribution history of 5 ETFs, snapshot `20261215T065519Z` | iShares (BlackRock) | CSV | 5 | 483 | See manifest | 2011-12 to 2026-11 | Independent dividend check | Kept local | [Official source](https://www.ishares.com/us) | [issuer.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/issuer.py) | [JSON](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/manifests/issuer_ishares_20261215T065519Z.json) |
| Fama-French 3 and 5 factors, momentum; daily and monthly, snapshot `20261215T064325Z` | Kenneth French | ZIP (CSV) | 6 | 71,721 | See manifest | to 2026-10-30 | Factor returns and risk-free rate | Kept local | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) | [french.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/french.py) | [JSON](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/manifests/ken_french_20261215T064325Z.json) |
| QQQ distribution history, snapshot `20261215T065908Z` | Nasdaq | CSV | 1 | 58 | See manifest | 2012-06-15 to 2026-09-21 | Independent dividend check | Kept local | [Official source](https://www.nasdaq.com/market-activity/etf/qqq/dividend-history) | [issuer.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/issuer.py) | [JSON](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/manifests/reference_nasdaq_20261215T065908Z.json) |
| 18 files: 9 price CSV, 9 metadata JSON, snapshot `20261215T064255Z` | Yahoo Finance | CSV, JSON | 18 | 33,930 | See manifest | 2011-12-01 to 2026-11-30 | Daily prices, dividends and splits of 9 ETFs | Kept local | [Official source](https://finance.yahoo.com/) | [yahoo.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/yahoo.py) | [JSON](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/manifests/yahoo_20261215T064255Z.json) |

## 3. Cleaned and transformed data

The same clean tables in two formats: typed Parquet (`data/staging/`) and CSV (`data/curated/`). Only calendar, fund and
quality tables are published; the others hold provider values.

| Dataset Name | Source | Format | Rows | Columns | Date Range | Purpose | Publication Status | Download Link | Processing Code |
|---|---|---|--:|--:|---|---|---|---|---|
| `dim_asset.csv` | Project configuration; Yahoo metadata | CSV | 9 | 9 | – | The nine ETFs: name, asset class, benchmark flag | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/curated/dim_asset.csv) | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `dim_date.csv` | NYSE calendar (exchange_calendars) | CSV | 5,448 | 13 | 2012-01-01 to 2026-11-30 | Calendar with NYSE trading-day flags | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/curated/dim_date.csv) | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `fact_dq_check.csv` | Checks on all sources | CSV | 80 | 7 | – | Results of all 80 data-quality checks | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/curated/fact_dq_check.csv) | [validate.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/validate.py) |
| `fact_dq_coverage.csv` | Checks on all sources | CSV | 33 | 6 | 2012-01-01 to 2026-11-30 | Date coverage per series | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/curated/fact_dq_coverage.csv) | [validate.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/validate.py) |
| `fact_dq_missing.csv` | Checks on all sources | CSV | 33 | 8 | – | Missing-value counts per series | **Published** | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/curated/fact_dq_missing.csv) | [validate.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/validate.py) |
| `dim_asset.parquet` | Project configuration; Yahoo metadata | PARQUET | 9 | 9 | – | The nine ETFs: name, asset class, benchmark flag | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/staging/dim_asset.parquet) | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `dim_date.parquet` | NYSE calendar (exchange_calendars) | PARQUET | 5,448 | 13 | 2012-01-01 to 2026-11-30 | Calendar with NYSE trading-day flags | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/staging/dim_date.parquet) | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `dq_check_results.parquet` | Checks on all sources | PARQUET | 80 | 7 | – | Results of all 80 data-quality checks | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/staging/dq_check_results.parquet) | [validate.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/validate.py) |
| `dq_coverage.parquet` | Checks on all sources | PARQUET | 33 | 6 | 2012-01-01 to 2026-11-30 | Date coverage per series | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/staging/dq_coverage.parquet) | [validate.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/validate.py) |
| `dq_missing.parquet` | Checks on all sources | PARQUET | 33 | 8 | – | Missing-value counts per series | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/staging/dq_missing.parquet) | [validate.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/validate.py) |
| `dim_macro_series.csv` | FRED / ALFRED | CSV | 22 | 18 | – | Names, units and notes of 22 macro series | Kept local | [Official source](https://fred.stlouisfed.org/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `fact_dividend.csv` | Yahoo Finance | CSV | 655 | 6 | 2012-02-01 to 2026-11-02 | ETF distributions with prior close | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `fact_dq_dividend_crosscheck.csv` | Yahoo Finance, iShares, Nasdaq | CSV | 537 | 8 | 2012-02-01 to 2026-11-02 | Yahoo dividends compared with iShares and Nasdaq | Kept local | [Yahoo](https://finance.yahoo.com/) · [iShares](https://www.ishares.com/us) · [Nasdaq](https://www.nasdaq.com/market-activity/etf/qqq/dividend-history); rebuild with the scripts | [validate.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/validate.py) |
| `fact_factor_daily.csv` | Kenneth French | CSV | 3,729 | 10 | 2012-01-03 to 2026-10-30 | Daily Fama-French factors, momentum and risk-free rate | Kept local | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `fact_factor_monthly.csv` | Kenneth French | CSV | 178 | 11 | 2012-01-31 to 2026-10-31 | Monthly Fama-French factors, momentum and risk-free rate | Kept local | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `fact_macro_observation.csv` | FRED / ALFRED | CSV | 59,966 | 8 | 2010-01-01 to 2026-11-30 | All macro observations with first release and latest value | Kept local | [Official source](https://fred.stlouisfed.org/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `fact_price_daily.csv` | Yahoo Finance | CSV | 33,741 | 14 | 2012-01-03 to 2026-11-30 | Daily open, high, low, close, adjusted close, volume | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `fact_return_daily.csv` | Yahoo Finance | CSV | 33,741 | 6 | 2012-01-03 to 2026-11-30 | Daily price and total returns per ETF | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `fact_return_monthly.csv` | Yahoo Finance | CSV | 1,611 | 6 | 2012-01-31 to 2026-11-30 | Monthly returns per ETF | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `dividends.parquet` | Yahoo Finance | PARQUET | 655 | 6 | 2012-02-01 to 2026-11-02 | ETF distributions with prior close | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `dq_dividend_crosscheck.parquet` | Yahoo Finance, iShares, Nasdaq | PARQUET | 537 | 8 | 2012-02-01 to 2026-11-02 | Yahoo dividends compared with iShares and Nasdaq | Kept local | [Yahoo](https://finance.yahoo.com/) · [iShares](https://www.ishares.com/us) · [Nasdaq](https://www.nasdaq.com/market-activity/etf/qqq/dividend-history); rebuild with the scripts | [validate.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/validate.py) |
| `factors_daily.parquet` | Kenneth French | PARQUET | 3,729 | 10 | 2012-01-03 to 2026-10-30 | Daily Fama-French factors, momentum and risk-free rate | Kept local | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `factors_monthly.parquet` | Kenneth French | PARQUET | 178 | 11 | 2012-01-31 to 2026-10-31 | Monthly Fama-French factors, momentum and risk-free rate | Kept local | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `macro_observations.parquet` | FRED / ALFRED | PARQUET | 59,966 | 8 | 2010-01-01 to 2026-11-30 | All macro observations with first release and latest value | Kept local | [Official source](https://fred.stlouisfed.org/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `macro_series.parquet` | FRED / ALFRED | PARQUET | 22 | 18 | – | Names, units and notes of 22 macro series | Kept local | [Official source](https://fred.stlouisfed.org/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `prices_daily.parquet` | Yahoo Finance | PARQUET | 33,741 | 14 | 2012-01-03 to 2026-11-30 | Daily open, high, low, close, adjusted close, volume | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `returns_daily.parquet` | Yahoo Finance | PARQUET | 33,741 | 6 | 2012-01-03 to 2026-11-30 | Daily price and total returns per ETF | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |
| `returns_monthly.parquet` | Yahoo Finance | PARQUET | 1,611 | 6 | 2012-01-31 to 2026-11-30 | Monthly returns per ETF | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [build.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/data/build.py) |

## 4. Calculated analytical outputs

Results calculated in Python and stored as Parquet. Where a result had no CSV version, a **CSV conversion** was added in a `csv/`
subfolder. A conversion changes only the file format: every value was read back and is equal to the Parquet value.
The other tables already exist as CSV in section 1.

| Dataset Name | Source | Format | Rows | Columns | Date Range | Purpose | Publication Status | Download Link | Processing Code |
|---|---|---|--:|--:|---|---|---|---|---|
| `correlation_matrix.parquet` | Calculated from Yahoo Finance | PARQUET | 486 | 4 | Periods within 2012-01-03 to 2026-11-30 | Pairwise ETF correlations for six periods | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/correlation_matrix.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `dim_portfolio.parquet` | Project configuration | PARQUET | 2 | 5 | – | The two reference portfolios | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/dim_portfolio.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `drawdown_episode.csv` | Calculated from Yahoo Finance | CSV | 66 | 6 | Periods within 2012-01-03 to 2026-11-30 | Deepest drawdown per series and period, with dates | **Published** (CSV conversion) | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/csv/drawdown_episode.csv) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `drawdown_episode.parquet` | Calculated from Yahoo Finance | PARQUET | 66 | 6 | Periods within 2012-01-03 to 2026-11-30 | Deepest drawdown per series and period, with dates | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/drawdown_episode.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `factor_regression_coef.parquet` | Calculated from Yahoo Finance; Kenneth French | PARQUET | 252 | 8 | Periods within 2012-01-03 to 2026-10-31 | Factor regression coefficients with Newey-West errors | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/factor_regression_coef.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `factor_regression_fit.parquet` | Calculated from Yahoo Finance; Kenneth French | PARQUET | 36 | 11 | Periods within 2012-01-03 to 2026-10-31 | Factor regression fit: R-squared, alpha, observations | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/factor_regression_fit.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `metric_reference.csv` | Calculated from Yahoo Finance; FRED | CSV | 1,242 | 5 | Periods within 2012-01-03 to 2026-11-30 | 19 return and risk metrics per series and period, used to validate DAX | **Published** (CSV conversion) | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/csv/metric_reference.csv) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `metric_reference.parquet` | Calculated from Yahoo Finance; FRED | PARQUET | 1,242 | 5 | Periods within 2012-01-03 to 2026-11-30 | 19 return and risk metrics per series and period, used to validate DAX | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/metric_reference.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `portfolio_weight.parquet` | Project configuration | PARQUET | 11 | 3 | – | Fixed weights of the two reference portfolios | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/portfolio_weight.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `risk_contribution.parquet` | Calculated from Yahoo Finance | PARQUET | 33 | 8 | Periods within 2012-01-03 to 2026-11-30 | Share of portfolio risk per ETF | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/risk_contribution.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `validation_window.parquet` | Project configuration | PARQUET | 6 | 5 | 2012-01-03 to 2026-11-30 | Six fixed analysis periods | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/analytics/validation_window.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `dim_strategy.parquet` | Project configuration | PARQUET | 6 | 12 | – | The six rule-based strategies and their settings | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/backtest/dim_strategy.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `strategy_metric.csv` | Calculated from Yahoo Finance; FRED | CSV | 136 | 4 | 2015-01-05 to 2026-11-30 | Backtest metrics per strategy and period | **Published** (CSV conversion) | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/backtest/csv/strategy_metric.csv) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `strategy_metric.parquet` | Calculated from Yahoo Finance; FRED | PARQUET | 136 | 4 | 2015-01-05 to 2026-11-30 | Backtest metrics per strategy and period | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/backtest/strategy_metric.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `strategy_rebalance.parquet` | Calculated from Yahoo Finance; FRED | PARQUET | 858 | 15 | 2014-12-31 to 2026-11-02 | Every rebalance: dates, turnover, cost, optimizer status | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/backtest/strategy_rebalance.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `strategy_stress_result.csv` | Calculated from Yahoo Finance | CSV | 56 | 5 | 2015-07-20 to 2026-11-20 | Strategy return and drawdown in each stress episode | **Published** (CSV conversion) | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/backtest/csv/strategy_stress_result.csv) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `strategy_stress_result.parquet` | Calculated from Yahoo Finance | PARQUET | 56 | 5 | 2015-07-20 to 2026-11-20 | Strategy return and drawdown in each stress episode | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/backtest/strategy_stress_result.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `strategy_target_weight.parquet` | Calculated from Yahoo Finance; FRED | PARQUET | 7,722 | 5 | 2014-12-31 to 2026-10-30 | Target weights chosen at each rebalance | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/backtest/strategy_target_weight.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `stress_period.parquet` | Calculated from Yahoo Finance | PARQUET | 8 | 8 | 2015-07-20 to 2026-11-20 | Eight stress episodes with dates and depth | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/backtest/stress_period.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `dim_forecast_model.parquet` | Project configuration | PARQUET | 2 | 3 | – | The two volatility models | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/predictive/dim_forecast_model.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |
| `forecast_summary.csv` | Calculated from Yahoo Finance | CSV | 22 | 6 | 2015-01-02 to 2026-11-11 | Forecast errors (MAE, RMSE, bias) per series and model | **Published** (CSV conversion) | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/predictive/csv/forecast_summary.csv) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |
| `forecast_summary.parquet` | Calculated from Yahoo Finance | PARQUET | 22 | 6 | 2015-01-02 to 2026-11-11 | Forecast errors (MAE, RMSE, bias) per series and model | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/predictive/forecast_summary.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |
| `frontier_portfolio.parquet` | Calculated from Yahoo Finance; FRED | PARQUET | 84 | 10 | Periods within 2015-01-02 to 2026-11-30 | Efficient-frontier points: return, volatility, Sharpe ratio | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/predictive/frontier_portfolio.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |
| `frontier_weight.parquet` | Calculated from Yahoo Finance; FRED | PARQUET | 486 | 3 | Periods within 2015-01-02 to 2026-11-30 | ETF weights of every frontier portfolio | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/predictive/frontier_weight.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |
| `var_summary.csv` | Calculated from Yahoo Finance | CSV | 22 | 7 | 2015-01-05 to 2026-11-30 | VaR breach rates and Kupiec tests per series | **Published** (CSV conversion) | [Open CSV](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/predictive/csv/var_summary.csv) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |
| `var_summary.parquet` | Calculated from Yahoo Finance | PARQUET | 22 | 7 | 2015-01-05 to 2026-11-30 | VaR breach rates and Kupiec tests per series | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/predictive/var_summary.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |
| `volatility_forecast.parquet` | Calculated from Yahoo Finance | PARQUET | 3,124 | 7 | 2015-01-02 to 2026-11-11 | 21-day volatility forecasts and outcomes | **Published** | [Open PARQUET](https://github.com/ruchirajayamaha/quantfin-360/blob/main/data/predictive/volatility_forecast.parquet) | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |
| `portfolio_return_daily.parquet` | Calculated from Yahoo Finance | PARQUET | 7,498 | 3 | 2012-01-03 to 2026-11-30 | Daily returns of the two reference portfolios | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `rolling_reference.parquet` | Calculated from Yahoo Finance | PARQUET | 41,239 | 11 | 2012-01-03 to 2026-11-30 | Daily rolling risk metrics, cumulative return and drawdown | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/analytics/compute.py) |
| `strategy_return_daily.parquet` | Calculated from Yahoo Finance; FRED | PARQUET | 17,964 | 6 | 2015-01-05 to 2026-11-30 | Daily gross and net returns of six strategies | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `strategy_weight_month_end.parquet` | Calculated from Yahoo Finance; FRED | PARQUET | 7,722 | 4 | 2015-01-30 to 2026-11-30 | Actual weights at each month end | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/backtest/compute.py) |
| `var_backtest.parquet` | Calculated from Yahoo Finance | PARQUET | 32,934 | 6 | 2015-01-05 to 2026-11-30 | Daily value-at-risk limits and breaches | Kept local | [Official source](https://finance.yahoo.com/); rebuild with the scripts | [compute.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/src/quantfin/predictive/compute.py) |

In `metric_reference`, 11 values of 99% expected shortfall equal the worst single day of a series, because the COVID period has only 23 sessions.

## 5. Restricted source data

Files that are not published, with the exact reason. Row counts, date ranges, columns and hashes stay public.

| File | Folder | Reason | Official source |
|---|---|---|---|
| `dim_macro_series.csv` | `data/powerbi/` | Contains FRED's series notes word for word, including notes for series under third-party copyright (VIXCLS, BAA10Y). FRED's terms do not allow stored FRED content to be passed to third parties. | [Official source](https://fred.stlouisfed.org/) |
| `dq_dividend_crosscheck.csv` | `data/powerbi/` | Contains the distribution amounts of Yahoo, iShares and Nasdaq side by side. Yahoo and Nasdaq do not allow redistribution; permission from iShares (BlackRock) is not confirmed. | [Yahoo](https://finance.yahoo.com/) · [iShares](https://www.ishares.com/us) · [Nasdaq](https://www.nasdaq.com/market-activity/etf/qqq/dividend-history) |
| `fact_dividend.csv` | `data/powerbi/` | Yahoo Finance dividend and price values. Yahoo does not allow redistribution. | [Official source](https://finance.yahoo.com/) |
| `fact_factor_daily.csv` | `data/powerbi/` | Kenneth French data in cleaned form. The library does not allow redistribution in any form. | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| `fact_factor_monthly.csv` | `data/powerbi/` | Kenneth French data in cleaned form. The library does not allow redistribution in any form. | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| `fact_macro_daily_pit.csv` | `data/powerbi/` | FRED values, including Cboe VIX (VIXCLS) and Moody's-based BAA10Y, which are under third-party copyright. FRED's terms do not allow stored content to be passed to third parties. | [Official source](https://fred.stlouisfed.org/) |
| `fact_macro_monthly_pit.csv` | `data/powerbi/` | FRED values, including Cboe VIX (VIXCLS) and Moody's-based BAA10Y, which are under third-party copyright. FRED's terms do not allow stored content to be passed to third parties. | [Official source](https://fred.stlouisfed.org/) |
| `fact_macro_observation.csv` | `data/powerbi/` | FRED values, including Cboe VIX (VIXCLS) and Moody's-based BAA10Y, which are under third-party copyright. FRED's terms do not allow stored content to be passed to third parties. | [Official source](https://fred.stlouisfed.org/) |
| `fact_portfolio_return_daily.csv` | `data/powerbi/` | Reversible: together with the published 60/40 rule or turnover it gives back SPY and IEF returns (see reconstruction tests). | [Official source](https://finance.yahoo.com/) |
| `fact_price_daily.csv` | `data/powerbi/` | Yahoo Finance prices. Yahoo does not allow redistribution. | [Official source](https://finance.yahoo.com/) |
| `fact_return_daily.csv` | `data/powerbi/` | Equivalent to Yahoo's prices: compounding the returns restores the price path. It also holds Yahoo's own adjusted-close return. | [Official source](https://finance.yahoo.com/) |
| `fact_return_monthly.csv` | `data/powerbi/` | Equivalent to Yahoo's month-end prices: compounding the returns restores the price path. | [Official source](https://finance.yahoo.com/) |
| `fact_risk_free_daily.csv` | `data/powerbi/` | FRED values (DTB3) next to the Kenneth French risk-free rate; neither may be redistributed under the current terms. | [FRED](https://fred.stlouisfed.org/series/DTB3) · [French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| `fact_strategy_return_daily.csv` | `data/powerbi/` | Reversible: with the published rules and turnover it gives back SPY and IEF returns exactly (see reconstruction tests). | [Official source](https://finance.yahoo.com/) |
| `fact_strategy_weight_month_end.csv` | `data/powerbi/` | Reversible: the drift of the equal-weight strategy gives back the relative return of every ETF exactly (see reconstruction tests). | [Official source](https://finance.yahoo.com/) |
| `fact_var_backtest.csv` | `data/powerbi/` | Each limit is an interpolation between two actual ETF daily returns, so the file largely repeats provider-derived returns (see reconstruction tests). | [Official source](https://finance.yahoo.com/) |
| `portfolio_return_daily.parquet` | `data/analytics/` | Reversible: together with the published 60/40 rule or turnover it gives back SPY and IEF returns (see reconstruction tests). | [Official source](https://finance.yahoo.com/) |
| `rolling_reference.parquet` | `data/analytics/` | Contains the daily cumulative return of every ETF, which is equivalent to Yahoo's price path. | [Official source](https://finance.yahoo.com/) |
| `strategy_return_daily.parquet` | `data/backtest/` | Reversible: with the published rules and turnover it gives back SPY and IEF returns exactly (see reconstruction tests). | [Official source](https://finance.yahoo.com/) |
| `strategy_weight_month_end.parquet` | `data/backtest/` | Reversible: the drift of the equal-weight strategy gives back the relative return of every ETF exactly (see reconstruction tests). | [Official source](https://finance.yahoo.com/) |
| `dim_macro_series.csv` | `data/curated/` | Contains FRED's series notes word for word, including notes for series under third-party copyright (VIXCLS, BAA10Y). FRED's terms do not allow stored FRED content to be passed to third parties. | [Official source](https://fred.stlouisfed.org/) |
| `fact_dividend.csv` | `data/curated/` | Yahoo Finance dividend and price values. Yahoo does not allow redistribution. | [Official source](https://finance.yahoo.com/) |
| `fact_dq_dividend_crosscheck.csv` | `data/curated/` | Contains the distribution amounts of Yahoo, iShares and Nasdaq side by side. Yahoo and Nasdaq do not allow redistribution; permission from iShares (BlackRock) is not confirmed. | [Yahoo](https://finance.yahoo.com/) · [iShares](https://www.ishares.com/us) · [Nasdaq](https://www.nasdaq.com/market-activity/etf/qqq/dividend-history) |
| `fact_factor_daily.csv` | `data/curated/` | Kenneth French data in cleaned form. The library does not allow redistribution in any form. | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| `fact_factor_monthly.csv` | `data/curated/` | Kenneth French data in cleaned form. The library does not allow redistribution in any form. | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| `fact_macro_observation.csv` | `data/curated/` | FRED values, including Cboe VIX (VIXCLS) and Moody's-based BAA10Y, which are under third-party copyright. FRED's terms do not allow stored content to be passed to third parties. | [Official source](https://fred.stlouisfed.org/) |
| `fact_price_daily.csv` | `data/curated/` | Yahoo Finance prices. Yahoo does not allow redistribution. | [Official source](https://finance.yahoo.com/) |
| `fact_return_daily.csv` | `data/curated/` | Equivalent to Yahoo's prices: compounding the returns restores the price path. It also holds Yahoo's own adjusted-close return. | [Official source](https://finance.yahoo.com/) |
| `fact_return_monthly.csv` | `data/curated/` | Equivalent to Yahoo's month-end prices: compounding the returns restores the price path. | [Official source](https://finance.yahoo.com/) |
| `var_backtest.parquet` | `data/predictive/` | Each limit is an interpolation between two actual ETF daily returns, so the file largely repeats provider-derived returns (see reconstruction tests). | [Official source](https://finance.yahoo.com/) |
| `dividends.parquet` | `data/staging/` | Yahoo Finance dividend and price values. Yahoo does not allow redistribution. | [Official source](https://finance.yahoo.com/) |
| `dq_dividend_crosscheck.parquet` | `data/staging/` | Contains the distribution amounts of Yahoo, iShares and Nasdaq side by side. Yahoo and Nasdaq do not allow redistribution; permission from iShares (BlackRock) is not confirmed. | [Yahoo](https://finance.yahoo.com/) · [iShares](https://www.ishares.com/us) · [Nasdaq](https://www.nasdaq.com/market-activity/etf/qqq/dividend-history) |
| `factors_daily.parquet` | `data/staging/` | Kenneth French data in cleaned form. The library does not allow redistribution in any form. | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| `factors_monthly.parquet` | `data/staging/` | Kenneth French data in cleaned form. The library does not allow redistribution in any form. | [Official source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| `macro_observations.parquet` | `data/staging/` | FRED values, including Cboe VIX (VIXCLS) and Moody's-based BAA10Y, which are under third-party copyright. FRED's terms do not allow stored content to be passed to third parties. | [Official source](https://fred.stlouisfed.org/) |
| `macro_series.parquet` | `data/staging/` | Contains FRED's series notes word for word, including notes for series under third-party copyright (VIXCLS, BAA10Y). FRED's terms do not allow stored FRED content to be passed to third parties. | [Official source](https://fred.stlouisfed.org/) |
| `prices_daily.parquet` | `data/staging/` | Yahoo Finance prices. Yahoo does not allow redistribution. | [Official source](https://finance.yahoo.com/) |
| `returns_daily.parquet` | `data/staging/` | Equivalent to Yahoo's prices: compounding the returns restores the price path. It also holds Yahoo's own adjusted-close return. | [Official source](https://finance.yahoo.com/) |
| `returns_monthly.parquet` | `data/staging/` | Equivalent to Yahoo's month-end prices: compounding the returns restores the price path. | [Official source](https://finance.yahoo.com/) |
| All raw snapshots | `data/raw/` | Original provider downloads; see [section 2](#2-original-raw-data) | See section 2 |

## 6. Warehouse and archive

| File | Format | Size | Publication status | Reason |
|---|---|--:|---|---|
| `data/warehouse/quantfin.duckdb` | DuckDB | 48.0 MB | Kept local | Contains all restricted tables. Rebuild it with [run_stage03.py](https://github.com/ruchirajayamaha/quantfin-360/blob/main/scripts/run_stage03.py) |
| `data/backtest_archive/` | Parquet | – | Kept local | Results of an earlier backtest version, replaced by the current one and not used in the dashboard |

## 7. How to rebuild the local files

Each command downloads or calculates the files with the original project code. You need a free FRED API key in `.env`,
and each provider's terms apply to you directly.

| Files | Command |
|---|---|
| Raw Yahoo, French and FRED data | `python scripts/run_stage02.py download --sources yahoo ken_french fred` |
| iShares and Nasdaq distribution histories | Read from the public pages in a browser (links in section 2); no automatic download |
| Cleaned tables | `python scripts/run_stage02.py build`, then `validate` |
| Warehouse and Power BI CSV files | `python scripts/run_stage03.py all` |
| Analytics, backtest, forecasts | `python scripts/run_stage04.py all`, `run_stage05.py all`, `run_stage06.py all` |

A new download can differ slightly from the original snapshot, because Yahoo revises adjusted prices and FRED revises observations.
The manifests show which version this project used. Full steps: [README](../../README.md#reproducing-the-project).
