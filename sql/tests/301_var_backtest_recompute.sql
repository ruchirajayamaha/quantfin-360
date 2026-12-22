-- description: Each day's historical VaR equals the percentile of the 252 returns before that day (the day itself excluded); breaches and summary counts agree
-- severity: error
-- requires: predictive
WITH returns AS (
    SELECT date, asset_key AS series_key, total_return AS r FROM core.fact_return_daily
    UNION ALL SELECT date, 100 + portfolio_key, portfolio_return FROM analytics.portfolio_return_daily), w AS (
    SELECT date, series_key, r,
           quantile_cont(r, 0.05) OVER p AS v95, quantile_cont(r, 0.01) OVER p AS v99, count(*) OVER p AS n
    FROM returns WINDOW p AS (PARTITION BY series_key ORDER BY date ROWS BETWEEN 252 PRECEDING AND 1 PRECEDING)
), j AS (SELECT b.*, w.r, w.v95, w.v99, w.n FROM predictive.var_backtest b LEFT JOIN w USING (date, series_key))
SELECT 'value' AS issue, series_key, date FROM j
WHERE n IS DISTINCT FROM 252 OR abs(v95 - var_95) > 1e-12 OR abs(v99 - var_99) > 1e-12
UNION ALL SELECT 'breach flag', series_key, date FROM j WHERE breach_95 <> (r < var_95) OR breach_99 <> (r < var_99)
UNION ALL SELECT 'days per series', series_key, NULL FROM predictive.var_backtest GROUP BY series_key HAVING count(*) <> 2994
UNION ALL
SELECT 'summary', s.series_key, NULL FROM predictive.var_summary s
JOIN (SELECT series_key, count(*) FILTER (WHERE breach_95) AS b95, count(*) FILTER (WHERE breach_99) AS b99
      FROM predictive.var_backtest GROUP BY series_key) c USING (series_key)
WHERE s.breaches <> CASE WHEN s.confidence = 0.95 THEN c.b95 ELSE c.b99 END