-- description: Total return equals the vendor adjusted-close return on uncorrected rows (tol 1e-5)
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT date, asset_key, total_return, total_return_vendor
FROM core.fact_return_daily
WHERE NOT is_corrected AND abs(total_return - total_return_vendor) > 1e-5;
