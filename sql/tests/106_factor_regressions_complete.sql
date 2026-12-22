-- description: Factor regressions exist for 9 assets x 2 frequencies x 2 windows with 7 terms; R2 in [0,1]; n_obs matches data
-- severity: error
-- requires: analytics
-- Independent SQL re-implementation of Stage 04 Python analytics. Zero rows = pass.
SELECT 'coef rows' AS issue, count(*) AS n FROM analytics.factor_regression_coef HAVING count(*) <> 9 * 2 * 2 * 7
UNION ALL
SELECT 'fit rows', count(*) FROM analytics.factor_regression_fit HAVING count(*) <> 9 * 2 * 2
UNION ALL
SELECT 'r2 range', count(*) FROM analytics.factor_regression_fit WHERE r_squared < 0 OR r_squared > 1 HAVING count(*) > 0
UNION ALL
SELECT 'daily n_obs', count(*) FROM analytics.factor_regression_fit f JOIN analytics.analysis_window w USING (window_code)
WHERE f.frequency = 'daily' AND f.n_obs <> (
    SELECT count(*) FROM core.fact_factor_daily x WHERE x.date BETWEEN w.start_date AND w.end_date) HAVING count(*) > 0;
