-- description: Every real-time macro observation has an available_date; ex-post USREC has none
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT s.series_id, o.observation_date, s.is_ex_post, o.available_date
FROM core.fact_macro_observation o JOIN core.dim_macro_series s USING (macro_series_key)
WHERE (NOT s.is_ex_post AND o.available_date IS NULL) OR (s.is_ex_post AND o.available_date IS NOT NULL);
