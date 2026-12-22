-- description: Common inception at the 2015-01-02 close: every strategy's first return is 2015-01-05 and carries the 10 bp formation cost; all compared series have the same number of returns
-- severity: error
-- requires: backtest
-- Approved convention (BACKTEST_SPEC.md section 3). Zero rows = pass.
WITH first_return AS (
    SELECT d.*, ROW_NUMBER() OVER (PARTITION BY d.strategy_key ORDER BY d.date) AS rn
    FROM backtest.strategy_return_daily d)
SELECT 'first rebalance not executed at inception' AS issue, strategy_key, CAST(min(execution_date) AS VARCHAR) AS detail
FROM backtest.strategy_rebalance GROUP BY strategy_key HAVING min(execution_date) <> DATE '2015-01-02'
UNION ALL
SELECT 'return dated on or before inception', strategy_key, CAST(date AS VARCHAR) FROM backtest.strategy_return_daily
WHERE date <= DATE '2015-01-02'
UNION ALL
SELECT 'first return date', strategy_key, CAST(date AS VARCHAR) FROM first_return WHERE rn = 1 AND date <> DATE '2015-01-05'
UNION ALL
SELECT 'first return does not carry the formation cost', f.strategy_key, CAST(f.cost AS VARCHAR)
FROM first_return f JOIN backtest.dim_strategy s USING (strategy_key)
WHERE f.rn = 1 AND (abs(f.turnover - 1) > 1e-12
     OR abs(f.net_return - ((1 + f.gross_return) * (1 - s.transaction_cost_bps / 10000.0) - 1)) > 1e-15)
UNION ALL
SELECT 'comparison window length differs', NULL, series_code FROM backtest.strategy_metric
WHERE window_code = 'BACKTEST' AND metric = 'n_returns'
  AND value <> (SELECT count(*) FROM core.dim_date WHERE is_trading_day AND date BETWEEN DATE '2015-01-05' AND DATE '2026-11-30')
UNION ALL
SELECT 'benchmark carries costs', NULL, 'SPY' FROM backtest.strategy_metric
WHERE window_code = 'BACKTEST' AND series_code = 'SPY' AND metric IN ('annual_turnover', 'annual_cost_drag');
