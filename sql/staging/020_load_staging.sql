-- Staging: typed copies of the validated Stage 02 parquet files.
-- {{STAGING}} is replaced by the absolute path of data/staging at build time.
-- Only type normalisation happens here (timestamps -> DATE); values are untouched.

CREATE TABLE staging.dim_date AS
    SELECT * REPLACE (CAST(date AS DATE) AS date)
    FROM read_parquet('{{STAGING}}/dim_date.parquet');

CREATE TABLE staging.dim_asset AS
    SELECT * FROM read_parquet('{{STAGING}}/dim_asset.parquet');

CREATE TABLE staging.prices_daily AS
    SELECT * REPLACE (CAST(date AS DATE) AS date)
    FROM read_parquet('{{STAGING}}/prices_daily.parquet');

CREATE TABLE staging.returns_daily AS
    SELECT * REPLACE (CAST(date AS DATE) AS date)
    FROM read_parquet('{{STAGING}}/returns_daily.parquet');

CREATE TABLE staging.returns_monthly AS
    SELECT * REPLACE (CAST(month_end_date AS DATE) AS month_end_date)
    FROM read_parquet('{{STAGING}}/returns_monthly.parquet');

CREATE TABLE staging.dividends AS
    SELECT * REPLACE (CAST(ex_date AS DATE) AS ex_date)
    FROM read_parquet('{{STAGING}}/dividends.parquet');

CREATE TABLE staging.factors_daily AS
    SELECT * REPLACE (CAST(date AS DATE) AS date)
    FROM read_parquet('{{STAGING}}/factors_daily.parquet');

CREATE TABLE staging.factors_monthly AS
    SELECT * REPLACE (CAST(month_end_date AS DATE) AS month_end_date)
    FROM read_parquet('{{STAGING}}/factors_monthly.parquet');

CREATE TABLE staging.macro_series AS
    SELECT * FROM read_parquet('{{STAGING}}/macro_series.parquet');

CREATE TABLE staging.macro_observations AS
    SELECT * REPLACE (
        CAST(observation_date AS DATE)   AS observation_date,
        CAST(period_end AS DATE)         AS period_end,
        CAST(first_release_date AS DATE) AS first_release_date,
        CAST(available_date AS DATE)     AS available_date)
    FROM read_parquet('{{STAGING}}/macro_observations.parquet');

CREATE TABLE staging.dq_check_results AS
    SELECT * FROM read_parquet('{{STAGING}}/dq_check_results.parquet');

CREATE TABLE staging.dq_missing AS
    SELECT * FROM read_parquet('{{STAGING}}/dq_missing.parquet');

CREATE TABLE staging.dq_coverage AS
    SELECT * REPLACE (CAST("first" AS DATE) AS "first", CAST("last" AS DATE) AS "last")
    FROM read_parquet('{{STAGING}}/dq_coverage.parquet');

CREATE TABLE staging.dq_dividend_crosscheck AS
    SELECT * REPLACE (CAST(ex_date AS DATE) AS ex_date)
    FROM read_parquet('{{STAGING}}/dq_dividend_crosscheck.parquet');

CREATE TABLE staging.build_info AS
    SELECT * FROM read_json_auto('{{STAGING}}/build_info.json');
