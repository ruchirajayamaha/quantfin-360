-- description: Python KPI values equal an independent SQL implementation for every window x series (1e-9)
-- severity: error
-- requires: analytics
-- Independent SQL re-implementation of Stage 04 Python analytics. Zero rows = pass.
WITH 
series AS (
    SELECT r.date, a.ticker AS series_code, r.total_return AS r
    FROM core.fact_return_daily r JOIN core.dim_asset a USING (asset_key)
    UNION ALL
    SELECT p.date, d.portfolio_code, p.portfolio_return
    FROM analytics.portfolio_return_daily p JOIN analytics.dim_portfolio d USING (portfolio_key)
),
win AS (
    SELECT w.window_code, s.series_code, s.r, rf.rf_daily AS rf, b.total_return AS b
    FROM analytics.analysis_window w
    JOIN series s ON s.date BETWEEN w.start_date AND w.end_date
    JOIN mart.risk_free_daily rf ON rf.date = s.date
    JOIN core.fact_return_daily b ON b.date = s.date AND b.asset_key = (SELECT asset_key FROM core.dim_asset WHERE is_benchmark)),
agg AS (
    SELECT window_code, series_code, count(*) AS n,
           exp(sum(ln(1 + r))) - 1 AS total_return,
           stddev_samp(r) * sqrt(252) AS ann_volatility,
           avg(r - rf) / stddev_samp(r - rf) * sqrt(252) AS sharpe,
           quantile_cont(r, 0.05) AS var_95,
           quantile_cont(r, 0.01) AS var_99,
           covar_samp(r, b) / var_samp(b) AS beta,
           corr(r, b) AS correlation,
           avg(r - rf) * 252 / (sqrt(avg(power(least(r - rf, 0), 2))) * sqrt(252)) AS sortino
    FROM win GROUP BY ALL),
calc AS (
    SELECT a.*, power(1 + total_return, 252.0 / n) - 1 AS cagr,
           (SELECT avg(w.r) FROM win w WHERE w.window_code = a.window_code AND w.series_code = a.series_code AND w.r <= a.var_95) AS es_95
    FROM agg a),
long AS (
    UNPIVOT calc ON total_return, ann_volatility, sharpe, var_95, var_99, beta, correlation, sortino, cagr, es_95
    INTO NAME metric VALUE sql_value)
SELECT l.window_code, l.series_code, l.metric, l.sql_value, m.value AS python_value
FROM long l LEFT JOIN analytics.metric_reference m USING (window_code, series_code, metric)
WHERE m.value IS NULL OR abs(l.sql_value - m.value) > 1e-9;
