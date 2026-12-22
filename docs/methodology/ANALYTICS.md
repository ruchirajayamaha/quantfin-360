# Reference analytics (Stage 04)

Stage 04 computes, in Python, an **independent reference value for every KPI the dashboard will
show**, plus the analytics that DAX should not do (factor regressions, correlation matrices, risk
contributions). In Stage 09 the DAX measures are validated against these values; in Stage 07 the
display tables are imported through Power Query.

Canonical formulas: [METRIC_DEFINITIONS.md](METRIC_DEFINITIONS.md). Configuration:
`config/analytics.yaml` (windows, rolling lengths, VaR levels, reference portfolios, regressions).

## Pipeline and lineage

```
warehouse (core + marts, Stage 03) --read-only--> src/quantfin/analytics/compute.py
      --> data/analytics/*.parquet + _manifest.json (inputs: warehouse build, pinned snapshots; outputs: SHA-256)
      --> sql/analytics/310_analytics.sql loads them into the warehouse schema `analytics`
      --> sql/tests/100-108 re-implement the analytics in SQL and compare (1e-9)
      --> mart.pbi_* views --> data/powerbi/*.csv (contract section `analytics_exports`)
```

```powershell
.\.venv\Scripts\python.exe scripts\run_stage04.py all
```

The analytics layer is built whenever `data/analytics/_manifest.json` exists; the build records its
layers in `audit.warehouse_build.layers`, and the export contract requires the analytics exports
exactly when that layer is built. A full recompute reproduces byte-identical parquet files.

## Outputs

| Table (`analytics.*`) | Rows | Purpose | Exported to Power BI |
|---|---|---|---|
| `dim_portfolio` | 2 | Reference portfolios EW9 (1/9 each) and B6040 (60% SPY / 40% IEF), daily rebalanced | yes |
| `portfolio_weight` | 11 | Target weights | yes |
| `portfolio_return_daily` | 7,498 | Daily portfolio returns (Σ w·r) | yes |
| `analysis_window` | 6 | FULL, REPORTING, Y2020, Y2022, LAST3Y, COVID | yes (`dim_analysis_window`) |
| `metric_reference` | 1,242 | 19 KPIs × 11 series × 6 windows (SPY: 17, no TE/IR vs itself) | no: DAX validation target |
| `drawdown_episode` | 66 | Max drawdown with peak / trough / recovery dates | no: DAX validation target |
| `rolling_reference` | 41,239 | Rolling 63/252 vol, beta, correlation; cumulative return; drawdown | no: DAX validation target |
| `factor_regression_coef` | 252 | FF5+MOM coefficients with Newey-West errors | yes |
| `factor_regression_fit` | 36 | R², annualised alpha, lags | yes |
| `correlation_matrix` | 486 | Pairwise correlations per window | yes |
| `risk_contribution` | 33 | Euler risk contributions of reference portfolios | yes |

KPIs in `metric_reference`: n_returns, total_return, cagr, arithmetic_mean_annualized,
ann_volatility, downside_deviation, sharpe, sortino, max_drawdown, beta, correlation, active_return,
excess_cagr, tracking_error, information_ratio, var_95, es_95, var_99, es_99.

## Verification

| Check | How | Result |
|---|---|---|
| Hand-checked values | 11 unit tests with values worked out by hand (`tests/unit/test_metrics.py`) | pass |
| Independent SQL implementation | `sql/tests/102` recomputes total return, CAGR, volatility, Sharpe, Sortino, VaR 95/99, ES 95, beta, correlation for every window × series in DuckDB | equal to 1e-9 |
| Rolling measures | `sql/tests/103` recomputes rolling vol/beta/correlation with SQL window functions | equal to 1e-9 |
| Portfolios | `sql/tests/101` recomputes Σ w·r; `105` risk contributions sum to realised portfolio vol | 1e-14 / 1e-9 |
| Correlations | `sql/tests/104` recomputes every pair with SQL `corr()` | 1e-9 |
| Regressions | coefficients vs plain least squares (1e-10); Newey-West errors vs a hand-written estimator (1e-10) | pass |
| Integrity | `sql/tests/108` enforces cross-schema keys; analytics-schema PK/FK enforced by DuckDB | pass |
| Negative controls | 5 corruptions, each detected by its SQL test | pass |
| Reproducibility | recompute → byte-identical parquet (SHA-256) | 0 differences |

## Selected reference results (REPORTING window, 2015-01-02 to 2026-11-30)

Figures from `analytics.metric_reference` and `analytics.drawdown_episode`; descriptive, not
investment advice. They become DAX validation targets in Stage 09.

| Series | CAGR | Ann. vol | Sharpe | Max drawdown (peak → trough) | Beta vs SPY |
|---|---|---|---|---|---|
| SPY | 13.1% | 17.6% | 0.67 | −33.7% (2020-02-19 → 2020-03-23) | 1.00 |
| QQQ | 17.7% | 22.2% | 0.75 | −35.1% (2021-12-27 → 2022-11-03) | 1.17 |
| IWM | 8.6% | 22.3% | 0.39 | −41.1% (2018-08-31 → 2020-03-23) | 1.10 |
| EFA | 7.3% | 17.2% | 0.38 | −34.2% (2018-01-26 → 2020-03-23) | 0.83 |
| EEM | 5.8% | 21.3% | 0.27 | −39.8% (2021-02-17 → 2022-10-24) | 0.91 |
| TLT | −0.9% | 14.7% | −0.13 | −48.4% (2020-08-04 → 2023-10-19, not recovered) | −0.14 |
| IEF | 1.1% | 6.5% | −0.12 | −23.9% (2020-08-04 → 2023-10-19, not recovered) | −0.05 |
| GLD | 9.5% | 16.5% | 0.50 | −34.9% (2026-01-29 → 2026-11-20, not recovered) | 0.08 |
| VNQ | 5.4% | 20.1% | 0.26 | −42.4% (2020-02-21 → 2020-03-23) | 0.80 |
| EW9 | 8.4% | 12.3% | 0.54 | −25.8% (2021-11-09 → 2022-10-14) | 0.63 |
| B6040 | 8.6% | 10.5% | 0.64 | −21.0% (2021-12-27 → 2022-10-14) | 0.58 |
