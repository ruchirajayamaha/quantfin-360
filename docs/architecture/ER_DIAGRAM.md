# Warehouse ER diagram

Star schema in the `core` schema plus the point-in-time and risk-free marts. Relationships are
**enforced foreign keys** in DuckDB (verified on every build) and are the relationships the Power BI
model will use in Stage 08 (one-to-many, single direction, dimension → fact).

The diagram renders in GitHub, VS Code (Markdown Preview Mermaid support) and most Markdown viewers.

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_PRICE_DAILY : "date"
    DIM_DATE ||--o{ FACT_RETURN_DAILY : "date"
    DIM_DATE ||--o{ FACT_RETURN_MONTHLY : "month_end_date"
    DIM_DATE ||--o{ FACT_DIVIDEND : "ex_date"
    DIM_DATE ||--o| FACT_FACTOR_DAILY : "date"
    DIM_DATE ||--o| FACT_FACTOR_MONTHLY : "month_end_date"
    DIM_DATE ||--o| RISK_FREE_DAILY : "date"
    DIM_DATE ||--o{ MACRO_DAILY_PIT : "date (as-of)"
    DIM_DATE ||--o{ MACRO_MONTHLY_PIT : "date (as-of)"
    DIM_ASSET ||--o{ FACT_PRICE_DAILY : "asset_key"
    DIM_ASSET ||--o{ FACT_RETURN_DAILY : "asset_key"
    DIM_ASSET ||--o{ FACT_RETURN_MONTHLY : "asset_key"
    DIM_ASSET ||--o{ FACT_DIVIDEND : "asset_key"
    DIM_MACRO_SERIES ||--o{ FACT_MACRO_OBSERVATION : "macro_series_key"
    DIM_MACRO_SERIES ||--o{ MACRO_DAILY_PIT : "macro_series_key"
    DIM_MACRO_SERIES ||--o{ MACRO_MONTHLY_PIT : "macro_series_key"

    DIM_DATE {
        date date PK
        int date_key UK
        string year_month
        bool is_trading_day
        int trading_day_index
        date previous_trading_date
        bool is_month_end_trading_day
        bool is_reporting_period
    }
    DIM_ASSET {
        smallint asset_key PK
        string ticker UK
        string asset_class
        string sub_class
        bool is_benchmark
    }
    DIM_MACRO_SERIES {
        smallint macro_series_key PK
        string series_id UK
        string series_group
        string frequency_code
        bool is_ex_post
        double typical_publication_lag_days
    }
    FACT_PRICE_DAILY {
        date date PK, FK
        smallint asset_key PK, FK
        double close
        double adj_close
        bigint volume
        double dividend
        string dividend_source
    }
    FACT_RETURN_DAILY {
        date date PK, FK
        smallint asset_key PK, FK
        double price_return
        double total_return
        double total_return_vendor
        bool is_corrected
    }
    FACT_RETURN_MONTHLY {
        date month_end_date PK, FK
        smallint asset_key PK, FK
        string year_month
        double total_return
    }
    FACT_DIVIDEND {
        date ex_date PK, FK
        smallint asset_key PK, FK
        double dividend_per_share
        double dividend_yield_on_ex
    }
    FACT_FACTOR_DAILY {
        date date PK, FK
        double mkt_rf
        double smb
        double hml
        double rmw
        double cma
        double mom
        double rf
    }
    FACT_FACTOR_MONTHLY {
        date month_end_date PK, FK
        string year_month UK
        double mkt_rf
        double rf
    }
    FACT_MACRO_OBSERVATION {
        smallint macro_series_key PK, FK
        date observation_date PK
        date period_end
        double value_latest
        double first_release_value
        date available_date
        string availability_basis
    }
    MACRO_DAILY_PIT {
        date date
        smallint macro_series_key
        date observation_date
        date available_date
        double value_pit
        string value_vintage
    }
    MACRO_MONTHLY_PIT {
        date date
        smallint macro_series_key
        double value_pit
    }
    RISK_FREE_DAILY {
        date date
        double dtb3_percent
        double rf_daily
        double rf_daily_french
    }
```

## Analytics layer (Stage 04)

Keys to `core` dimensions are validated by `sql/tests/108` (DuckDB does not support foreign keys
across schemas); keys inside the `analytics` schema are enforced foreign keys.

```mermaid
erDiagram
    DIM_PORTFOLIO ||--o{ PORTFOLIO_WEIGHT : "portfolio_key"
    DIM_PORTFOLIO ||--o{ PORTFOLIO_RETURN_DAILY : "portfolio_key"
    DIM_PORTFOLIO ||--o{ RISK_CONTRIBUTION : "portfolio_key"
    DIM_ASSET ||--o{ PORTFOLIO_WEIGHT : "asset_key (tested)"
    DIM_ASSET ||--o{ FACTOR_REGRESSION_COEF : "asset_key (tested)"
    DIM_ASSET ||--o{ FACTOR_REGRESSION_FIT : "asset_key (tested)"
    DIM_ASSET ||--o{ CORRELATION_MATRIX : "asset_key_1 / asset_key_2 (tested)"
    DIM_ASSET ||--o{ RISK_CONTRIBUTION : "asset_key (tested)"
    DIM_DATE ||--o{ PORTFOLIO_RETURN_DAILY : "date (tested)"
    ANALYSIS_WINDOW ||--o{ CORRELATION_MATRIX : "window_code"
    ANALYSIS_WINDOW ||--o{ RISK_CONTRIBUTION : "window_code"
    ANALYSIS_WINDOW ||--o{ FACTOR_REGRESSION_COEF : "window_code"
    ANALYSIS_WINDOW ||--o{ FACTOR_REGRESSION_FIT : "window_code"
    ANALYSIS_WINDOW ||--o{ METRIC_REFERENCE : "window_code"

    DIM_PORTFOLIO {
        smallint portfolio_key PK
        string portfolio_code UK
        string portfolio_name
        string rebalancing
    }
    PORTFOLIO_WEIGHT {
        smallint portfolio_key PK, FK
        smallint asset_key PK
        double weight
    }
    PORTFOLIO_RETURN_DAILY {
        date date PK
        smallint portfolio_key PK, FK
        double portfolio_return
    }
    ANALYSIS_WINDOW {
        string window_code PK
        date start_date
        date end_date
        string label
    }
    FACTOR_REGRESSION_COEF {
        smallint asset_key PK
        string frequency PK
        string window_code PK, FK
        string term PK
        double coefficient
        double std_error
    }
    FACTOR_REGRESSION_FIT {
        smallint asset_key PK
        string frequency PK
        string window_code PK, FK
        double r_squared
        double alpha_annualized
    }
    CORRELATION_MATRIX {
        string window_code PK, FK
        smallint asset_key_1 PK
        smallint asset_key_2 PK
        double correlation
    }
    RISK_CONTRIBUTION {
        smallint portfolio_key PK, FK
        string window_code PK, FK
        smallint asset_key PK
        double component_contribution
        double pct_contribution
    }
    METRIC_REFERENCE {
        string window_code PK, FK
        string series_code PK
        string metric PK
        double value
    }
```

## Backtest layer (Stage 05)

Keys to `core` are validated by `sql/tests/207`; keys inside `backtest` are enforced foreign keys
(including the composite key from target weights to rebalances).

```mermaid
erDiagram
    DIM_STRATEGY ||--o{ STRATEGY_REBALANCE : "strategy_key"
    STRATEGY_REBALANCE ||--o{ STRATEGY_TARGET_WEIGHT : "strategy_key, signal_date"
    DIM_STRATEGY ||--o{ STRATEGY_RETURN_DAILY : "strategy_key"
    DIM_STRATEGY ||--o{ STRATEGY_WEIGHT_MONTH_END : "strategy_key"
    STRESS_PERIOD ||--o{ STRATEGY_STRESS_RESULT : "stress_code"
    DIM_ASSET ||--o{ STRATEGY_TARGET_WEIGHT : "asset_key (tested)"
    DIM_ASSET ||--o{ STRATEGY_WEIGHT_MONTH_END : "asset_key (tested)"
    DIM_DATE ||--o{ STRATEGY_RETURN_DAILY : "date (tested)"
    DIM_DATE ||--o{ STRATEGY_WEIGHT_MONTH_END : "date (tested)"

    DIM_STRATEGY {
        smallint strategy_key PK
        string strategy_code UK
        string family
        string method
        double max_weight
    }
    STRATEGY_REBALANCE {
        smallint strategy_key PK, FK
        date signal_date PK
        date execution_date
        date est_window_start
        date est_window_end
        double turnover
        double cost
        bool cap_binding
    }
    STRATEGY_TARGET_WEIGHT {
        smallint strategy_key PK, FK
        date signal_date PK, FK
        smallint asset_key PK
        double target_weight
        double ex_ante_risk_contribution
    }
    STRATEGY_RETURN_DAILY {
        date date PK
        smallint strategy_key PK, FK
        double gross_return
        double turnover
        double cost
        double net_return
    }
    STRATEGY_WEIGHT_MONTH_END {
        date date PK
        smallint strategy_key PK, FK
        smallint asset_key PK
        double weight
    }
    STRESS_PERIOD {
        string stress_code PK
        string series
        date peak_date
        date trough_date
        double depth
    }
    STRATEGY_STRESS_RESULT {
        string stress_code PK, FK
        string series_code PK
        double total_return
        double max_drawdown
    }
```

Notes
- `FACT_MACRO_OBSERVATION.observation_date` has no foreign key to `DIM_DATE` on purpose:
  2010-2011 observations are base periods for year-over-year changes and lie before the date
  dimension. Power Query filters them out of the reporting model where they are not needed.
- `MACRO_*_PIT` and `RISK_FREE_DAILY` are marts (tables built from core); their keys are unique
  (tested) but declared as plain columns, because marts are rebuilt, not loaded transactionally.
- Factor tables have one row per date (one-to-zero-or-one with `DIM_DATE`); they are facts at the
  date grain with no asset dimension.
- Audit tables (`audit.*`) are lineage/data-quality tables and are not part of the star schema.
