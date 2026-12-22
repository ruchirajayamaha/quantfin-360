-- description: Monthly factors are keyed on calendar month ends, one per month
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT month_end_date, year_month FROM core.fact_factor_monthly
WHERE month_end_date <> last_day(month_end_date) OR strftime(month_end_date, '%Y-%m') <> year_month;
