-- description: Every backtest asset_key and date exists in the core dimensions (cross-schema foreign keys)
-- severity: error
-- requires: backtest
-- Independent checks of the Stage 05 backtest. Zero rows = pass.
SELECT 'target_weight.asset_key' AS ref, CAST(asset_key AS VARCHAR) AS value FROM backtest.strategy_target_weight ANTI JOIN core.dim_asset USING (asset_key)
UNION ALL SELECT 'weight_month_end.asset_key', CAST(asset_key AS VARCHAR) FROM backtest.strategy_weight_month_end ANTI JOIN core.dim_asset USING (asset_key)
UNION ALL SELECT 'weight_month_end.date', CAST(w.date AS VARCHAR) FROM backtest.strategy_weight_month_end w
    WHERE NOT EXISTS (SELECT 1 FROM core.dim_date d WHERE d.date = w.date AND d.is_month_end_trading_day)
UNION ALL SELECT 'return_daily.date', CAST(r.date AS VARCHAR) FROM backtest.strategy_return_daily r
    WHERE NOT EXISTS (SELECT 1 FROM core.dim_date d WHERE d.date = r.date AND d.is_trading_day)
UNION ALL SELECT 'rebalance.signal_date', CAST(signal_date AS VARCHAR) FROM backtest.strategy_rebalance r ANTI JOIN core.dim_date d ON d.date = r.signal_date
UNION ALL SELECT 'stress.peak_date', CAST(peak_date AS VARCHAR) FROM backtest.stress_period p ANTI JOIN core.dim_date d ON d.date = p.peak_date
UNION ALL SELECT 'stress.series', series FROM backtest.stress_period p ANTI JOIN core.dim_asset a ON a.ticker = p.series
UNION ALL SELECT 'metric.series_code', series_code FROM backtest.strategy_metric m
    WHERE NOT EXISTS (SELECT 1 FROM backtest.dim_strategy s WHERE s.strategy_code = m.series_code)
      AND NOT EXISTS (SELECT 1 FROM core.dim_asset a WHERE a.ticker = m.series_code);
