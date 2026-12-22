-- description: Core facts carry the staging values unchanged (spot check of every measure column)
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT 'returns' AS t, s.date, s.ticker FROM staging.returns_daily s
JOIN core.dim_asset a USING (ticker) JOIN core.fact_return_daily c ON c.date = s.date AND c.asset_key = a.asset_key
WHERE c.total_return IS DISTINCT FROM s.total_return OR c.price_return IS DISTINCT FROM s.price_return
UNION ALL
SELECT 'prices', s.date, s.ticker FROM staging.prices_daily s
JOIN core.dim_asset a USING (ticker) JOIN core.fact_price_daily c ON c.date = s.date AND c.asset_key = a.asset_key
WHERE c.close IS DISTINCT FROM s.close OR c.adj_close IS DISTINCT FROM s.adj_close OR c.dividend IS DISTINCT FROM s.dividend
UNION ALL
SELECT 'macro', s.observation_date, s.series_id FROM staging.macro_observations s
JOIN core.dim_macro_series m USING (series_id)
JOIN core.fact_macro_observation c ON c.macro_series_key = m.macro_series_key AND c.observation_date = s.observation_date
WHERE c.value_latest IS DISTINCT FROM s.value_latest OR c.available_date IS DISTINCT FROM s.available_date;
