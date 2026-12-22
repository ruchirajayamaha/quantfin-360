-- Core dimensions (conformed). Keys are enforced by PRIMARY KEY / UNIQUE constraints.

-- ---------------------------------------------------------------- dim_date
CREATE TABLE core.dim_date (
    date                      DATE     PRIMARY KEY,
    date_key                  INTEGER  NOT NULL UNIQUE,
    year                      SMALLINT NOT NULL,
    quarter                   TINYINT  NOT NULL,
    month                     TINYINT  NOT NULL,
    month_name                VARCHAR  NOT NULL,
    year_month                VARCHAR  NOT NULL,
    year_quarter              VARCHAR  NOT NULL,
    month_start_date          DATE     NOT NULL,
    month_end_date            DATE     NOT NULL,
    iso_week                  TINYINT  NOT NULL,
    day_of_week               TINYINT  NOT NULL,
    day_name                  VARCHAR  NOT NULL,
    is_trading_day            BOOLEAN  NOT NULL,
    trading_day_index         INTEGER,
    previous_trading_date     DATE,
    is_month_end_trading_day  BOOLEAN  NOT NULL,
    is_reporting_period       BOOLEAN  NOT NULL,
    period_label              VARCHAR  NOT NULL
);

INSERT INTO core.dim_date
WITH s AS (
    SELECT d.*,
           CASE WHEN is_trading_day
                THEN ROW_NUMBER() OVER (PARTITION BY is_trading_day ORDER BY date) END AS trading_day_index
    FROM staging.dim_date d
)
SELECT
    date,
    CAST(strftime(date, '%Y%m%d') AS INTEGER),
    year, quarter, month, month_name, year_month,
    CAST(year AS VARCHAR) || '-Q' || CAST(quarter AS VARCHAR),
    date_trunc('month', date)::DATE,
    last_day(date),
    iso_week, day_of_week, day_name,
    is_trading_day,
    trading_day_index,
    -- last NYSE session strictly before this date (NULL before the first session)
    (SELECT max(p.date) FROM staging.dim_date p WHERE p.is_trading_day AND p.date < s.date),
    is_month_end_trading_day, is_reporting_period, period_label
FROM s
ORDER BY date;

COMMENT ON TABLE core.dim_date IS 'Calendar dimension, one row per day 2012-01-01..2026-11-30, with NYSE trading-day attributes. Marked as the date table in Power BI.';
COMMENT ON COLUMN core.dim_date.date IS 'Calendar date (primary key; relationship key for all facts)';
COMMENT ON COLUMN core.dim_date.date_key IS 'Integer YYYYMMDD surrogate (alternative key)';
COMMENT ON COLUMN core.dim_date.year_month IS 'YYYY-MM label';
COMMENT ON COLUMN core.dim_date.year_quarter IS 'YYYY-Qn label';
COMMENT ON COLUMN core.dim_date.month_start_date IS 'First calendar day of the month';
COMMENT ON COLUMN core.dim_date.month_end_date IS 'Last calendar day of the month';
COMMENT ON COLUMN core.dim_date.day_of_week IS '1 = Monday .. 7 = Sunday';
COMMENT ON COLUMN core.dim_date.is_trading_day IS 'True on NYSE sessions (exchange_calendars XNYS)';
COMMENT ON COLUMN core.dim_date.trading_day_index IS 'Sequential number of the NYSE session (1 = 2012-01-03); NULL on non-trading days. Supports rolling N-session windows in DAX.';
COMMENT ON COLUMN core.dim_date.previous_trading_date IS 'Last NYSE session strictly before this date';
COMMENT ON COLUMN core.dim_date.is_month_end_trading_day IS 'True on the last NYSE session of each month';
COMMENT ON COLUMN core.dim_date.is_reporting_period IS 'True from 2015-01-01 (reporting period); earlier dates are estimation warm-up';
COMMENT ON COLUMN core.dim_date.period_label IS '"Estimation warm-up" (2012-2014) or "Reporting"';

