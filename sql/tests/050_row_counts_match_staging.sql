-- description: Core row counts equal the Stage 02 staging inputs (nothing added or lost)
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT * FROM (VALUES
    ('dim_date',              (SELECT count(*) FROM core.dim_date),               (SELECT count(*) FROM staging.dim_date)),
    ('dim_asset',             (SELECT count(*) FROM core.dim_asset),              (SELECT count(*) FROM staging.dim_asset)),
    ('dim_macro_series',      (SELECT count(*) FROM core.dim_macro_series),       (SELECT count(*) FROM staging.macro_series)),
    ('fact_price_daily',      (SELECT count(*) FROM core.fact_price_daily),       (SELECT count(*) FROM staging.prices_daily)),
    ('fact_return_daily',     (SELECT count(*) FROM core.fact_return_daily),      (SELECT count(*) FROM staging.returns_daily)),
    ('fact_return_monthly',   (SELECT count(*) FROM core.fact_return_monthly),    (SELECT count(*) FROM staging.returns_monthly)),
    ('fact_dividend',         (SELECT count(*) FROM core.fact_dividend),          (SELECT count(*) FROM staging.dividends)),
    ('fact_factor_daily',     (SELECT count(*) FROM core.fact_factor_daily),      (SELECT count(*) FROM staging.factors_daily)),
    ('fact_factor_monthly',   (SELECT count(*) FROM core.fact_factor_monthly),    (SELECT count(*) FROM staging.factors_monthly)),
    ('fact_macro_observation',(SELECT count(*) FROM core.fact_macro_observation), (SELECT count(*) FROM staging.macro_observations))
) t(table_name, core_rows, staging_rows)
WHERE core_rows <> staging_rows;
