-- description: Point-in-time mart picks the latest observation period already published (brute-force check)
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT p.date, p.macro_series_key, p.observation_date AS chosen, max(o.observation_date) AS latest_known
FROM mart.macro_daily_pit p
JOIN core.fact_macro_observation o
  ON o.macro_series_key = p.macro_series_key AND o.available_date <= p.date
GROUP BY p.date, p.macro_series_key, p.observation_date
HAVING max(o.observation_date) <> p.observation_date;
