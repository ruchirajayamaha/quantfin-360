-- Stage 05 backtest layer: walk-forward strategy results computed in Python (src/quantfin/backtest)
-- from this warehouse, loaded from data/backtest/*.parquet ({{BACKTEST}}). Built only when the
-- backtest manifest exists. Specification: docs/backtest/BACKTEST_SPEC.md.
-- Integrity: keys within the backtest schema are enforced by DuckDB; references to core
-- dimensions (asset_key, dates) are enforced by sql/tests/207_backtest_referential_integrity.sql
-- (DuckDB does not support foreign keys across schemas).

CREATE SCHEMA backtest;

CREATE TABLE backtest.dim_strategy (
    strategy_key              SMALLINT PRIMARY KEY,
    strategy_code             VARCHAR  NOT NULL UNIQUE,
    strategy_name             VARCHAR  NOT NULL,
    family                    VARCHAR  NOT NULL,
    method                    VARCHAR  NOT NULL,
    rebalancing               VARCHAR  NOT NULL,
    estimation_window_months  SMALLINT NOT NULL,
    execution_lag_sessions    SMALLINT NOT NULL,
    transaction_cost_bps      DOUBLE   NOT NULL,
    max_weight                DOUBLE,
    covariance                VARCHAR,
    expected_returns          VARCHAR
);
INSERT INTO backtest.dim_strategy SELECT * FROM read_parquet('{{BACKTEST}}/dim_strategy.parquet');

CREATE TABLE backtest.strategy_rebalance (
    strategy_key        SMALLINT NOT NULL REFERENCES backtest.dim_strategy (strategy_key),
    signal_date         DATE     NOT NULL,
    execution_date      DATE     NOT NULL,
    est_window_start    DATE     NOT NULL,
    est_window_end      DATE     NOT NULL,
    n_obs               INTEGER  NOT NULL,
    turnover            DOUBLE   NOT NULL,
    cost                DOUBLE   NOT NULL,
    optimizer_success   BOOLEAN  NOT NULL,
    optimizer_message   VARCHAR  NOT NULL,
    fallback_used       BOOLEAN  NOT NULL,
    cap_binding         BOOLEAN  NOT NULL,
    lw_shrinkage        DOUBLE,
    bayes_stein_phi     DOUBLE,
    ex_ante_volatility  DOUBLE   NOT NULL,
    PRIMARY KEY (strategy_key, signal_date)
);
INSERT INTO backtest.strategy_rebalance
SELECT strategy_key, CAST(signal_date AS DATE), CAST(execution_date AS DATE), CAST(est_window_start AS DATE),
       CAST(est_window_end AS DATE), n_obs, turnover, cost, optimizer_success, optimizer_message, fallback_used,
       cap_binding, lw_shrinkage, bayes_stein_phi, ex_ante_volatility
FROM read_parquet('{{BACKTEST}}/strategy_rebalance.parquet');

CREATE TABLE backtest.strategy_target_weight (
    strategy_key               SMALLINT NOT NULL,
    signal_date                DATE     NOT NULL,
    asset_key                  SMALLINT NOT NULL,
    target_weight              DOUBLE   NOT NULL,
    ex_ante_risk_contribution  DOUBLE   NOT NULL,
    PRIMARY KEY (strategy_key, signal_date, asset_key),
    FOREIGN KEY (strategy_key, signal_date) REFERENCES backtest.strategy_rebalance (strategy_key, signal_date)
);
INSERT INTO backtest.strategy_target_weight
SELECT strategy_key, CAST(signal_date AS DATE), asset_key, target_weight, ex_ante_risk_contribution
FROM read_parquet('{{BACKTEST}}/strategy_target_weight.parquet');

CREATE TABLE backtest.strategy_return_daily (
    date          DATE     NOT NULL,
    strategy_key  SMALLINT NOT NULL REFERENCES backtest.dim_strategy (strategy_key),
    gross_return  DOUBLE   NOT NULL,
    turnover      DOUBLE   NOT NULL,
    cost          DOUBLE   NOT NULL,
    net_return    DOUBLE   NOT NULL,
    PRIMARY KEY (date, strategy_key)
);
INSERT INTO backtest.strategy_return_daily
SELECT CAST(date AS DATE), strategy_key, gross_return, turnover, cost, net_return
FROM read_parquet('{{BACKTEST}}/strategy_return_daily.parquet');

CREATE TABLE backtest.strategy_weight_month_end (
    date          DATE     NOT NULL,
    strategy_key  SMALLINT NOT NULL REFERENCES backtest.dim_strategy (strategy_key),
    asset_key     SMALLINT NOT NULL,
    weight        DOUBLE   NOT NULL,
    PRIMARY KEY (date, strategy_key, asset_key)
);
INSERT INTO backtest.strategy_weight_month_end
SELECT CAST(date AS DATE), strategy_key, asset_key, weight FROM read_parquet('{{BACKTEST}}/strategy_weight_month_end.parquet');

CREATE TABLE backtest.strategy_metric (
    window_code  VARCHAR NOT NULL,
    series_code  VARCHAR NOT NULL,
    metric       VARCHAR NOT NULL,
    value        DOUBLE  NOT NULL,
    PRIMARY KEY (window_code, series_code, metric)
);
INSERT INTO backtest.strategy_metric SELECT * FROM read_parquet('{{BACKTEST}}/strategy_metric.parquet');

CREATE TABLE backtest.stress_period (
    stress_code    VARCHAR PRIMARY KEY,
    stress_type    VARCHAR NOT NULL,
    label          VARCHAR NOT NULL,
    series         VARCHAR NOT NULL,
    peak_date      DATE    NOT NULL,
    trough_date    DATE    NOT NULL,
    recovery_date  DATE,
    depth          DOUBLE  NOT NULL
);
INSERT INTO backtest.stress_period
SELECT stress_code, stress_type, label, series, CAST(peak_date AS DATE), CAST(trough_date AS DATE),
       CAST(recovery_date AS DATE), depth
FROM read_parquet('{{BACKTEST}}/stress_period.parquet');

CREATE TABLE backtest.strategy_stress_result (
    stress_code   VARCHAR NOT NULL REFERENCES backtest.stress_period (stress_code),
    series_code   VARCHAR NOT NULL,
    total_return  DOUBLE  NOT NULL,
    max_drawdown  DOUBLE  NOT NULL,
    n_sessions    INTEGER NOT NULL,
    PRIMARY KEY (stress_code, series_code)
);
INSERT INTO backtest.strategy_stress_result SELECT * FROM read_parquet('{{BACKTEST}}/strategy_stress_result.parquet');

CREATE TABLE audit.backtest_run AS
SELECT computed_at_utc, git_commit, backtest_window,
       inputs.warehouse_built_at_utc AS input_warehouse_built_at_utc,
       inputs.warehouse_layers       AS input_warehouse_layers,
       to_json(assumptions)          AS assumptions_json
FROM read_json_auto('{{BACKTEST}}/_manifest.json');

-- ---------------------------------------------------------------- documentation
COMMENT ON TABLE backtest.dim_strategy IS 'Six walk-forward strategies (S6040, SEW, SIV, SMV, SMS, SRP) with their approved assumptions (monthly, 36-month window, t+1 session execution, 10 bp one-way cost).';
COMMENT ON TABLE backtest.strategy_rebalance IS 'One row per strategy and month-end signal: estimation window, execution date, turnover, cost, solver status, fallback and cap flags, shrinkage intensities, ex-ante volatility.';
COMMENT ON TABLE backtest.strategy_target_weight IS 'Target weights decided at each signal date (executed the next session) with ex-ante risk contribution shares. Grain: strategy x signal x asset.';
COMMENT ON TABLE backtest.strategy_return_daily IS 'Daily strategy returns: gross (drifted weights), turnover and cost on execution days, net = (1 + gross)(1 - cost) - 1. Grain: session x strategy. Common inception at the close of 2015-01-02: returns start 2015-01-05, and the first return also carries the 10 bp formation cost (turnover 1).';
COMMENT ON TABLE backtest.strategy_weight_month_end IS 'End-of-day (post-trade, drifted) weights on month-end sessions. Grain: month-end x strategy x asset.';
COMMENT ON TABLE backtest.strategy_metric IS 'Python reference KPIs of strategies (net of costs) and SPY (cost-free market-index benchmark) over the BACKTEST window 2015-01-05..2026-11-30, measured from the common inception at the close of 2015-01-02 (Stage 04 definitions): validation targets for DAX.';
COMMENT ON TABLE backtest.stress_period IS 'Stress episodes found from the data: SPY and IEF peak-to-trough drawdowns beyond -10% inside the backtest window.';
COMMENT ON TABLE backtest.strategy_stress_result IS 'Total return and maximum drawdown of each strategy and SPY from the close of the peak date to the close of the trough date.';
COMMENT ON TABLE audit.backtest_run IS 'Stage 05 backtest run metadata (data/backtest/_manifest.json) including the approved assumptions';

-- ---------------------------------------------------------------- Power BI export views
-- strategy_metric and strategy_stress_result are validation targets (computed with DAX in the report).
CREATE VIEW mart.pbi_dim_strategy AS SELECT * FROM backtest.dim_strategy;
CREATE VIEW mart.pbi_dim_stress_period AS SELECT * FROM backtest.stress_period;
CREATE VIEW mart.pbi_fact_strategy_return_daily AS SELECT * FROM backtest.strategy_return_daily;
CREATE VIEW mart.pbi_fact_strategy_weight_month_end AS SELECT * FROM backtest.strategy_weight_month_end;
CREATE VIEW mart.pbi_fact_strategy_rebalance AS SELECT * FROM backtest.strategy_rebalance;
CREATE VIEW mart.pbi_fact_strategy_target_weight AS SELECT * FROM backtest.strategy_target_weight;
