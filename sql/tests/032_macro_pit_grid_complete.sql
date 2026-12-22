-- description: Point-in-time mart has one non-null value per session x real-time series
-- severity: error
-- Returns violating rows; zero rows = pass.
WITH expected AS (
    SELECT d.date, s.macro_series_key FROM core.dim_date d CROSS JOIN core.dim_macro_series s
    WHERE d.is_trading_day AND NOT s.is_ex_post)
SELECT 'missing' AS issue, e.date, e.macro_series_key FROM expected e ANTI JOIN mart.macro_daily_pit p USING (date, macro_series_key)
UNION ALL
SELECT 'null value', date, macro_series_key FROM mart.macro_daily_pit WHERE value_pit IS NULL
UNION ALL
SELECT 'duplicate', date, macro_series_key FROM mart.macro_daily_pit GROUP BY ALL HAVING count(*) > 1;
