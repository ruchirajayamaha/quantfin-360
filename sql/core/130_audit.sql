-- Audit layer: data-quality results and Stage 02 build lineage.
-- audit.source_snapshot, audit.data_correction and audit.warehouse_build are populated by
-- the Python builder (from manifests, config and run metadata) after this script.

CREATE TABLE audit.dq_check AS
    SELECT dataset, check_id, description, status, metric, detail, run_at_utc FROM staging.dq_check_results;

CREATE TABLE audit.dq_missing AS SELECT * FROM staging.dq_missing;

CREATE TABLE audit.dq_coverage AS
    SELECT dataset, item, frequency, "first" AS first_date, "last" AS last_date, rows AS row_count
    FROM staging.dq_coverage;

CREATE TABLE audit.dq_dividend_crosscheck AS SELECT * FROM staging.dq_dividend_crosscheck;

CREATE TABLE audit.stage02_build AS SELECT * FROM staging.build_info;

CREATE TABLE audit.source_snapshot (
    source          VARCHAR NOT NULL,
    snapshot_id     VARCHAR NOT NULL,
    completed_at    VARCHAR NOT NULL,
    file_count      INTEGER NOT NULL,
    total_bytes     BIGINT  NOT NULL,
    is_pinned       BOOLEAN NOT NULL,
    raw_dir         VARCHAR NOT NULL,
    PRIMARY KEY (source, snapshot_id)
);

CREATE TABLE audit.data_correction (
    correction_id    VARCHAR PRIMARY KEY,
    ticker           VARCHAR NOT NULL,
    date             DATE    NOT NULL,
    field            VARCHAR NOT NULL,
    vendor_value     DOUBLE  NOT NULL,
    corrected_value  DOUBLE  NOT NULL,
    evidence_source  VARCHAR NOT NULL,
    evidence_url     VARCHAR NOT NULL,
    evidence_snapshot VARCHAR NOT NULL,
    verified_on      DATE    NOT NULL
);

CREATE TABLE audit.warehouse_build (
    built_at_utc     VARCHAR NOT NULL,
    git_commit       VARCHAR,
    duckdb_version   VARCHAR NOT NULL,
    sql_files        VARCHAR NOT NULL,
    note             VARCHAR,
    layers           VARCHAR NOT NULL
);

COMMENT ON TABLE audit.dq_check IS 'Stage 02 data-quality check results (PASS/WARN/FAIL/INFO)';
COMMENT ON TABLE audit.dq_missing IS 'Stage 02 missing-data report';
COMMENT ON TABLE audit.dq_coverage IS 'Stage 02 coverage report';
COMMENT ON TABLE audit.dq_dividend_crosscheck IS 'Yahoo distributions vs issuer/exchange references';
COMMENT ON TABLE audit.stage02_build IS 'Stage 02 build metadata (snapshots, commit, row counts)';
COMMENT ON TABLE audit.source_snapshot IS 'Raw snapshot manifests; is_pinned marks the snapshots used by the build';
COMMENT ON TABLE audit.data_correction IS 'Documented vendor-data corrections (config/data_corrections.yaml)';
COMMENT ON TABLE audit.warehouse_build IS 'Warehouse build run metadata';
