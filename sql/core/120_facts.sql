-- Core facts. Grain is stated per table; foreign keys to the dimensions are enforced.

-- ---------------------------------------------------------------- fact_price_daily
-- Grain: one row per NYSE session per ETF.
CREATE TABLE core.fact_price_daily (
    date              DATE     NOT NULL REFERENCES core.dim_date (date),
    asset_key         SMALLINT NOT NULL REFERENCES core.dim_asset (asset_key),
    open              DOUBLE   NOT NULL,
    high              DOUBLE   NOT NULL,
    low               DOUBLE   NOT NULL,
    close             DOUBLE   NOT NULL,
    adj_close         DOUBLE   NOT NULL,
    adj_factor        DOUBLE   NOT NULL,
    volume            BIGINT   NOT NULL,
    dividend          DOUBLE   NOT NULL,
    dividend_vendor   DOUBLE   NOT NULL,
    dividend_source   VARCHAR  NOT NULL,
    split_ratio       DOUBLE   NOT NULL,
    capital_gain      DOUBLE   NOT NULL,
    PRIMARY KEY (date, asset_key)
);
INSERT INTO core.fact_price_daily
SELECT p.date, a.asset_key, p.open, p.high, p.low, p.close, p.adj_close, p.adj_factor, p.volume,
       p.dividend, p.dividend_vendor, p.dividend_source, p.split_ratio, p.capital_gain
FROM staging.prices_daily p JOIN core.dim_asset a USING (ticker)
ORDER BY p.date, a.asset_key;

COMMENT ON TABLE core.fact_price_daily IS 'Daily OHLCV, adjusted close and cash distributions. Grain: session x ETF.';
COMMENT ON COLUMN core.fact_price_daily.close IS 'Split-adjusted close (not dividend-adjusted)';
COMMENT ON COLUMN core.fact_price_daily.adj_close IS 'Yahoo split+dividend adjusted close (vendor reference; level depends on download date)';
COMMENT ON COLUMN core.fact_price_daily.dividend IS 'Cash distribution per share with ex-date = date, after documented corrections';
COMMENT ON COLUMN core.fact_price_daily.dividend_vendor IS 'Distribution as reported by Yahoo';
COMMENT ON COLUMN core.fact_price_daily.dividend_source IS 'yahoo or correction C-00x (see audit.data_correction)';

-- ---------------------------------------------------------------- fact_return_daily
-- Grain: one row per NYSE session per ETF.
CREATE TABLE core.fact_return_daily (
    date                 DATE     NOT NULL REFERENCES core.dim_date (date),
    asset_key            SMALLINT NOT NULL REFERENCES core.dim_asset (asset_key),
    price_return         DOUBLE   NOT NULL,
    total_return         DOUBLE   NOT NULL,
    total_return_vendor  DOUBLE   NOT NULL,
    is_corrected         BOOLEAN  NOT NULL,
    PRIMARY KEY (date, asset_key)
);
INSERT INTO core.fact_return_daily
SELECT r.date, a.asset_key, r.price_return, r.total_return, r.total_return_vendor, r.is_corrected
FROM staging.returns_daily r JOIN core.dim_asset a USING (ticker)
ORDER BY r.date, a.asset_key;

COMMENT ON TABLE core.fact_return_daily IS 'Daily simple returns. Grain: session x ETF.';
COMMENT ON COLUMN core.fact_return_daily.price_return IS 'close_t / close_(t-1) - 1';
COMMENT ON COLUMN core.fact_return_daily.total_return IS 'Primary total return: close_t / (close_(t-1) - dividend_t) - 1, using verified dividends';
COMMENT ON COLUMN core.fact_return_daily.total_return_vendor IS 'Return implied by Yahoo adjusted close (audit reference)';
COMMENT ON COLUMN core.fact_return_daily.is_corrected IS 'True on the rows affected by a documented dividend correction';

-- ---------------------------------------------------------------- fact_return_monthly
-- Grain: one row per calendar month per ETF; month_end_date = last NYSE session of the month.
CREATE TABLE core.fact_return_monthly (
    month_end_date  DATE     NOT NULL REFERENCES core.dim_date (date),
    asset_key       SMALLINT NOT NULL REFERENCES core.dim_asset (asset_key),
    year_month      VARCHAR  NOT NULL,
    trading_days    SMALLINT NOT NULL,
    price_return    DOUBLE   NOT NULL,
    total_return    DOUBLE   NOT NULL,
    PRIMARY KEY (month_end_date, asset_key)
);
INSERT INTO core.fact_return_monthly
SELECT m.month_end_date, a.asset_key, m.year_month, m.trading_days, m.price_return, m.total_return
FROM staging.returns_monthly m JOIN core.dim_asset a USING (ticker)
ORDER BY m.month_end_date, a.asset_key;

COMMENT ON TABLE core.fact_return_monthly IS 'Monthly returns compounded from daily returns. Grain: month x ETF.';
COMMENT ON COLUMN core.fact_return_monthly.month_end_date IS 'Last NYSE session of the month (relationship key to dim_date)';

