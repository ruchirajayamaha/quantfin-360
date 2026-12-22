-- Daily risk-free rate for excess-return measures (decision D-023).
-- Source: 3-month Treasury bill, secondary market (FRED DTB3, percent per annum), taken
-- point-in-time: the value known on the return date, which is normally the previous
-- session's rate (DTB3 is published the next business day).
-- Conversion: rf_daily = (1 + DTB3/100)^(1/252) - 1 (252 sessions per year).
-- DTB3 is quoted on a discount basis; the difference from a bond-equivalent yield is small at
-- these maturities and is documented as an approximation. The French library daily RF is
-- kept alongside for comparison (ends 2026-10-30).

CREATE TABLE mart.risk_free_daily AS
SELECT
    d.date,
    p.value_pit                                     AS dtb3_percent,
    p.observation_date                              AS dtb3_observation_date,
    power(1 + p.value_pit / 100.0, 1.0 / 252) - 1   AS rf_daily,
    f.rf                                            AS rf_daily_french
FROM core.dim_date d
JOIN core.dim_macro_series s ON s.series_id = 'DTB3'
LEFT JOIN mart.macro_daily_pit p ON p.date = d.date AND p.macro_series_key = s.macro_series_key
LEFT JOIN core.fact_factor_daily f ON f.date = d.date
WHERE d.is_trading_day
ORDER BY d.date;

COMMENT ON TABLE mart.risk_free_daily IS 'Daily risk-free return from the 3-month T-bill (DTB3), point-in-time. Grain: NYSE session.';
COMMENT ON COLUMN mart.risk_free_daily.dtb3_percent IS 'DTB3 value (percent p.a.) known on the date';
COMMENT ON COLUMN mart.risk_free_daily.rf_daily IS 'Daily risk-free return: (1 + DTB3/100)^(1/252) - 1';
COMMENT ON COLUMN mart.risk_free_daily.rf_daily_french IS 'French library daily RF for comparison (NULL after 2026-10-30)';
