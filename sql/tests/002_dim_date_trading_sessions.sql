-- description: dim_date marks exactly 3,749 NYSE sessions with a contiguous trading_day_index
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT 'session count' AS issue, count(*) AS value FROM core.dim_date WHERE is_trading_day HAVING count(*) <> 3749
UNION ALL
SELECT 'index not contiguous', count(*) FROM (
    SELECT trading_day_index - ROW_NUMBER() OVER (ORDER BY date) AS gap
    FROM core.dim_date WHERE is_trading_day) WHERE gap <> 0 HAVING count(*) > 0
UNION ALL
SELECT 'index on non-trading day', count(*) FROM core.dim_date WHERE NOT is_trading_day AND trading_day_index IS NOT NULL HAVING count(*) > 0;
