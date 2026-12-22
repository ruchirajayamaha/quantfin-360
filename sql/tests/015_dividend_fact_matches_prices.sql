-- description: fact_dividend contains exactly the distributions recorded on price rows
-- severity: error
-- Returns violating rows; zero rows = pass.
WITH from_prices AS (SELECT date AS ex_date, asset_key, dividend FROM core.fact_price_daily WHERE dividend > 0)
SELECT 'missing in fact_dividend' AS issue, p.ex_date, p.asset_key FROM from_prices p ANTI JOIN core.fact_dividend d USING (ex_date, asset_key)
UNION ALL
SELECT 'extra in fact_dividend', d.ex_date, d.asset_key FROM core.fact_dividend d ANTI JOIN from_prices p USING (ex_date, asset_key)
UNION ALL
SELECT 'amount differs', d.ex_date, d.asset_key FROM core.fact_dividend d JOIN from_prices p USING (ex_date, asset_key)
WHERE d.dividend_per_share <> p.dividend;
