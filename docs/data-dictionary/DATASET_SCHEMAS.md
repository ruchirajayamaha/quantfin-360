# Dataset schemas

Columns of every dataset, published or kept local. Types of the Power BI files come from
[powerbi_export_contract.yaml](../../config/powerbi_export_contract.yaml). Meaning of the columns:
[DATA_DICTIONARY.md](DATA_DICTIONARY.md) and [WAREHOUSE_DICTIONARY.md](WAREHOUSE_DICTIONARY.md). File list: [DATA_CATALOGUE.md](DATA_CATALOGUE.md).

## Power BI input tables

| File | Published | Columns (type) |
|---|---|---|
| `audit_data_correction.csv` | Yes | `correction_id` (VARCHAR), `ticker` (VARCHAR), `date` (DATE), `field` (VARCHAR), `vendor_value` (DOUBLE), `corrected_value` (DOUBLE), `evidence_source` (VARCHAR), `evidence_url` (VARCHAR), `evidence_snapshot` (VARCHAR), `verified_on` (DATE) |
| `audit_source_snapshot.csv` | Yes | `source` (VARCHAR), `snapshot_id` (VARCHAR), `completed_at` (VARCHAR), `file_count` (INTEGER), `total_bytes` (BIGINT), `is_pinned` (BOOLEAN), `raw_dir` (VARCHAR) |
| `dim_analysis_window.csv` | Yes | `window_code` (VARCHAR), `start_date` (DATE), `end_date` (DATE), `label` (VARCHAR), `n_sessions` (INTEGER) |
| `dim_asset.csv` | Yes | `asset_key` (SMALLINT), `ticker` (VARCHAR), `asset_name` (VARCHAR), `asset_class` (VARCHAR), `sub_class` (VARCHAR), `is_benchmark` (BOOLEAN), `exchange` (VARCHAR), `currency` (VARCHAR), `first_trade_date` (DATE), `sort_order` (SMALLINT) |
| `dim_date.csv` | Yes | `date` (DATE), `date_key` (INTEGER), `year` (SMALLINT), `quarter` (TINYINT), `month` (TINYINT), `month_name` (VARCHAR), `year_month` (VARCHAR), `year_quarter` (VARCHAR), `month_start_date` (DATE), `month_end_date` (DATE), `iso_week` (TINYINT), `day_of_week` (TINYINT), `day_name` (VARCHAR), `is_trading_day` (BOOLEAN), `trading_day_index` (INTEGER), `previous_trading_date` (DATE), `is_month_end_trading_day` (BOOLEAN), `is_reporting_period` (BOOLEAN), `period_label` (VARCHAR) |
| `dim_forecast_model.csv` | Yes | `model_code` (VARCHAR), `model_name` (VARCHAR), `sort_order` (SMALLINT) |
| `dim_frontier_portfolio.csv` | Yes | `point_key` (SMALLINT), `window_code` (VARCHAR), `window_label` (VARCHAR), `basis` (VARCHAR), `point_type` (VARCHAR), `point_name` (VARCHAR), `point_order` (SMALLINT), `expected_return` (DOUBLE), `volatility` (DOUBLE), `sharpe_ratio` (DOUBLE) |
| `dim_macro_series.csv` | No | `macro_series_key` (SMALLINT), `series_id` (VARCHAR), `title` (VARCHAR), `series_group` (VARCHAR), `frequency` (VARCHAR), `frequency_code` (VARCHAR), `units` (VARCHAR), `seasonal_adjustment` (VARCHAR), `availability_rule` (VARCHAR), `typical_publication_lag_days` (DOUBLE), `is_ex_post` (BOOLEAN), `uses_vintage` (BOOLEAN), `missing_values_reported` (INTEGER), `why_included` (VARCHAR), `fred_last_updated` (VARCHAR), `source_url` (VARCHAR), `notes` (VARCHAR) |
| `dim_portfolio.csv` | Yes | `portfolio_key` (SMALLINT), `portfolio_code` (VARCHAR), `portfolio_name` (VARCHAR), `portfolio_type` (VARCHAR), `rebalancing` (VARCHAR) |
| `dim_strategy.csv` | Yes | `strategy_key` (SMALLINT), `strategy_code` (VARCHAR), `strategy_name` (VARCHAR), `family` (VARCHAR), `method` (VARCHAR), `rebalancing` (VARCHAR), `estimation_window_months` (SMALLINT), `execution_lag_sessions` (SMALLINT), `transaction_cost_bps` (DOUBLE), `max_weight` (DOUBLE), `covariance` (VARCHAR), `expected_returns` (VARCHAR) |
| `dim_stress_period.csv` | Yes | `stress_code` (VARCHAR), `stress_type` (VARCHAR), `label` (VARCHAR), `series` (VARCHAR), `peak_date` (DATE), `trough_date` (DATE), `recovery_date` (DATE), `depth` (DOUBLE) |
| `dq_check.csv` | Yes | `dataset` (VARCHAR), `check_id` (VARCHAR), `description` (VARCHAR), `status` (VARCHAR), `metric` (VARCHAR), `detail` (VARCHAR), `run_at_utc` (VARCHAR) |
| `dq_coverage.csv` | Yes | `dataset` (VARCHAR), `item` (VARCHAR), `frequency` (VARCHAR), `first_date` (DATE), `last_date` (DATE), `row_count` (BIGINT) |
| `dq_dividend_crosscheck.csv` | No | `reference` (VARCHAR), `ticker` (VARCHAR), `ex_date` (DATE), `dividend_per_share` (DOUBLE), `total_distribution` (DOUBLE), `abs_difference` (DOUBLE), `status` (VARCHAR), `corrected` (BOOLEAN) |
| `dq_missing.csv` | Yes | `dataset` (VARCHAR), `item` (VARCHAR), `expected` (DOUBLE), `present` (BIGINT), `missing_in_coverage` (BIGINT), `not_yet_published` (DOUBLE), `null_values` (BIGINT), `treatment` (VARCHAR) |
| `fact_correlation_matrix.csv` | Yes | `window_code` (VARCHAR), `asset_key_1` (SMALLINT), `asset_key_2` (SMALLINT), `correlation` (DOUBLE) |
| `fact_dividend.csv` | No | `ex_date` (DATE), `asset_key` (SMALLINT), `dividend_per_share` (DOUBLE), `dividend_source` (VARCHAR), `prior_close` (DOUBLE), `dividend_yield_on_ex` (DOUBLE) |
| `fact_factor_daily.csv` | No | `date` (DATE), `mkt_rf` (DOUBLE), `smb` (DOUBLE), `hml` (DOUBLE), `rmw` (DOUBLE), `cma` (DOUBLE), `mom` (DOUBLE), `rf` (DOUBLE), `smb_ff3` (DOUBLE), `hml_ff3` (DOUBLE) |
| `fact_factor_monthly.csv` | No | `month_end_date` (DATE), `year_month` (VARCHAR), `mkt_rf` (DOUBLE), `smb` (DOUBLE), `hml` (DOUBLE), `rmw` (DOUBLE), `cma` (DOUBLE), `mom` (DOUBLE), `rf` (DOUBLE), `smb_ff3` (DOUBLE), `hml_ff3` (DOUBLE) |
| `fact_factor_regression_coef.csv` | Yes | `asset_key` (SMALLINT), `frequency` (VARCHAR), `window_code` (VARCHAR), `term` (VARCHAR), `coefficient` (DOUBLE), `std_error` (DOUBLE), `t_stat` (DOUBLE), `p_value` (DOUBLE) |
| `fact_factor_regression_fit.csv` | Yes | `asset_key` (SMALLINT), `frequency` (VARCHAR), `window_code` (VARCHAR), `start_date` (DATE), `end_date` (DATE), `n_obs` (INTEGER), `r_squared` (DOUBLE), `adj_r_squared` (DOUBLE), `alpha_annualized` (DOUBLE), `alpha_t_stat` (DOUBLE), `nw_lags` (INTEGER) |
| `fact_frontier_weight.csv` | Yes | `point_key` (SMALLINT), `asset_key` (SMALLINT), `weight` (DOUBLE) |
| `fact_macro_daily_pit.csv` | No | `date` (DATE), `macro_series_key` (SMALLINT), `observation_date` (DATE), `period_end` (DATE), `available_date` (DATE), `value_pit` (DOUBLE), `value_vintage` (VARCHAR), `value_latest` (DOUBLE), `availability_basis` (VARCHAR), `days_since_observation` (INTEGER) |
| `fact_macro_monthly_pit.csv` | No | `date` (DATE), `macro_series_key` (SMALLINT), `observation_date` (DATE), `period_end` (DATE), `available_date` (DATE), `value_pit` (DOUBLE), `value_vintage` (VARCHAR), `value_latest` (DOUBLE), `availability_basis` (VARCHAR), `days_since_observation` (INTEGER) |
| `fact_macro_observation.csv` | No | `macro_series_key` (SMALLINT), `observation_date` (DATE), `period_end` (DATE), `value_latest` (DOUBLE), `first_release_value` (DOUBLE), `first_release_date` (DATE), `available_date` (DATE), `availability_basis` (VARCHAR) |
| `fact_portfolio_return_daily.csv` | No | `date` (DATE), `portfolio_key` (SMALLINT), `portfolio_return` (DOUBLE) |
| `fact_portfolio_weight.csv` | Yes | `portfolio_key` (SMALLINT), `asset_key` (SMALLINT), `weight` (DOUBLE) |
| `fact_price_daily.csv` | No | `date` (DATE), `asset_key` (SMALLINT), `open` (DOUBLE), `high` (DOUBLE), `low` (DOUBLE), `close` (DOUBLE), `adj_close` (DOUBLE), `adj_factor` (DOUBLE), `volume` (BIGINT), `dividend` (DOUBLE), `dividend_vendor` (DOUBLE), `dividend_source` (VARCHAR), `split_ratio` (DOUBLE), `capital_gain` (DOUBLE) |
| `fact_return_daily.csv` | No | `date` (DATE), `asset_key` (SMALLINT), `price_return` (DOUBLE), `total_return` (DOUBLE), `total_return_vendor` (DOUBLE), `is_corrected` (BOOLEAN) |
| `fact_return_monthly.csv` | No | `month_end_date` (DATE), `asset_key` (SMALLINT), `year_month` (VARCHAR), `trading_days` (SMALLINT), `price_return` (DOUBLE), `total_return` (DOUBLE) |
| `fact_risk_contribution.csv` | Yes | `portfolio_key` (SMALLINT), `window_code` (VARCHAR), `asset_key` (SMALLINT), `weight` (DOUBLE), `marginal_contribution` (DOUBLE), `component_contribution` (DOUBLE), `pct_contribution` (DOUBLE), `portfolio_volatility` (DOUBLE) |
| `fact_risk_free_daily.csv` | No | `date` (DATE), `dtb3_percent` (DOUBLE), `dtb3_observation_date` (DATE), `rf_daily` (DOUBLE), `rf_daily_french` (DOUBLE) |
| `fact_strategy_rebalance.csv` | Yes | `strategy_key` (SMALLINT), `signal_date` (DATE), `execution_date` (DATE), `est_window_start` (DATE), `est_window_end` (DATE), `n_obs` (INTEGER), `turnover` (DOUBLE), `cost` (DOUBLE), `optimizer_success` (BOOLEAN), `optimizer_message` (VARCHAR), `fallback_used` (BOOLEAN), `cap_binding` (BOOLEAN), `lw_shrinkage` (DOUBLE), `bayes_stein_phi` (DOUBLE), `ex_ante_volatility` (DOUBLE) |
| `fact_strategy_return_daily.csv` | No | `date` (DATE), `strategy_key` (SMALLINT), `gross_return` (DOUBLE), `turnover` (DOUBLE), `cost` (DOUBLE), `net_return` (DOUBLE) |
| `fact_strategy_target_weight.csv` | Yes | `strategy_key` (SMALLINT), `signal_date` (DATE), `asset_key` (SMALLINT), `target_weight` (DOUBLE), `ex_ante_risk_contribution` (DOUBLE) |
| `fact_strategy_weight_month_end.csv` | No | `date` (DATE), `strategy_key` (SMALLINT), `asset_key` (SMALLINT), `weight` (DOUBLE) |
| `fact_var_backtest.csv` | No | `date` (DATE), `series_key` (SMALLINT), `var_95` (DOUBLE), `breach_95` (BOOLEAN), `var_99` (DOUBLE), `breach_99` (BOOLEAN) |
| `fact_volatility_forecast.csv` | Yes | `series_key` (SMALLINT), `model_code` (VARCHAR), `origin_date` (DATE), `target_start` (DATE), `target_end` (DATE), `forecast_volatility` (DOUBLE), `realised_volatility` (DOUBLE) |

