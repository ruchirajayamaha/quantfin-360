-- Stage 04 analytics layer: reference analytics computed in Python (src/quantfin/analytics) from
-- this warehouse, loaded from data/analytics/*.parquet ({{ANALYTICS}}). Built only when the
-- analytics manifest exists.
-- Integrity: primary keys and foreign keys WITHIN the analytics schema are enforced by DuckDB.
-- DuckDB does not support foreign keys across schemas, so references to core.dim_asset and
-- core.dim_date are enforced by sql/tests/108_analytics_referential_integrity.sql instead.

CREATE SCHEMA analytics;

-- ---------------------------------------------------------------- portfolios (reference, fixed weights)
CREATE TABLE analytics.dim_portfolio (
    portfolio_key   SMALLINT PRIMARY KEY,
    portfolio_code  VARCHAR  NOT NULL UNIQUE,
    portfolio_name  VARCHAR  NOT NULL,
    portfolio_type  VARCHAR  NOT NULL,
    rebalancing     VARCHAR  NOT NULL
);
INSERT INTO analytics.dim_portfolio SELECT * FROM read_parquet('{{ANALYTICS}}/dim_portfolio.parquet');

CREATE TABLE analytics.portfolio_weight (
    portfolio_key  SMALLINT NOT NULL REFERENCES analytics.dim_portfolio (portfolio_key),
    asset_key      SMALLINT NOT NULL,
    weight         DOUBLE   NOT NULL,
    PRIMARY KEY (portfolio_key, asset_key)
);
INSERT INTO analytics.portfolio_weight SELECT * FROM read_parquet('{{ANALYTICS}}/portfolio_weight.parquet');

CREATE TABLE analytics.portfolio_return_daily (
    date              DATE     NOT NULL,
    portfolio_key     SMALLINT NOT NULL REFERENCES analytics.dim_portfolio (portfolio_key),
    portfolio_return  DOUBLE   NOT NULL,
    PRIMARY KEY (date, portfolio_key)
);
INSERT INTO analytics.portfolio_return_daily
SELECT CAST(date AS DATE), portfolio_key, portfolio_return FROM read_parquet('{{ANALYTICS}}/portfolio_return_daily.parquet');

-- ---------------------------------------------------------------- analysis windows
CREATE TABLE analytics.analysis_window (
    window_code  VARCHAR  PRIMARY KEY,
    start_date   DATE     NOT NULL,
    end_date     DATE     NOT NULL,
    label        VARCHAR  NOT NULL,
    n_sessions   INTEGER  NOT NULL
);
INSERT INTO analytics.analysis_window
SELECT window_code, CAST(start_date AS DATE), CAST(end_date AS DATE), label, n_sessions
FROM read_parquet('{{ANALYTICS}}/validation_window.parquet');

-- ---------------------------------------------------------------- validation targets (for DAX, Stage 09)
CREATE TABLE analytics.metric_reference (
    window_code  VARCHAR NOT NULL REFERENCES analytics.analysis_window (window_code),
    series_code  VARCHAR NOT NULL,
    series_type  VARCHAR NOT NULL,
    metric       VARCHAR NOT NULL,
    value        DOUBLE  NOT NULL,
    PRIMARY KEY (window_code, series_code, metric)
);
INSERT INTO analytics.metric_reference SELECT * FROM read_parquet('{{ANALYTICS}}/metric_reference.parquet');

CREATE TABLE analytics.drawdown_episode (
    window_code    VARCHAR NOT NULL REFERENCES analytics.analysis_window (window_code),
    series_code    VARCHAR NOT NULL,
    max_drawdown   DOUBLE  NOT NULL,
    peak_date      DATE,
    trough_date    DATE,
    recovery_date  DATE,
    PRIMARY KEY (window_code, series_code)
);
INSERT INTO analytics.drawdown_episode
SELECT window_code, series_code, max_drawdown, CAST(peak_date AS DATE), CAST(trough_date AS DATE),
       CAST(recovery_date AS DATE)
FROM read_parquet('{{ANALYTICS}}/drawdown_episode.parquet');

CREATE TABLE analytics.rolling_reference (
    date              DATE    NOT NULL,
    series_code       VARCHAR NOT NULL,
    series_type       VARCHAR NOT NULL,
    rolling_vol_63    DOUBLE, rolling_beta_63  DOUBLE, rolling_corr_63  DOUBLE,
    rolling_vol_252   DOUBLE, rolling_beta_252 DOUBLE, rolling_corr_252 DOUBLE,
    cumulative_return DOUBLE  NOT NULL,
    drawdown          DOUBLE  NOT NULL,
    PRIMARY KEY (date, series_code)
);
INSERT INTO analytics.rolling_reference
SELECT CAST(date AS DATE), series_code, series_type,
       rolling_vol_63, rolling_beta_63, rolling_corr_63, rolling_vol_252, rolling_beta_252, rolling_corr_252,
       cumulative_return, drawdown
FROM read_parquet('{{ANALYTICS}}/rolling_reference.parquet');

-- ---------------------------------------------------------------- factor regressions, correlation, risk contribution
CREATE TABLE analytics.factor_regression_coef (
    asset_key    SMALLINT NOT NULL,
    frequency    VARCHAR  NOT NULL,
    window_code  VARCHAR  NOT NULL REFERENCES analytics.analysis_window (window_code),
    term         VARCHAR  NOT NULL,
    coefficient  DOUBLE   NOT NULL,
    std_error    DOUBLE   NOT NULL,
    t_stat       DOUBLE   NOT NULL,
    p_value      DOUBLE   NOT NULL,
    PRIMARY KEY (asset_key, frequency, window_code, term)
);
INSERT INTO analytics.factor_regression_coef SELECT * FROM read_parquet('{{ANALYTICS}}/factor_regression_coef.parquet');

CREATE TABLE analytics.factor_regression_fit (
    asset_key         SMALLINT NOT NULL,
    frequency         VARCHAR  NOT NULL,
    window_code       VARCHAR  NOT NULL REFERENCES analytics.analysis_window (window_code),
    start_date        DATE     NOT NULL,
    end_date          DATE     NOT NULL,
    n_obs             INTEGER  NOT NULL,
    r_squared         DOUBLE   NOT NULL,
    adj_r_squared     DOUBLE   NOT NULL,
    alpha_annualized  DOUBLE   NOT NULL,
    alpha_t_stat      DOUBLE   NOT NULL,
    nw_lags           INTEGER  NOT NULL,
    PRIMARY KEY (asset_key, frequency, window_code)
);
INSERT INTO analytics.factor_regression_fit
SELECT asset_key, frequency, window_code, CAST(start_date AS DATE), CAST(end_date AS DATE), n_obs,
       r_squared, adj_r_squared, alpha_annualized, alpha_t_stat, nw_lags
FROM read_parquet('{{ANALYTICS}}/factor_regression_fit.parquet');

CREATE TABLE analytics.correlation_matrix (
    window_code   VARCHAR  NOT NULL REFERENCES analytics.analysis_window (window_code),
    asset_key_1   SMALLINT NOT NULL,
    asset_key_2   SMALLINT NOT NULL,
    correlation   DOUBLE   NOT NULL,
    PRIMARY KEY (window_code, asset_key_1, asset_key_2)
);
INSERT INTO analytics.correlation_matrix SELECT * FROM read_parquet('{{ANALYTICS}}/correlation_matrix.parquet');

CREATE TABLE analytics.risk_contribution (
    portfolio_key           SMALLINT NOT NULL REFERENCES analytics.dim_portfolio (portfolio_key),
    window_code             VARCHAR  NOT NULL REFERENCES analytics.analysis_window (window_code),
    asset_key               SMALLINT NOT NULL,
    weight                  DOUBLE   NOT NULL,
    marginal_contribution   DOUBLE   NOT NULL,
    component_contribution  DOUBLE   NOT NULL,
    pct_contribution        DOUBLE   NOT NULL,
    portfolio_volatility    DOUBLE   NOT NULL,
    PRIMARY KEY (portfolio_key, window_code, asset_key)
);
INSERT INTO analytics.risk_contribution SELECT * FROM read_parquet('{{ANALYTICS}}/risk_contribution.parquet');

-- ---------------------------------------------------------------- lineage
CREATE TABLE audit.analytics_run AS
SELECT computed_at_utc, git_commit, config,
       inputs.warehouse_built_at_utc AS input_warehouse_built_at_utc,
       inputs.warehouse_git_commit  AS input_warehouse_git_commit
FROM read_json_auto('{{ANALYTICS}}/_manifest.json');

-- ---------------------------------------------------------------- documentation
COMMENT ON TABLE analytics.dim_portfolio IS 'Fixed-weight reference portfolios (EW9 equal weight, B6040 60/40 SPY/IEF), rebalanced daily. Not optimised (optimisation is Stage 05).';
COMMENT ON TABLE analytics.portfolio_weight IS 'Target weights of the reference portfolios (sum to 1 per portfolio). Grain: portfolio x asset.';
COMMENT ON TABLE analytics.portfolio_return_daily IS 'Daily-rebalanced reference portfolio returns: sum of weight x asset total return. Grain: session x portfolio.';
COMMENT ON TABLE analytics.analysis_window IS 'Named analysis/validation windows (config/analytics.yaml).';
COMMENT ON TABLE analytics.metric_reference IS 'Python reference values of every KPI per window and series (ETFs and reference portfolios): validation targets for the DAX measures (Stage 09). Long format.';
COMMENT ON TABLE analytics.drawdown_episode IS 'Maximum drawdown with peak, trough and recovery dates per window and series (recovery NULL if not recovered in the window).';
COMMENT ON TABLE analytics.rolling_reference IS 'Trailing 63/252-session volatility, beta and correlation vs SPY, cumulative return and drawdown from 2012-01-03: validation targets for the rolling DAX measures.';
COMMENT ON TABLE analytics.factor_regression_coef IS 'Fama-French 5 factors + momentum regression coefficients with Newey-West standard errors. Grain: asset x frequency x window x term.';
COMMENT ON TABLE analytics.factor_regression_fit IS 'Fit statistics of the factor regressions (R2, annualised alpha, Newey-West lags).';
COMMENT ON TABLE analytics.correlation_matrix IS 'Pairwise Pearson correlation of daily total returns per window. Grain: window x asset x asset.';
COMMENT ON TABLE analytics.risk_contribution IS 'Euler risk contribution of each asset to reference-portfolio volatility (annualised); components sum to portfolio volatility.';
COMMENT ON TABLE audit.analytics_run IS 'Stage 04 analytics computation metadata (data/analytics/_manifest.json)';
COMMENT ON COLUMN analytics.metric_reference.metric IS 'Metric name as defined in docs/analytics/METRIC_DEFINITIONS.md';
COMMENT ON COLUMN analytics.risk_contribution.pct_contribution IS 'Share of portfolio volatility (components sum to 1)';
COMMENT ON COLUMN analytics.factor_regression_fit.alpha_annualized IS 'Intercept x 252 (daily) or x 12 (monthly)';

-- ---------------------------------------------------------------- Power BI export views (display tables)
-- Validation targets (metric_reference, drawdown_episode, rolling_reference) are not exported:
-- the dashboard computes those figures with DAX, and Stage 09 validates DAX against them.
CREATE VIEW mart.pbi_dim_portfolio AS SELECT * FROM analytics.dim_portfolio;
CREATE VIEW mart.pbi_dim_analysis_window AS SELECT * FROM analytics.analysis_window;
CREATE VIEW mart.pbi_fact_portfolio_weight AS SELECT * FROM analytics.portfolio_weight;
CREATE VIEW mart.pbi_fact_portfolio_return_daily AS SELECT * FROM analytics.portfolio_return_daily;
CREATE VIEW mart.pbi_fact_factor_regression_coef AS SELECT * FROM analytics.factor_regression_coef;
CREATE VIEW mart.pbi_fact_factor_regression_fit AS SELECT * FROM analytics.factor_regression_fit;
CREATE VIEW mart.pbi_fact_correlation_matrix AS SELECT * FROM analytics.correlation_matrix;
CREATE VIEW mart.pbi_fact_risk_contribution AS SELECT * FROM analytics.risk_contribution;