-- ---------------------------------------------------------------- dim_asset
CREATE TABLE core.dim_asset (
    asset_key         SMALLINT PRIMARY KEY,
    ticker            VARCHAR  NOT NULL UNIQUE,
    asset_name        VARCHAR  NOT NULL,
    asset_class       VARCHAR  NOT NULL,
    sub_class         VARCHAR  NOT NULL,
    is_benchmark      BOOLEAN  NOT NULL,
    exchange          VARCHAR,
    currency          VARCHAR  NOT NULL,
    first_trade_date  DATE     NOT NULL,
    sort_order        SMALLINT NOT NULL
);

INSERT INTO core.dim_asset
SELECT asset_key, ticker, name, asset_class, sub_class, is_benchmark, exchange, currency,
       CAST(first_trade_date AS DATE), asset_key
FROM staging.dim_asset
ORDER BY asset_key;

COMMENT ON TABLE core.dim_asset IS 'ETF universe (9 funds). SPY is the benchmark.';
COMMENT ON COLUMN core.dim_asset.asset_key IS 'Surrogate key (config order)';
COMMENT ON COLUMN core.dim_asset.ticker IS 'ETF symbol (natural key)';
COMMENT ON COLUMN core.dim_asset.asset_class IS 'US Equity, International Equity, Fixed Income, Commodities, Real Estate';
COMMENT ON COLUMN core.dim_asset.is_benchmark IS 'True for SPY';
COMMENT ON COLUMN core.dim_asset.exchange IS 'Listing venue reported by Yahoo';
COMMENT ON COLUMN core.dim_asset.first_trade_date IS 'First trading date reported by Yahoo (all before 2012)';
COMMENT ON COLUMN core.dim_asset.sort_order IS 'Display order';

-- ---------------------------------------------------------------- dim_macro_series
CREATE TABLE core.dim_macro_series (
    macro_series_key              SMALLINT PRIMARY KEY,
    series_id                     VARCHAR  NOT NULL UNIQUE,
    title                         VARCHAR  NOT NULL,
    series_group                  VARCHAR  NOT NULL,
    frequency                     VARCHAR  NOT NULL,
    frequency_code                VARCHAR  NOT NULL,
    units                         VARCHAR,
    seasonal_adjustment           VARCHAR,
    availability_rule             VARCHAR  NOT NULL,
    typical_publication_lag_days  DOUBLE,
    is_ex_post                    BOOLEAN  NOT NULL,
    uses_vintage                  BOOLEAN  NOT NULL,
    missing_values_reported       INTEGER  NOT NULL,
    why_included                  VARCHAR  NOT NULL,
    fred_last_updated             VARCHAR,
    source_url                    VARCHAR  NOT NULL,
    notes                         VARCHAR
);

INSERT INTO core.dim_macro_series
SELECT ROW_NUMBER() OVER () AS macro_series_key,
       series_id, title, "group", frequency, frequency_short, units, seasonal_adjustment,
       availability_rule, typical_publication_lag_days, is_ex_post, uses_vintage,
       missing_values_reported, why_included, fred_last_updated, source_url, notes
FROM staging.macro_series;

COMMENT ON TABLE core.dim_macro_series IS 'FRED series catalogue (22 series) with availability rules for point-in-time use.';
COMMENT ON COLUMN core.dim_macro_series.series_id IS 'FRED identifier (natural key)';
COMMENT ON COLUMN core.dim_macro_series.series_group IS 'Rates, Inflation, Risk, Credit, FX, Commodities, Financial Conditions, Labour, Growth, Cycle';
COMMENT ON COLUMN core.dim_macro_series.frequency_code IS 'D, W, M or Q';
COMMENT ON COLUMN core.dim_macro_series.typical_publication_lag_days IS 'Median days from period end to genuine first publication (ALFRED)';
COMMENT ON COLUMN core.dim_macro_series.is_ex_post IS 'True for USREC: NBER recession dates are set after the fact; never usable in real time';
COMMENT ON COLUMN core.dim_macro_series.missing_values_reported IS 'Count of FRED "." values (no observation), dropped in Stage 02';
