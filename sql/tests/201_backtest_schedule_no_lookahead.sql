-- description: Signals are month-end sessions, executed the next session; each estimate uses only the 36 months ending at its signal
-- severity: error
-- requires: backtest
-- Independent checks of the Stage 05 backtest. Zero rows = pass.
SELECT 'signal not month-end session' AS issue, r.strategy_key, r.signal_date FROM backtest.strategy_rebalance r
JOIN core.dim_date d ON d.date = r.signal_date WHERE NOT d.is_month_end_trading_day
UNION ALL
SELECT 'execution not next session', r.strategy_key, r.signal_date FROM backtest.strategy_rebalance r
JOIN core.dim_date e ON e.date = r.execution_date WHERE e.previous_trading_date <> r.signal_date OR NOT e.is_trading_day
UNION ALL
SELECT 'estimation window ends after signal', strategy_key, signal_date FROM backtest.strategy_rebalance
WHERE est_window_end > signal_date
UNION ALL
SELECT 'estimation window longer than 36 months', strategy_key, signal_date FROM backtest.strategy_rebalance
WHERE est_window_start <= signal_date - INTERVAL 36 MONTH
UNION ALL
SELECT 'n_obs differs from sessions in window', r.strategy_key, r.signal_date FROM backtest.strategy_rebalance r
WHERE r.n_obs <> (SELECT count(*) FROM core.dim_date d WHERE d.is_trading_day AND d.date BETWEEN r.est_window_start AND r.est_window_end)
UNION ALL
SELECT 'window does not reach back 36 months', r.strategy_key, r.signal_date FROM backtest.strategy_rebalance r
WHERE EXISTS (SELECT 1 FROM core.dim_date d WHERE d.is_trading_day AND d.date > r.signal_date - INTERVAL 36 MONTH AND d.date < r.est_window_start)
UNION ALL
SELECT 'signal count', strategy_key, NULL FROM backtest.strategy_rebalance GROUP BY strategy_key HAVING count(*) <> 143;
