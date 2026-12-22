-- description: Python strategy KPIs (net) equal an independent SQL implementation over the backtest window (1e-9)
-- severity: error
-- requires: backtest
-- Independent checks of the Stage 05 backtest. Zero rows = pass.
WITH 
series AS (
    SELECT d.date, s.strategy_code AS series_code, d.net_return AS r
    FROM backtest.strategy_return_daily d JOIN backtest.dim_strategy s USING (strategy_key)
    UNION ALL
    SELECT r.date, 'SPY', r.total_return FROM core.fact_return_daily r
    WHERE r.asset_key = (SELECT asset_key FROM core.dim_asset WHERE is_benchmark)
      AND r.date >= DATE '2015-01-05'
),
win AS (
    SELECT s.series_code, s.r, rf.rf_daily AS rf, b.total_return AS b
    FROM series s JOIN mart.risk_free_daily rf USING (date)
    JOIN core.fact_return_daily b ON b.date = s.date AND b.asset_key = (SELECT asset_key FROM core.dim_asset WHERE is_benchmark)
    WHERE s.date BETWEEN DATE '2015-01-05' AND DATE '2026-11-30'),
agg AS (
    SELECT series_code, exp(sum(ln(1 + r))) - 1 AS total_return, stddev_samp(r) * sqrt(252) AS ann_volatility,
           avg(r - rf) / stddev_samp(r - rf) * sqrt(252) AS sharpe, quantile_cont(r, 0.05) AS var_95,
           covar_samp(r, b) / var_samp(b) AS beta
    FROM win GROUP BY series_code),
long AS (UNPIVOT agg ON total_return, ann_volatility, sharpe, var_95, beta INTO NAME metric VALUE sql_value)
SELECT l.series_code, l.metric, l.sql_value, m.value FROM long l
LEFT JOIN backtest.strategy_metric m ON m.window_code = 'BACKTEST' AND m.series_code = l.series_code AND m.metric = l.metric
WHERE m.value IS NULL OR abs(l.sql_value - m.value) > 1e-9;
