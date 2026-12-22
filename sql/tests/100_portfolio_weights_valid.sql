-- description: Reference portfolio weights are positive and sum to 1
-- severity: error
-- requires: analytics
-- Independent SQL re-implementation of Stage 04 Python analytics. Zero rows = pass.
SELECT portfolio_key, sum(weight) AS total, min(weight) AS min_w FROM analytics.portfolio_weight
GROUP BY portfolio_key HAVING abs(sum(weight) - 1) > 1e-12 OR min(weight) <= 0;
