-- description: Risk contributions sum to portfolio volatility, which equals the portfolio's realised volatility (1e-9)
-- severity: error
-- requires: analytics
-- Independent SQL re-implementation of Stage 04 Python analytics. Zero rows = pass.
WITH comp AS (
    SELECT portfolio_key, window_code, sum(component_contribution) AS total, sum(pct_contribution) AS pct,
           any_value(portfolio_volatility) AS port_vol
    FROM analytics.risk_contribution GROUP BY ALL),
realised AS (
    SELECT p.portfolio_key, w.window_code, stddev_samp(p.portfolio_return) * sqrt(252) AS vol
    FROM analytics.portfolio_return_daily p JOIN analytics.analysis_window w ON p.date BETWEEN w.start_date AND w.end_date
    GROUP BY ALL)
SELECT c.*, r.vol FROM comp c JOIN realised r USING (portfolio_key, window_code)
WHERE abs(c.total - c.port_vol) > 1e-9 OR abs(c.pct - 1) > 1e-9 OR abs(c.port_vol - r.vol) > 1e-9;
