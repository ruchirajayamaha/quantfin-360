-- description: Volatility forecasts use the past only: origin precedes the target, targets are 21 sessions long and never overlap; baseline and realised volatility equal an SQL recalculation
-- severity: error
-- requires: predictive
WITH returns AS (
    SELECT date, asset_key AS series_key, total_return AS r FROM core.fact_return_daily
    UNION ALL SELECT date, 100 + portfolio_key, portfolio_return FROM analytics.portfolio_return_daily), n AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY series_key ORDER BY date) AS i FROM returns
), f AS (
    SELECT v.*, o.i AS io, s.i AS i1, e.i AS i2,
           LAG(v.target_end) OVER (PARTITION BY v.series_key, v.model_code ORDER BY v.origin_date) AS previous_end
    FROM predictive.volatility_forecast v
    JOIN n o ON o.series_key = v.series_key AND o.date = v.origin_date
    JOIN n s ON s.series_key = v.series_key AND s.date = v.target_start
    JOIN n e ON e.series_key = v.series_key AND e.date = v.target_end
), check_values AS (
    SELECT f.series_key, f.model_code, f.origin_date, f.forecast_volatility, f.realised_volatility,
           sqrt(252 * avg(n.r * n.r) FILTER (WHERE n.i BETWEEN f.i1 AND f.i2)) AS realised,
           stddev_samp(n.r) FILTER (WHERE n.i BETWEEN f.io - 62 AND f.io) * sqrt(252) AS hist63
    FROM f JOIN n ON n.series_key = f.series_key AND n.i BETWEEN f.io - 62 AND f.i2
    GROUP BY ALL)
SELECT 'schedule' AS issue, series_key, model_code, origin_date FROM f
WHERE i1 <> io + 1 OR i2 <> io + 21 OR previous_end <> origin_date
UNION ALL
SELECT 'realised volatility', series_key, model_code, origin_date FROM check_values WHERE abs(realised - realised_volatility) > 1e-12
UNION ALL
SELECT 'baseline forecast', series_key, model_code, origin_date FROM check_values
WHERE model_code = 'HIST63' AND abs(hist63 - forecast_volatility) > 1e-12
UNION ALL
SELECT 'missing rows', NULL, NULL, NULL WHERE (SELECT count(*) FROM predictive.volatility_forecast) <> (SELECT count(*) FROM f)