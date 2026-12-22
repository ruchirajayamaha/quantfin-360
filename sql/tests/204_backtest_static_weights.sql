-- description: Static strategies hold exactly their defined targets (60/40 SPY/IEF; 1/9 each)
-- severity: error
-- requires: backtest
-- Independent checks of the Stage 05 backtest. Zero rows = pass.
SELECT s.strategy_code, w.signal_date, a.ticker, w.target_weight
FROM backtest.strategy_target_weight w JOIN backtest.dim_strategy s USING (strategy_key) JOIN core.dim_asset a USING (asset_key)
WHERE (s.strategy_code = 'S6040' AND w.target_weight <> CASE a.ticker WHEN 'SPY' THEN 0.6 WHEN 'IEF' THEN 0.4 ELSE 0 END)
   OR (s.strategy_code = 'SEW' AND w.target_weight <> 1.0 / 9);
