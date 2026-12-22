-- description: DTB3-based risk-free agrees with the French library RF (annualised mean within 0.25 pp; mean daily abs diff < 3e-5)
-- severity: warn
-- Returns violating rows; zero rows = pass.
SELECT avg(rf_daily) * 252 AS ann_dtb3, avg(rf_daily_french) * 252 AS ann_french,
       avg(abs(rf_daily - rf_daily_french)) AS mean_abs_daily_diff
FROM mart.risk_free_daily WHERE rf_daily_french IS NOT NULL
HAVING abs(avg(rf_daily) - avg(rf_daily_french)) * 252 > 0.0025 OR avg(abs(rf_daily - rf_daily_french)) > 3e-5;
