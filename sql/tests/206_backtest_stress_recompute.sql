-- description: Stress-period total returns equal SQL compounding from peak close to trough close; depth matches the trigger series
-- severity: error
-- requires: backtest
-- Independent checks of the Stage 05 backtest. Zero rows = pass.
WITH 
series AS (
    SELECT d.date, s.strategy_code AS series_code, d.net_return AS r
    FROM backtest.strategy_return_daily d JOIN backtest.dim_strategy s USING (strategy_key)
    UNION ALL
    SELECT r.date, 'SPY', r.total_return FROM core.fact_return_daily r
    WHERE r.asset_key = (SELECT asset_key FROM core.dim_asset WHERE is_benchmark)
      AND r.date >= DATE '2015-01-05'
),
calc AS (
    SELECT p.stress_code, s.series_code, exp(sum(ln(1 + s.r))) - 1 AS tr, count(*) AS n
    FROM backtest.stress_period p JOIN series s ON s.date > p.peak_date AND s.date <= p.trough_date
    GROUP BY ALL)
SELECT 'total return' AS issue, x.stress_code, x.series_code FROM backtest.strategy_stress_result x
LEFT JOIN calc c USING (stress_code, series_code)
WHERE c.tr IS NULL OR abs(c.tr - x.total_return) > 1e-9 OR c.n <> x.n_sessions
UNION ALL
SELECT 'trigger depth', p.stress_code, p.series FROM backtest.stress_period p
JOIN backtest.strategy_stress_result x ON x.stress_code = p.stress_code AND x.series_code = 'SPY'
WHERE p.series = 'SPY' AND abs(x.total_return - p.depth) > 1e-9
UNION ALL
SELECT 'depth threshold', stress_code, series FROM backtest.stress_period WHERE depth > -0.10;
