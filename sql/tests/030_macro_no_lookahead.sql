-- description: No macro value is available before its period ends (daily: not before its date)
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT s.series_id, o.observation_date, o.period_end, o.available_date
FROM core.fact_macro_observation o JOIN core.dim_macro_series s USING (macro_series_key)
WHERE o.available_date IS NOT NULL
  AND (o.available_date < o.period_end OR (o.available_date = o.period_end AND s.frequency_code <> 'D'));
