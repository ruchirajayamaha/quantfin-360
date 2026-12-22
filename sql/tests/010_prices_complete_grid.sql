-- description: Every NYSE session has a price row for every asset (no gaps, nothing extra)
-- severity: error
-- Returns violating rows; zero rows = pass.
WITH grid AS (SELECT d.date, a.asset_key FROM core.dim_date d CROSS JOIN core.dim_asset a WHERE d.is_trading_day)
SELECT 'missing' AS issue, g.* FROM grid g ANTI JOIN core.fact_price_daily f USING (date, asset_key)
UNION ALL
SELECT 'not a session', f.date, f.asset_key FROM core.fact_price_daily f
JOIN core.dim_date d USING (date) WHERE NOT d.is_trading_day;
