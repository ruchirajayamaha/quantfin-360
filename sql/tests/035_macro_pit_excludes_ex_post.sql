-- description: Ex-post series (USREC) never appear in the point-in-time marts
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT p.date, s.series_id FROM mart.macro_daily_pit p JOIN core.dim_macro_series s USING (macro_series_key) WHERE s.is_ex_post
UNION ALL
SELECT p.date, s.series_id FROM mart.macro_monthly_pit p JOIN core.dim_macro_series s USING (macro_series_key) WHERE s.is_ex_post;
