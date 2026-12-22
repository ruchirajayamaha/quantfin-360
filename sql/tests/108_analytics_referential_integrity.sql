-- description: Every analytics asset_key and date exists in the core dimensions (cross-schema foreign keys)
-- severity: error
-- requires: analytics
-- DuckDB cannot declare foreign keys across schemas; this test enforces them. Zero rows = pass.
SELECT 'portfolio_weight.asset_key' AS ref, CAST(asset_key AS VARCHAR) AS value FROM analytics.portfolio_weight ANTI JOIN core.dim_asset USING (asset_key)
UNION ALL SELECT 'portfolio_return_daily.date', CAST(date AS VARCHAR) FROM analytics.portfolio_return_daily ANTI JOIN core.dim_date USING (date)
UNION ALL SELECT 'analysis_window.start_date', CAST(start_date AS VARCHAR) FROM analytics.analysis_window w WHERE NOT EXISTS (SELECT 1 FROM core.dim_date d WHERE d.date = w.start_date AND d.is_trading_day)
UNION ALL SELECT 'analysis_window.end_date', CAST(end_date AS VARCHAR) FROM analytics.analysis_window w WHERE NOT EXISTS (SELECT 1 FROM core.dim_date d WHERE d.date = w.end_date AND d.is_trading_day)
UNION ALL SELECT 'rolling_reference.date', CAST(date AS VARCHAR) FROM analytics.rolling_reference ANTI JOIN core.dim_date USING (date)
UNION ALL SELECT 'factor_regression_coef.asset_key', CAST(asset_key AS VARCHAR) FROM analytics.factor_regression_coef ANTI JOIN core.dim_asset USING (asset_key)
UNION ALL SELECT 'factor_regression_fit.asset_key', CAST(asset_key AS VARCHAR) FROM analytics.factor_regression_fit ANTI JOIN core.dim_asset USING (asset_key)
UNION ALL SELECT 'correlation_matrix.asset_key_1', CAST(asset_key_1 AS VARCHAR) FROM analytics.correlation_matrix c WHERE NOT EXISTS (SELECT 1 FROM core.dim_asset a WHERE a.asset_key = c.asset_key_1)
UNION ALL SELECT 'correlation_matrix.asset_key_2', CAST(asset_key_2 AS VARCHAR) FROM analytics.correlation_matrix c WHERE NOT EXISTS (SELECT 1 FROM core.dim_asset a WHERE a.asset_key = c.asset_key_2)
UNION ALL SELECT 'risk_contribution.asset_key', CAST(asset_key AS VARCHAR) FROM analytics.risk_contribution ANTI JOIN core.dim_asset USING (asset_key)
UNION ALL SELECT 'metric_reference.series_code', series_code FROM analytics.metric_reference m
    WHERE NOT EXISTS (SELECT 1 FROM core.dim_asset a WHERE a.ticker = m.series_code)
      AND NOT EXISTS (SELECT 1 FROM analytics.dim_portfolio p WHERE p.portfolio_code = m.series_code)
UNION ALL SELECT 'rolling_reference.series_code', series_code FROM analytics.rolling_reference r
    WHERE NOT EXISTS (SELECT 1 FROM core.dim_asset a WHERE a.ticker = r.series_code)
      AND NOT EXISTS (SELECT 1 FROM analytics.dim_portfolio p WHERE p.portfolio_code = r.series_code);
