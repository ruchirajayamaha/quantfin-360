-- description: Corrected rows in the facts are exactly the documented corrections
-- severity: error
-- Returns violating rows; zero rows = pass.
WITH applied AS (
    SELECT a.ticker, p.date, p.dividend, p.dividend_vendor
    FROM core.fact_price_daily p JOIN core.dim_asset a USING (asset_key) WHERE p.dividend_source <> 'yahoo')
SELECT 'applied but not documented' AS issue, ticker, date FROM applied
    ANTI JOIN audit.data_correction c USING (ticker, date)
UNION ALL
SELECT 'documented but not applied', c.ticker, c.date FROM audit.data_correction c
    ANTI JOIN applied USING (ticker, date)
UNION ALL
SELECT 'value differs', a.ticker, a.date FROM applied a JOIN audit.data_correction c USING (ticker, date)
    WHERE a.dividend <> c.corrected_value OR a.dividend_vendor <> c.vendor_value
UNION ALL
SELECT 'return flag mismatch', a.ticker, r.date FROM core.fact_return_daily r JOIN core.dim_asset a USING (asset_key)
    WHERE r.is_corrected <> EXISTS (SELECT 1 FROM applied x WHERE x.ticker = a.ticker AND x.date = r.date);
