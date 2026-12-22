-- description: Correlation matrix is symmetric, has unit diagonal and equals SQL corr() per pair (1e-9)
-- severity: error
-- requires: analytics
-- Independent SQL re-implementation of Stage 04 Python analytics. Zero rows = pass.
WITH pairs AS (
    SELECT w.window_code, a.asset_key AS k1, b.asset_key AS k2, corr(a.total_return, b.total_return) AS c
    FROM analytics.analysis_window w
    JOIN core.fact_return_daily a ON a.date BETWEEN w.start_date AND w.end_date
    JOIN core.fact_return_daily b ON b.date = a.date
    GROUP BY ALL)
SELECT 'mismatch' AS issue, m.window_code, m.asset_key_1, m.asset_key_2 FROM analytics.correlation_matrix m
JOIN pairs p ON p.window_code = m.window_code AND p.k1 = m.asset_key_1 AND p.k2 = m.asset_key_2
WHERE abs(p.c - m.correlation) > 1e-9
UNION ALL
SELECT 'diagonal', window_code, asset_key_1, asset_key_2 FROM analytics.correlation_matrix
WHERE asset_key_1 = asset_key_2 AND abs(correlation - 1) > 1e-12
UNION ALL
SELECT 'count', window_code, NULL, NULL FROM analytics.correlation_matrix GROUP BY window_code HAVING count(*) <> 81;
