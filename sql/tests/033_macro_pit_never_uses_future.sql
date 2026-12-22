-- description: Point-in-time mart never uses a value published after the as-of date
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT date, macro_series_key, observation_date, available_date
FROM mart.macro_daily_pit
WHERE available_date > date OR observation_date > date;
