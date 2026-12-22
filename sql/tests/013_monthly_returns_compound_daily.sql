-- description: Monthly return = compounded daily returns; month_end_date is the month's last session
-- severity: error
-- Returns violating rows; zero rows = pass.
WITH daily AS (
    SELECT r.asset_key, d.year_month, max(r.date) AS last_session, exp(sum(ln(1 + r.total_return))) - 1 AS compounded
    FROM core.fact_return_daily r JOIN core.dim_date d USING (date) GROUP BY ALL)
SELECT m.asset_key, m.year_month, m.total_return, daily.compounded
FROM core.fact_return_monthly m JOIN daily USING (asset_key, year_month)
WHERE abs(m.total_return - daily.compounded) > 1e-10 OR m.month_end_date <> daily.last_session
UNION ALL
SELECT asset_key, 'month count', count(*), NULL FROM core.fact_return_monthly GROUP BY asset_key HAVING count(*) <> 179;
