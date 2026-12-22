-- description: Monthly point-in-time mart = daily mart on month-end sessions only (179 months x 21 series)
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT 'not a month-end session' AS issue, m.date FROM mart.macro_monthly_pit m JOIN core.dim_date d USING (date)
WHERE NOT d.is_month_end_trading_day
UNION ALL
SELECT 'row count', NULL FROM mart.macro_monthly_pit HAVING count(*) <> 179 * 21
UNION ALL
SELECT 'differs from daily', m.date FROM mart.macro_monthly_pit m JOIN mart.macro_daily_pit d USING (date, macro_series_key)
WHERE m.value_pit <> d.value_pit OR m.observation_date <> d.observation_date;
