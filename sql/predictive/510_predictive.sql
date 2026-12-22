-- Compact Stage 06 layer: volatility forecasts, VaR coverage and the in-sample efficient frontier,
-- computed in Python (src/quantfin/predictive) and loaded from data/predictive ({{PREDICTIVE}}).
-- Methods: docs/predictive/PREDICTIVE_METHODS.md. series_key follows the report rule:
-- asset key, 100 + portfolio key. References to other schemas are checked by sql/tests/303.

CREATE SCHEMA predictive;

CREATE TABLE predictive.dim_forecast_model (
    model_code  VARCHAR  PRIMARY KEY,
    model_name  VARCHAR  NOT NULL UNIQUE,
    sort_order  SMALLINT NOT NULL
);
INSERT INTO predictive.dim_forecast_model SELECT * FROM read_parquet('{{PREDICTIVE}}/dim_forecast_model.parquet');

CREATE TABLE predictive.volatility_forecast (
    series_key           SMALLINT NOT NULL,
    model_code           VARCHAR  NOT NULL REFERENCES predictive.dim_forecast_model (model_code),
    origin_date          DATE     NOT NULL,
    target_start         DATE     NOT NULL,
    target_end           DATE     NOT NULL,
    forecast_volatility  DOUBLE   NOT NULL,
    realised_volatility  DOUBLE   NOT NULL,
    PRIMARY KEY (series_key, model_code, origin_date),
    CHECK (origin_date < target_start AND target_start < target_end)
);
INSERT INTO predictive.volatility_forecast
SELECT series_key, model_code, CAST(origin_date AS DATE), CAST(target_start AS DATE), CAST(target_end AS DATE),
       forecast_volatility, realised_volatility
FROM read_parquet('{{PREDICTIVE}}/volatility_forecast.parquet');

CREATE TABLE predictive.forecast_summary AS SELECT * FROM read_parquet('{{PREDICTIVE}}/forecast_summary.parquet');

CREATE TABLE predictive.var_backtest (
    date        DATE     NOT NULL,
    series_key  SMALLINT NOT NULL,
    var_95      DOUBLE   NOT NULL,
    breach_95   BOOLEAN  NOT NULL,
    var_99      DOUBLE   NOT NULL,
    breach_99   BOOLEAN  NOT NULL,
    PRIMARY KEY (date, series_key)
);
INSERT INTO predictive.var_backtest
SELECT CAST(date AS DATE), series_key, var_95, breach_95, var_99, breach_99
FROM read_parquet('{{PREDICTIVE}}/var_backtest.parquet');

CREATE TABLE predictive.var_summary AS SELECT * FROM read_parquet('{{PREDICTIVE}}/var_summary.parquet');

CREATE TABLE predictive.frontier_portfolio (
    point_key        SMALLINT PRIMARY KEY,
    window_code      VARCHAR  NOT NULL,
    window_label     VARCHAR  NOT NULL,
    basis            VARCHAR  NOT NULL,
    point_type       VARCHAR  NOT NULL,
    point_name       VARCHAR  NOT NULL,
    point_order      SMALLINT NOT NULL,
    expected_return  DOUBLE   NOT NULL,
    volatility       DOUBLE   NOT NULL,
    sharpe_ratio     DOUBLE   NOT NULL,
    UNIQUE (window_code, point_order)
);
INSERT INTO predictive.frontier_portfolio SELECT * FROM read_parquet('{{PREDICTIVE}}/frontier_portfolio.parquet');

CREATE TABLE predictive.frontier_weight (
    point_key  SMALLINT NOT NULL REFERENCES predictive.frontier_portfolio (point_key),
    asset_key  SMALLINT NOT NULL,
    weight     DOUBLE   NOT NULL,
    PRIMARY KEY (point_key, asset_key)
);
INSERT INTO predictive.frontier_weight SELECT * FROM read_parquet('{{PREDICTIVE}}/frontier_weight.parquet');

COMMENT ON TABLE predictive.dim_forecast_model IS 'Volatility forecast models (EWMA and the historical baseline)';
COMMENT ON TABLE predictive.volatility_forecast IS 'Walk-forward volatility forecasts for the next 21 sessions and the realised volatility; non-overlapping targets';
COMMENT ON TABLE predictive.forecast_summary IS 'Python reference: MAE, RMSE and bias per series and model (validation target for DAX)';
COMMENT ON TABLE predictive.var_backtest IS 'One-day-ahead historical VaR from the 252 previous returns, and whether the day''s return was below it';
COMMENT ON TABLE predictive.var_summary IS 'Python reference: breach counts, rates and Kupiec test (validation target for DAX)';
COMMENT ON TABLE predictive.frontier_portfolio IS 'In-sample efficient frontier, single ETFs, and the out-of-sample strategies for comparison';
COMMENT ON TABLE predictive.frontier_weight IS 'Asset weights of the frontier, minimum-variance and maximum-Sharpe portfolios';
COMMENT ON COLUMN predictive.volatility_forecast.origin_date IS 'Last day whose return was used by the forecast';
COMMENT ON COLUMN predictive.volatility_forecast.forecast_volatility IS 'Annualised forecast made at the close of origin_date';
COMMENT ON COLUMN predictive.volatility_forecast.realised_volatility IS 'sqrt(252 x mean squared return) over target_start..target_end';
COMMENT ON COLUMN predictive.frontier_portfolio.basis IS 'In-sample (illustrative) or out-of-sample backtest; the two must not be confused';

-- Power BI exports (reference summaries are validation targets and are not exported)
CREATE VIEW mart.pbi_dim_forecast_model AS SELECT * FROM predictive.dim_forecast_model;
CREATE VIEW mart.pbi_fact_volatility_forecast AS SELECT * FROM predictive.volatility_forecast;
CREATE VIEW mart.pbi_fact_var_backtest AS SELECT * FROM predictive.var_backtest;
CREATE VIEW mart.pbi_dim_frontier_portfolio AS SELECT * FROM predictive.frontier_portfolio;
CREATE VIEW mart.pbi_fact_frontier_weight AS SELECT * FROM predictive.frontier_weight;