-- description: Exactly one benchmark asset (SPY) and 9 assets
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT 'benchmarks' AS issue, count(*) FILTER (WHERE is_benchmark) AS n FROM core.dim_asset
HAVING count(*) FILTER (WHERE is_benchmark) <> 1 OR max(ticker) FILTER (WHERE is_benchmark) <> 'SPY'
UNION ALL
SELECT 'asset count', count(*) FROM core.dim_asset HAVING count(*) <> 9;
