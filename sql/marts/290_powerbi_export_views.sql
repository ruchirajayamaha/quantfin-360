-- Power BI export views (one view = one CSV file in data/powerbi/).
-- Design rule (REQUIREMENTS_POWERBI.md, PQ-6): the warehouse delivers clean, keyed tables with
-- technical snake_case names. Report shaping - business-friendly names, data types, removal of
-- audit-only columns, null rules, Merge/Append - is done in Power Query, not here.
-- Facts carry only keys (date, asset_key, macro_series_key) plus measures/attributes.
-- Column lists are frozen in config/powerbi_export_contract.yaml (checked by tests).

CREATE VIEW mart.pbi_dim_date AS SELECT * FROM core.dim_date;
CREATE VIEW mart.pbi_dim_asset AS SELECT * FROM core.dim_asset;
-- FRED notes contain line breaks; they are flattened to single spaces so every CSV record is
-- one physical line (format safety for Power Query; the text itself is unchanged otherwise).
CREATE VIEW mart.pbi_dim_macro_series AS
    SELECT * REPLACE (trim(regexp_replace(notes, '\s*[\r\n]+\s*', ' ', 'g')) AS notes)
    FROM core.dim_macro_series;

CREATE VIEW mart.pbi_fact_price_daily AS SELECT * FROM core.fact_price_daily;
CREATE VIEW mart.pbi_fact_return_daily AS SELECT * FROM core.fact_return_daily;
CREATE VIEW mart.pbi_fact_return_monthly AS SELECT * FROM core.fact_return_monthly;
CREATE VIEW mart.pbi_fact_dividend AS SELECT * FROM core.fact_dividend;
CREATE VIEW mart.pbi_fact_factor_daily AS SELECT * FROM core.fact_factor_daily;
CREATE VIEW mart.pbi_fact_factor_monthly AS SELECT * FROM core.fact_factor_monthly;
CREATE VIEW mart.pbi_fact_macro_observation AS SELECT * FROM core.fact_macro_observation;
CREATE VIEW mart.pbi_fact_macro_daily_pit AS SELECT * FROM mart.macro_daily_pit;
CREATE VIEW mart.pbi_fact_macro_monthly_pit AS SELECT * FROM mart.macro_monthly_pit;
CREATE VIEW mart.pbi_fact_risk_free_daily AS SELECT * FROM mart.risk_free_daily;

CREATE VIEW mart.pbi_dq_check AS SELECT * FROM audit.dq_check;
CREATE VIEW mart.pbi_dq_missing AS SELECT * FROM audit.dq_missing;
CREATE VIEW mart.pbi_dq_coverage AS SELECT * FROM audit.dq_coverage;
CREATE VIEW mart.pbi_dq_dividend_crosscheck AS SELECT * FROM audit.dq_dividend_crosscheck;
CREATE VIEW mart.pbi_audit_source_snapshot AS SELECT * FROM audit.source_snapshot;
CREATE VIEW mart.pbi_audit_data_correction AS SELECT * FROM audit.data_correction;
