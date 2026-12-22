-- description: dim_date has exactly one row per calendar day 2012-01-01..2026-11-30
-- severity: error
-- Returns violating rows; zero rows = pass.
WITH expected AS (SELECT CAST(range AS DATE) AS date FROM range(DATE '2012-01-01', DATE '2026-12-01', INTERVAL 1 DAY))
SELECT 'missing' AS issue, e.date FROM expected e ANTI JOIN core.dim_date d USING (date)
UNION ALL
SELECT 'unexpected', d.date FROM core.dim_date d ANTI JOIN expected e USING (date);
