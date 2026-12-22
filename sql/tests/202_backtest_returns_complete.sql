-- description: Every strategy has one return on every session from 2015-01-05 (first session after the 2015-01-02 inception) to 2026-11-30
-- severity: error
-- requires: backtest
-- Independent checks of the Stage 05 backtest. Zero rows = pass.
WITH grid AS (SELECT d.date, s.strategy_key FROM core.dim_date d CROSS JOIN backtest.dim_strategy s
              WHERE d.is_trading_day AND d.date > DATE '2015-01-02')
SELECT 'missing' AS issue, g.date, g.strategy_key FROM grid g ANTI JOIN backtest.strategy_return_daily r USING (date, strategy_key)
UNION ALL
SELECT 'extra', r.date, r.strategy_key FROM backtest.strategy_return_daily r ANTI JOIN grid g USING (date, strategy_key);
