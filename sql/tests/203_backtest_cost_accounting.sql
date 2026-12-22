-- description: Costs = bps x turnover on execution sessions (inception cost on the first return); net = (1 + gross) x cost factor - 1
-- severity: error
-- requires: backtest
-- Independent checks of the Stage 05 backtest. Zero rows = pass.
WITH inception AS (
    SELECT strategy_key, min(execution_date) AS inception_date FROM backtest.strategy_rebalance GROUP BY strategy_key),
first_return AS (
    SELECT r.strategy_key, min(r.date) AS first_date FROM backtest.strategy_return_daily r GROUP BY r.strategy_key)
SELECT 'cost formula (single trade)' AS issue, d.date, d.strategy_key FROM backtest.strategy_return_daily d
JOIN backtest.dim_strategy s USING (strategy_key) JOIN first_return f USING (strategy_key)
WHERE d.date <> f.first_date AND abs(d.cost - s.transaction_cost_bps / 10000.0 * d.turnover) > 1e-15
UNION ALL
SELECT 'net formula', date, strategy_key FROM backtest.strategy_return_daily
WHERE abs(net_return - ((1 + gross_return) * (1 - cost) - 1)) > 1e-15
UNION ALL
SELECT 'turnover on non-execution day', d.date, d.strategy_key FROM backtest.strategy_return_daily d
JOIN first_return f USING (strategy_key)
WHERE d.turnover <> 0 AND d.date <> f.first_date AND NOT EXISTS (SELECT 1 FROM backtest.strategy_rebalance r
      WHERE r.strategy_key = d.strategy_key AND r.execution_date = d.date)
UNION ALL
SELECT 'rebalance turnover differs from daily', r.execution_date, r.strategy_key FROM backtest.strategy_rebalance r
JOIN inception i USING (strategy_key)
JOIN backtest.strategy_return_daily d ON d.strategy_key = r.strategy_key AND d.date = r.execution_date
WHERE r.execution_date <> i.inception_date AND (d.turnover <> r.turnover OR d.cost <> r.cost)
UNION ALL
SELECT 'inception rebalance', r.execution_date, r.strategy_key FROM backtest.strategy_rebalance r
JOIN inception i ON i.strategy_key = r.strategy_key AND i.inception_date = r.execution_date
JOIN backtest.dim_strategy s ON s.strategy_key = r.strategy_key
WHERE abs(r.turnover - 1) > 1e-12 OR abs(r.cost - s.transaction_cost_bps / 10000.0) > 1e-15;