## Cleaned tables and analytical outputs

| File | Published | Columns |
|---|---|---|
| `data/analytics/correlation_matrix.parquet` | Yes | `window_code`, `asset_key_1`, `asset_key_2`, `correlation` |
| `data/analytics/csv/drawdown_episode.csv` | Yes | `window_code`, `series_code`, `max_drawdown`, `peak_date`, `trough_date`, `recovery_date` |
| `data/analytics/csv/metric_reference.csv` | Yes | `window_code`, `series_code`, `series_type`, `metric`, `value` |
| `data/analytics/dim_portfolio.parquet` | Yes | `portfolio_key`, `portfolio_code`, `portfolio_name`, `portfolio_type`, `rebalancing` |
| `data/analytics/drawdown_episode.parquet` | Yes | `window_code`, `series_code`, `max_drawdown`, `peak_date`, `trough_date`, `recovery_date` |
| `data/analytics/factor_regression_coef.parquet` | Yes | `asset_key`, `frequency`, `window_code`, `term`, `coefficient`, `std_error`, `t_stat`, `p_value` |
| `data/analytics/factor_regression_fit.parquet` | Yes | `asset_key`, `frequency`, `window_code`, `start_date`, `end_date`, `n_obs`, `r_squared`, `adj_r_squared`, `alpha_annualized`, `alpha_t_stat`, `nw_lags` |
| `data/analytics/metric_reference.parquet` | Yes | `window_code`, `series_code`, `series_type`, `metric`, `value` |
| `data/analytics/portfolio_return_daily.parquet` | No | `date`, `portfolio_key`, `portfolio_return` |
| `data/analytics/portfolio_weight.parquet` | Yes | `portfolio_key`, `asset_key`, `weight` |
| `data/analytics/risk_contribution.parquet` | Yes | `portfolio_key`, `window_code`, `asset_key`, `weight`, `marginal_contribution`, `component_contribution`, `pct_contribution`, `portfolio_volatility` |
| `data/analytics/rolling_reference.parquet` | No | `date`, `series_code`, `series_type`, `rolling_vol_63`, `rolling_beta_63`, `rolling_corr_63`, `rolling_vol_252`, `rolling_beta_252`, `rolling_corr_252`, `cumulative_return`, `drawdown` |
| `data/analytics/validation_window.parquet` | Yes | `window_code`, `start_date`, `end_date`, `label`, `n_sessions` |
| `data/backtest/csv/strategy_metric.csv` | Yes | `window_code`, `series_code`, `metric`, `value` |
| `data/backtest/csv/strategy_stress_result.csv` | Yes | `stress_code`, `series_code`, `total_return`, `max_drawdown`, `n_sessions` |
| `data/backtest/dim_strategy.parquet` | Yes | `strategy_key`, `strategy_code`, `strategy_name`, `family`, `method`, `rebalancing`, `estimation_window_months`, `execution_lag_sessions`, `transaction_cost_bps`, `max_weight`, `covariance`, `expected_returns` |
| `data/backtest/strategy_metric.parquet` | Yes | `window_code`, `series_code`, `metric`, `value` |
| `data/backtest/strategy_rebalance.parquet` | Yes | `strategy_key`, `signal_date`, `execution_date`, `est_window_start`, `est_window_end`, `n_obs`, `turnover`, `cost`, `optimizer_success`, `optimizer_message`, `fallback_used`, `cap_binding`, `lw_shrinkage`, `bayes_stein_phi`, `ex_ante_volatility` |
| `data/backtest/strategy_return_daily.parquet` | No | `date`, `strategy_key`, `gross_return`, `turnover`, `cost`, `net_return` |
| `data/backtest/strategy_stress_result.parquet` | Yes | `stress_code`, `series_code`, `total_return`, `max_drawdown`, `n_sessions` |
| `data/backtest/strategy_target_weight.parquet` | Yes | `strategy_key`, `signal_date`, `asset_key`, `target_weight`, `ex_ante_risk_contribution` |
| `data/backtest/strategy_weight_month_end.parquet` | No | `date`, `strategy_key`, `asset_key`, `weight` |
| `data/backtest/stress_period.parquet` | Yes | `stress_code`, `stress_type`, `label`, `series`, `peak_date`, `trough_date`, `recovery_date`, `depth` |
| `data/curated/dim_asset.csv` | Yes | `asset_key`, `ticker`, `name`, `asset_class`, `sub_class`, `is_benchmark`, `exchange`, `currency`, `first_trade_date` |
| `data/curated/dim_date.csv` | Yes | `date`, `year`, `quarter`, `month`, `month_name`, `year_month`, `iso_week`, `day_of_week`, `day_name`, `is_trading_day`, `is_month_end_trading_day`, `is_reporting_period`, `period_label` |
| `data/curated/dim_macro_series.csv` | No | `series_id`, `title`, `group`, `frequency`, `frequency_short`, `units`, `seasonal_adjustment`, `fred_last_updated`, `observation_start_fred`, `observation_end_fred`, `availability_rule`, `typical_publication_lag_days`, `is_ex_post`, `uses_vintage`, `missing_values_reported`, `why_included`, `notes`, `source_url` |
| `data/curated/fact_dividend.csv` | No | `ticker`, `ex_date`, `dividend_per_share`, `dividend_source`, `prior_close`, `dividend_yield_on_ex` |
| `data/curated/fact_dq_check.csv` | Yes | `dataset`, `check_id`, `description`, `status`, `metric`, `detail`, `run_at_utc` |
| `data/curated/fact_dq_coverage.csv` | Yes | `dataset`, `item`, `frequency`, `first`, `last`, `rows` |
| `data/curated/fact_dq_dividend_crosscheck.csv` | No | `reference`, `ticker`, `ex_date`, `dividend_per_share`, `total_distribution`, `abs_difference`, `status`, `corrected` |
| `data/curated/fact_dq_missing.csv` | Yes | `dataset`, `item`, `expected`, `present`, `missing_in_coverage`, `not_yet_published`, `null_values`, `treatment` |
| `data/curated/fact_factor_daily.csv` | No | `date`, `mkt_rf`, `smb`, `hml`, `rmw`, `cma`, `mom`, `rf`, `smb_ff3`, `hml_ff3` |
| `data/curated/fact_factor_monthly.csv` | No | `year_month`, `month_end_date`, `mkt_rf`, `smb`, `hml`, `rmw`, `cma`, `mom`, `rf`, `smb_ff3`, `hml_ff3` |
| `data/curated/fact_macro_observation.csv` | No | `series_id`, `observation_date`, `period_end`, `value_latest`, `first_release_value`, `first_release_date`, `available_date`, `availability_basis` |
| `data/curated/fact_price_daily.csv` | No | `date`, `ticker`, `open`, `high`, `low`, `close`, `adj_close`, `volume`, `dividend`, `split_ratio`, `capital_gain`, `adj_factor`, `dividend_vendor`, `dividend_source` |
| `data/curated/fact_return_daily.csv` | No | `date`, `ticker`, `price_return`, `total_return`, `total_return_vendor`, `is_corrected` |
| `data/curated/fact_return_monthly.csv` | No | `ticker`, `year_month`, `month_end_date`, `trading_days`, `price_return`, `total_return` |
| `data/predictive/csv/forecast_summary.csv` | Yes | `series_key`, `model_code`, `n_forecasts`, `mae`, `rmse`, `bias` |
| `data/predictive/csv/var_summary.csv` | Yes | `series_key`, `confidence`, `n_days`, `breaches`, `breach_rate`, `kupiec_lr`, `kupiec_p_value` |
| `data/predictive/dim_forecast_model.parquet` | Yes | `model_code`, `model_name`, `sort_order` |
| `data/predictive/forecast_summary.parquet` | Yes | `series_key`, `model_code`, `n_forecasts`, `mae`, `rmse`, `bias` |
| `data/predictive/frontier_portfolio.parquet` | Yes | `point_key`, `window_code`, `window_label`, `basis`, `point_type`, `point_name`, `point_order`, `expected_return`, `volatility`, `sharpe_ratio` |
| `data/predictive/frontier_weight.parquet` | Yes | `point_key`, `asset_key`, `weight` |
| `data/predictive/var_backtest.parquet` | No | `date`, `series_key`, `var_95`, `breach_95`, `var_99`, `breach_99` |
| `data/predictive/var_summary.parquet` | Yes | `series_key`, `confidence`, `n_days`, `breaches`, `breach_rate`, `kupiec_lr`, `kupiec_p_value` |
| `data/predictive/volatility_forecast.parquet` | Yes | `series_key`, `model_code`, `origin_date`, `target_start`, `target_end`, `forecast_volatility`, `realised_volatility` |
| `data/staging/dim_asset.parquet` | Yes | `asset_key`, `ticker`, `name`, `asset_class`, `sub_class`, `is_benchmark`, `exchange`, `currency`, `first_trade_date` |
| `data/staging/dim_date.parquet` | Yes | `date`, `year`, `quarter`, `month`, `month_name`, `year_month`, `iso_week`, `day_of_week`, `day_name`, `is_trading_day`, `is_month_end_trading_day`, `is_reporting_period`, `period_label` |
| `data/staging/dividends.parquet` | No | `ticker`, `ex_date`, `dividend_per_share`, `dividend_source`, `prior_close`, `dividend_yield_on_ex` |
| `data/staging/dq_check_results.parquet` | Yes | `dataset`, `check_id`, `description`, `status`, `metric`, `detail`, `run_at_utc` |
| `data/staging/dq_coverage.parquet` | Yes | `dataset`, `item`, `frequency`, `first`, `last`, `rows` |
| `data/staging/dq_dividend_crosscheck.parquet` | No | `reference`, `ticker`, `ex_date`, `dividend_per_share`, `total_distribution`, `abs_difference`, `status`, `corrected` |
| `data/staging/dq_missing.parquet` | Yes | `dataset`, `item`, `expected`, `present`, `missing_in_coverage`, `not_yet_published`, `null_values`, `treatment` |
| `data/staging/factors_daily.parquet` | No | `date`, `mkt_rf`, `smb`, `hml`, `rmw`, `cma`, `mom`, `rf`, `smb_ff3`, `hml_ff3` |
| `data/staging/factors_monthly.parquet` | No | `year_month`, `month_end_date`, `mkt_rf`, `smb`, `hml`, `rmw`, `cma`, `mom`, `rf`, `smb_ff3`, `hml_ff3` |
| `data/staging/macro_observations.parquet` | No | `series_id`, `observation_date`, `period_end`, `value_latest`, `first_release_value`, `first_release_date`, `available_date`, `availability_basis` |
| `data/staging/macro_series.parquet` | No | `series_id`, `title`, `group`, `frequency`, `frequency_short`, `units`, `seasonal_adjustment`, `fred_last_updated`, `observation_start_fred`, `observation_end_fred`, `availability_rule`, `typical_publication_lag_days`, `is_ex_post`, `uses_vintage`, `missing_values_reported`, `why_included`, `notes`, `source_url` |
| `data/staging/prices_daily.parquet` | No | `date`, `ticker`, `open`, `high`, `low`, `close`, `adj_close`, `volume`, `dividend`, `split_ratio`, `capital_gain`, `adj_factor`, `dividend_vendor`, `dividend_source` |
| `data/staging/returns_daily.parquet` | No | `date`, `ticker`, `price_return`, `total_return`, `total_return_vendor`, `is_corrected` |
| `data/staging/returns_monthly.parquet` | No | `ticker`, `year_month`, `month_end_date`, `trading_days`, `price_return`, `total_return` |
