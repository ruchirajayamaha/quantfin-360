-- description: Risk-free rate exists for every session and is within 0%..10% a year
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT 'missing' AS issue, d.date, NULL AS rf FROM core.dim_date d ANTI JOIN mart.risk_free_daily r USING (date) WHERE d.is_trading_day
UNION ALL
SELECT 'null or out of range', date, rf_daily FROM mart.risk_free_daily
WHERE rf_daily IS NULL OR rf_daily < -0.00001 OR rf_daily > power(1.10, 1.0 / 252) - 1;
