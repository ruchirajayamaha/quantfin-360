-- description: Every series, asset, window and date of the predictive layer exists in the core, analytics and backtest layers
-- severity: error
-- requires: predictive
WITH keys AS (SELECT asset_key AS k FROM core.dim_asset UNION ALL SELECT 100 + portfolio_key FROM analytics.dim_portfolio)
SELECT 'series' AS issue, CAST(series_key AS VARCHAR) AS detail FROM predictive.volatility_forecast WHERE series_key NOT IN (SELECT k FROM keys)
UNION ALL SELECT 'series', CAST(series_key AS VARCHAR) FROM predictive.var_backtest WHERE series_key NOT IN (SELECT k FROM keys)
UNION ALL SELECT 'asset', CAST(asset_key AS VARCHAR) FROM predictive.frontier_weight WHERE asset_key NOT IN (SELECT asset_key FROM core.dim_asset)
UNION ALL SELECT 'window', window_code FROM predictive.frontier_portfolio WHERE window_code NOT IN (SELECT window_code FROM analytics.analysis_window)
UNION ALL SELECT 'strategy', point_name FROM predictive.frontier_portfolio
WHERE point_type = 'Strategy' AND point_name NOT IN (SELECT strategy_name FROM backtest.dim_strategy)
UNION ALL SELECT 'date', CAST(date AS VARCHAR) FROM predictive.var_backtest
WHERE date NOT IN (SELECT date FROM core.dim_date WHERE is_trading_day)