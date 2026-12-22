-- description: Target and month-end weights are long-only, within each strategy's cap and sum to 1
-- severity: error
-- requires: backtest
-- Independent checks of the Stage 05 backtest. Zero rows = pass.
SELECT 'target sum' AS issue, w.strategy_key, w.signal_date AS d, sum(w.target_weight) AS v
FROM backtest.strategy_target_weight w GROUP BY ALL HAVING abs(sum(w.target_weight) - 1) > 1e-9
UNION ALL
SELECT 'target bounds', w.strategy_key, w.signal_date, w.target_weight
FROM backtest.strategy_target_weight w JOIN backtest.dim_strategy s USING (strategy_key)
WHERE w.target_weight < -1e-12 OR w.target_weight > coalesce(s.max_weight, 1) + 1e-9
UNION ALL
SELECT 'month-end sum', strategy_key, date, sum(weight) FROM backtest.strategy_weight_month_end
GROUP BY ALL HAVING abs(sum(weight) - 1) > 1e-9
UNION ALL
SELECT 'month-end negative', strategy_key, date, weight FROM backtest.strategy_weight_month_end WHERE weight < -1e-12;