-- ---------------------------------------------------------------- fact_dividend
-- Grain: one row per distribution (ex-date x ETF).
CREATE TABLE core.fact_dividend (
    ex_date               DATE     NOT NULL REFERENCES core.dim_date (date),
    asset_key             SMALLINT NOT NULL REFERENCES core.dim_asset (asset_key),
    dividend_per_share    DOUBLE   NOT NULL,
    dividend_source       VARCHAR  NOT NULL,
    prior_close           DOUBLE   NOT NULL,
    dividend_yield_on_ex  DOUBLE   NOT NULL,
    PRIMARY KEY (ex_date, asset_key)
);
INSERT INTO core.fact_dividend
SELECT d.ex_date, a.asset_key, d.dividend_per_share, d.dividend_source, d.prior_close, d.dividend_yield_on_ex
FROM staging.dividends d JOIN core.dim_asset a USING (ticker)
ORDER BY d.ex_date, a.asset_key;

COMMENT ON TABLE core.fact_dividend IS 'Cash distributions per share (after documented corrections). Grain: ex-date x ETF.';

-- ---------------------------------------------------------------- fact_factor_daily / monthly
-- Grain: one row per NYSE session (daily) or calendar month (monthly). Values are decimals.
CREATE TABLE core.fact_factor_daily (
    date     DATE   PRIMARY KEY REFERENCES core.dim_date (date),
    mkt_rf   DOUBLE NOT NULL, smb DOUBLE NOT NULL, hml DOUBLE NOT NULL,
    rmw      DOUBLE NOT NULL, cma DOUBLE NOT NULL, mom DOUBLE NOT NULL,
    rf       DOUBLE NOT NULL, smb_ff3 DOUBLE NOT NULL, hml_ff3 DOUBLE NOT NULL
);
INSERT INTO core.fact_factor_daily
SELECT date, mkt_rf, smb, hml, rmw, cma, mom, rf, smb_ff3, hml_ff3 FROM staging.factors_daily ORDER BY date;

CREATE TABLE core.fact_factor_monthly (
    month_end_date  DATE    PRIMARY KEY REFERENCES core.dim_date (date),
    year_month      VARCHAR NOT NULL UNIQUE,
    mkt_rf   DOUBLE NOT NULL, smb DOUBLE NOT NULL, hml DOUBLE NOT NULL,
    rmw      DOUBLE NOT NULL, cma DOUBLE NOT NULL, mom DOUBLE NOT NULL,
    rf       DOUBLE NOT NULL, smb_ff3 DOUBLE NOT NULL, hml_ff3 DOUBLE NOT NULL
);
INSERT INTO core.fact_factor_monthly
SELECT month_end_date, year_month, mkt_rf, smb, hml, rmw, cma, mom, rf, smb_ff3, hml_ff3
FROM staging.factors_monthly ORDER BY month_end_date;

COMMENT ON TABLE core.fact_factor_daily IS 'Fama-French 5 factors, momentum, risk-free and FF3 SMB/HML (decimals). Grain: session. Ends 2026-10-30.';
COMMENT ON TABLE core.fact_factor_monthly IS 'Monthly factors (decimals). Grain: calendar month; month_end_date = calendar month end. Ends 2026-10.';
COMMENT ON COLUMN core.fact_factor_daily.rf IS 'One-month T-bill return for the day (French library)';

-- ---------------------------------------------------------------- fact_macro_observation
-- Grain: one row per FRED series per observation date (2010-01 .. 2026-11-30).
-- observation_date is not restricted to dim_date (2010-2011 rows are base periods), so it has no FK.
CREATE TABLE core.fact_macro_observation (
    macro_series_key     SMALLINT NOT NULL REFERENCES core.dim_macro_series (macro_series_key),
    observation_date     DATE     NOT NULL,
    period_end           DATE     NOT NULL,
    value_latest         DOUBLE   NOT NULL,
    first_release_value  DOUBLE,
    first_release_date   DATE,
    available_date       DATE,
    availability_basis   VARCHAR  NOT NULL,
    PRIMARY KEY (macro_series_key, observation_date)
);
INSERT INTO core.fact_macro_observation
SELECT s.macro_series_key, o.observation_date, o.period_end, o.value_latest, o.first_release_value,
       o.first_release_date, o.available_date, o.availability_basis
FROM staging.macro_observations o JOIN core.dim_macro_series s USING (series_id)
ORDER BY s.macro_series_key, o.observation_date;

COMMENT ON TABLE core.fact_macro_observation IS 'FRED observations with first-release values and availability dates. Grain: series x observation date.';
COMMENT ON COLUMN core.fact_macro_observation.observation_date IS 'FRED date (monthly/quarterly: period start; weekly: week end; daily: the day)';
COMMENT ON COLUMN core.fact_macro_observation.period_end IS 'End of the period the value describes';
COMMENT ON COLUMN core.fact_macro_observation.value_latest IS 'Latest-vintage (revised) value';
COMMENT ON COLUMN core.fact_macro_observation.first_release_value IS 'Value as first published (ALFRED), where archived';
COMMENT ON COLUMN core.fact_macro_observation.available_date IS 'First date the value may be used (NULL for ex-post USREC)';
COMMENT ON COLUMN core.fact_macro_observation.availability_basis IS 'first_release, typical_lag_estimate or ex_post_label';
