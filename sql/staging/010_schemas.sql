-- QUANTFIN 360 warehouse: schemas
-- staging : typed copies of the Stage 02 parquet datasets (no business logic)
-- core    : star schema (dimensions + facts) with enforced primary/foreign keys
-- audit   : lineage, raw-snapshot provenance, corrections and data-quality results
-- mart    : derived, analysis-ready marts (point-in-time macro, risk-free) and Power BI export views

CREATE SCHEMA staging;
CREATE SCHEMA core;
CREATE SCHEMA audit;
CREATE SCHEMA mart;
