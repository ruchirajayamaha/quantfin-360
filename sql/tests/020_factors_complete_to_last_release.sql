-- description: Daily factors cover every NYSE session up to their last published date
-- severity: error
-- Returns violating rows; zero rows = pass.
WITH last AS (SELECT max(date) AS last_date FROM core.fact_factor_daily)
SELECT 'missing session' AS issue, d.date FROM core.dim_date d, last
WHERE d.is_trading_day AND d.date <= last.last_date
  AND NOT EXISTS (SELECT 1 FROM core.fact_factor_daily f WHERE f.date = d.date)
UNION ALL
SELECT 'not a session', f.date FROM core.fact_factor_daily f JOIN core.dim_date d USING (date) WHERE NOT d.is_trading_day;
