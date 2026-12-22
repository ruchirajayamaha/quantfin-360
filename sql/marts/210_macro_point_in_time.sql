-- Point-in-time (as-of) macro marts.
-- For each NYSE session and each real-time FRED series: the most recent observation whose
-- value had been published by that date (available_date <= date). Built so that no later
-- stage can use a macro value before it existed.
--
-- "Most recent observation" = the latest observation period known by that date. Releases are
-- processed in publication order, and a running maximum of observation dates guards against
-- an older period being published after a newer one.
-- value_pit uses the first-release value where ALFRED archived one; otherwise the latest
-- (revised) value is used and flagged (value_vintage = 'latest_revised'). Intermediate
-- revisions between first release and the latest vintage are not tracked.
-- USREC (ex-post NBER indicator) is excluded by design.

CREATE TABLE mart.macro_daily_pit AS
WITH days AS (
    SELECT date FROM core.dim_date WHERE is_trading_day
),
real_time_series AS (
    SELECT macro_series_key FROM core.dim_macro_series WHERE NOT is_ex_post
),
obs AS (
    SELECT * FROM core.fact_macro_observation WHERE available_date IS NOT NULL
),
releases AS (
    SELECT macro_series_key, available_date, max(observation_date) AS obs_in_release
    FROM obs GROUP BY macro_series_key, available_date
),
known AS (
    SELECT macro_series_key, available_date,
           max(obs_in_release) OVER (PARTITION BY macro_series_key ORDER BY available_date
                                     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS latest_known_obs
    FROM releases
),
grid AS (
    SELECT d.date, s.macro_series_key FROM days d CROSS JOIN real_time_series s
),
pit AS (
    SELECT g.date, g.macro_series_key, k.latest_known_obs
    FROM grid g
    ASOF LEFT JOIN known k
      ON g.macro_series_key = k.macro_series_key AND g.date >= k.available_date
)
SELECT
    p.date,
    p.macro_series_key,
    o.observation_date,
    o.period_end,
    o.available_date,
    COALESCE(o.first_release_value, o.value_latest)            AS value_pit,
    CASE WHEN o.availability_basis = 'first_release' THEN 'first_release'
         WHEN o.first_release_value IS NOT NULL      THEN 'first_archived'
         ELSE 'latest_revised' END                             AS value_vintage,
    o.value_latest,
    o.availability_basis,
    CAST(p.date - o.observation_date AS INTEGER)               AS days_since_observation
FROM pit p
LEFT JOIN obs o
  ON o.macro_series_key = p.macro_series_key AND o.observation_date = p.latest_known_obs
ORDER BY p.date, p.macro_series_key;

COMMENT ON TABLE mart.macro_daily_pit IS 'Point-in-time macro values: for each NYSE session x real-time series, the latest observation published by that date. Grain: session x series.';
COMMENT ON COLUMN mart.macro_daily_pit.date IS 'As-of date (NYSE session)';
COMMENT ON COLUMN mart.macro_daily_pit.observation_date IS 'Observation period of the value known on that date';
COMMENT ON COLUMN mart.macro_daily_pit.available_date IS 'Publication (availability) date of that observation; always <= date';
COMMENT ON COLUMN mart.macro_daily_pit.value_pit IS 'Value usable on that date: first-release value where archived, else latest value';
COMMENT ON COLUMN mart.macro_daily_pit.value_vintage IS 'first_release (genuine), first_archived (back-filled history), or latest_revised (no archived first release)';
COMMENT ON COLUMN mart.macro_daily_pit.value_latest IS 'Latest revised value of the same observation (hindsight; do not use for real-time signals)';
COMMENT ON COLUMN mart.macro_daily_pit.days_since_observation IS 'Calendar days between the as-of date and the observation date (staleness)';

CREATE TABLE mart.macro_monthly_pit AS
SELECT m.*
FROM mart.macro_daily_pit m
JOIN core.dim_date d ON d.date = m.date AND d.is_month_end_trading_day
ORDER BY m.date, m.macro_series_key;

COMMENT ON TABLE mart.macro_monthly_pit IS 'Point-in-time macro values as known on the last NYSE session of each month. Grain: month-end session x series.';
