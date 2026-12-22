-- description: Frontier weights are long-only, at most 40%, sum to 1 and reproduce the stored expected return; risk and return rise along the frontier; in-sample and out-of-sample points are labelled
-- severity: error
-- requires: predictive
WITH mu AS (
    SELECT w.window_code, r.asset_key, avg(r.total_return) * 252 AS m
    FROM analytics.analysis_window w JOIN core.fact_return_daily r ON r.date BETWEEN w.start_date AND w.end_date
    WHERE w.window_code IN ('REPORTING', 'LAST3Y') GROUP BY ALL
), p AS (
    SELECT f.point_key, f.window_code, f.point_type, f.expected_return, count(*) AS n, sum(x.weight) AS s,
           min(x.weight) AS lo, max(x.weight) AS hi, sum(x.weight * mu.m) AS ret
    FROM predictive.frontier_portfolio f JOIN predictive.frontier_weight x USING (point_key)
    JOIN mu ON mu.window_code = f.window_code AND mu.asset_key = x.asset_key GROUP BY ALL
), steps AS (
    SELECT *, LAG(expected_return) OVER o AS r0, LAG(volatility) OVER o AS v0 FROM predictive.frontier_portfolio
    WHERE point_type = 'Efficient frontier' WINDOW o AS (PARTITION BY window_code ORDER BY point_order))
SELECT 'weights' AS issue, point_key FROM p WHERE n <> 9 OR abs(s - 1) > 1e-9 OR lo < 0 OR hi > 0.4 + 1e-9
UNION ALL SELECT 'expected return', point_key FROM p WHERE abs(ret - expected_return) > 1e-10
UNION ALL SELECT 'not increasing', point_key FROM steps WHERE expected_return <= r0 OR volatility <= v0
UNION ALL SELECT 'basis label', point_key FROM predictive.frontier_portfolio
WHERE (point_type = 'Strategy') <> (basis LIKE 'Out-of-sample%')