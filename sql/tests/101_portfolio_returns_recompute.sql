-- description: Portfolio returns equal sum(weight x asset return) recomputed in SQL (1e-14)
-- severity: error
-- requires: analytics
-- Independent SQL re-implementation of Stage 04 Python analytics. Zero rows = pass.
WITH sql_calc AS (
    SELECT r.date, w.portfolio_key, sum(w.weight * r.total_return) AS port
    FROM analytics.portfolio_weight w JOIN core.fact_return_daily r USING (asset_key)
    GROUP BY ALL)
SELECT p.date, p.portfolio_key, p.portfolio_return, s.port FROM analytics.portfolio_return_daily p
FULL JOIN sql_calc s USING (date, portfolio_key)
WHERE s.port IS NULL OR p.portfolio_return IS NULL OR abs(p.portfolio_return - s.port) > 1e-14;
