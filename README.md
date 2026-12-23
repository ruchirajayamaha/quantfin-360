<div align="center">

<img src="assets/branding/banner.svg" alt="QUANTFIN 360 — Financial Data Science & Portfolio Intelligence Platform" width="100%"/>

<br/>

[![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%2F%20TMDL-F2C811?style=flat-square&logo=powerbi&logoColor=F2C811)](powerbi/README.md)
[![DAX](https://img.shields.io/badge/DAX-106%20Measures-0E7490?style=flat-square)](#power-bi-implementation)
[![Power Query](https://img.shields.io/badge/Power%20Query-47%20Queries-14B8A6?style=flat-square)](#power-bi-implementation)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](src/quantfin/)
[![SQL](https://img.shields.io/badge/SQL-46%20Data%20Tests-1E3A5F?style=flat-square)](sql/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Star%20Schema-FFF000?style=flat-square&logo=duckdb&logoColor=FFF000)](docs/architecture/WAREHOUSE.md)
[![Pandas](https://img.shields.io/badge/Pandas-Data%20Engineering-150458?style=flat-square&logo=pandas&logoColor=white)](src/quantfin/)
[![NumPy](https://img.shields.io/badge/NumPy-Numerical%20Core-013243?style=flat-square&logo=numpy&logoColor=white)](src/quantfin/)
[![SciPy](https://img.shields.io/badge/SciPy-SLSQP%20Optimization-8CAAE6?style=flat-square&logo=scipy&logoColor=8CAAE6)](src/quantfin/backtest/)
[![Statsmodels](https://img.shields.io/badge/Statsmodels-Newey--West%20HAC-0F766E?style=flat-square)](src/quantfin/analytics/)

**End-to-end quantitative finance, risk analytics, walk-forward portfolio optimization, and interactive Power BI intelligence — built on reproducible Python, a DuckDB/SQL star-schema warehouse, and a validated 106-measure DAX semantic layer.**

[Dashboard Gallery](#dashboard-gallery) · [Key Findings](#key-analytical-findings) · [Architecture](#technical-architecture) · [Datasets](#datasets--data-transparency) · [Power BI Layer](#power-bi-implementation) · [Methodology](#quantitative-methodology) · [Reproduce Locally](#reproducing-the-project)

</div>

---

## Dashboard Preview

<div align="center">
  <img src="assets/screenshots/01_market_intelligence.jpg" alt="QUANTFIN 360 — Market Intelligence Page" width="96%"/>
  <br/>
  <sub><i>Page 1 of 6 — Market Intelligence: multi-asset growth, return rankings, correlation structure, and point-in-time FRED macro backdrop (2015-01-02 to 2026-11-30).</i></sub>
</div>

> **Data and licensing:** This repository publishes the **actual project datasets** wherever provider terms allow it: 22 of the 38 Power BI input CSV files in full, plus the analytical outputs, all identical to the originals. Raw provider data, files that could be turned back into it, the DuckDB file, `cache.abf`, and populated `.pbix` files are not included. See [Datasets & Data Transparency](#datasets--data-transparency) and the [Data Catalogue](docs/data-dictionary/DATA_CATALOGUE.md).

---

## Project at a Glance

| Component | Verified Specification |
|---|---|
| **ETF Universe** | **9 ETFs** — `SPY`, `QQQ`, `IWM`, `EFA`, `EEM`, `TLT`, `IEF`, `GLD`, `VNQ` (benchmark: `SPY`) |
| **Macroeconomic Coverage** | **22 FRED / ALFRED indicators** (21 real-time with first-release vintage dates + 1 ex-post `USREC`) |
| **Factor Data** | Kenneth French **FF3, FF5, Momentum & RF** (daily & monthly, Newey-West HAC regressions) |
| **Portfolio Strategies** | **6 walk-forward strategies** (`60/40`, `Equal Weight`, `Inverse Volatility`, `Min Variance`, `Max Sharpe`, `Risk Parity`) + **2 fixed reference portfolios** (`EW9`, `B6040`) |
| **Historical Data Window** | `2012-01-03` to `2026-11-30` (3,749 NYSE sessions; 2012–2014 warm-up only) |
| **Reporting Windows** | Asset/reference pages: `2015-01-02` to `2026-11-30` (2,995 sessions) · Strategy comparisons: `2015-01-05` to `2026-11-30` (2,994 sessions) |
| **Power Query Layer** | **47 queries** (32 loaded tables + 15 helper queries: 2 parameters, `fnLoadCsv`, 12 staging queries) |
| **Semantic Model** | **32 tables** (9 dimensions · 18 facts · 5 standalone DQ/audit tables) · **40 active 1:\* single-direction relationships** |
| **DAX Layer** | **106 measures** (94 visible across 10 display folders + 12 hidden helpers; 0 calculated columns) |
| **Report Design** | **6 main pages** · 2 report-page tooltips · 1 drill-through page · 6 reset bookmarks · custom dark-navy theme |
| **Automated Validation** | **264 pytest tests** (local full suite) · **46 SQL data tests** · **80 DQ checks** (69 PASS, 3 WARN, 0 FAIL, 8 INFO) |
| **Numerical Reconciliation** | Python vs SQL within `1e-9` · **39,700 DAX regression checks, 0 numeric differences** (`max diff ~4e-14` vs Python) |

---

## Business and Research Questions

1. **Multi-Asset Performance:** How have equities, sovereign bonds, gold, and REITs performed across expanding, tightening, and crisis regimes, and how stable are cross-asset correlations?
2. **Diversification vs Risk Concentration:** How much does capital allocation diverge from true *risk contribution* inside a classic 60/40 portfolio?
3. **Strategy Effectiveness After Costs:** Do optimisation-based strategies outperform simple benchmarks (`60/40` or `SPY`) once realistic turnover and transaction costs are charged?
4. **Volatility Forecasting:** Does an exponentially weighted moving average (`EWMA`, λ = 0.94) forecast next-month realised volatility more accurately than a 63-day historical baseline, and is any gain statistically significant?
5. **Risk Estimate Reliability:** Are standard 252-day historical `VaR 95%` and `VaR 99%` limits properly calibrated when stress clusters occur?
6. **Hindsight vs Reality:** How wide is the gap between an *in-sample* efficient frontier and an *out-of-sample* walk-forward optimiser constrained by estimation error, weight caps, and trading costs?

---

## Key Analytical Findings

All figures below come directly from the validated pipeline and Power BI semantic model. Past performance does not predict future results, and nothing here constitutes investment advice.

| Finding | Verified Result | Period & Key Disclosure |
|---|---|---|
| **60/40 capital vs risk share** | In the 60/40 reference portfolio (`60% SPY / 40% IEF`, daily rebalanced, no costs), SPY represents **60%** of capital but drives **97.4%** of portfolio variance (97.38%). | `2015-01-02 → 2026-11-30` (2,995 sessions). Regime-dependent: **88.9%** in 2022 (`ρ = +0.19`), **105.9%** in 2020 (`ρ = −0.51`, negative risk share for `IEF`). |
| **EWMA vs historical volatility** | `EWMA (λ = 0.94)` achieved lower MAE than the 63-day baseline on all 11 series — pooled MAE **4.39 vs 4.69 pts** (~6% lower) and RMSE **7.78 vs 8.39 pts** (~7% lower); SPY MAE **5.55 vs 5.99 pts** (−7.4%). | 142 non-overlapping 21-session forecasts/series (`2015-01-05 → 2026-11-11`). Paired `t = −1.3` across all series — **consistent, not statistically significant**. Both models react *after* shocks rather than predicting crashes. |
| **Historical VaR coverage** | Rolling 252-day `VaR 95%` passed Kupiec coverage (`p ≥ 0.05`) for **7 of 11** series. `VaR 99%` failed for **9 of 11** series — always due to *too many* breaches (SPY: 52 breaches, **1.74%**, `p = 0.0002`). | `2015-01-05 → 2026-11-30` (2,994 days). Slow adaptation drives clustering: for SPY, a breach followed a breach **16%** of the time vs **5%** otherwise. |
| **In-sample vs walk-forward Sharpe** | The hindsight in-sample Max Sharpe portfolio reached **0.86** (`40% QQQ, 40% GLD, 20% SPY`). Out-of-sample walk-forward Max Sharpe (after 10 bp costs) achieved **0.58**. | `2015-01-05 → 2026-11-30` (2,994 sessions). Plain 60/40 strategy: **0.64**; cost-free SPY benchmark: **0.67**. Over Last 3 Years (`2023-12-01 → 2026-11-30`), Min Variance (**1.05**) and Max Sharpe (**1.04**) beat SPY (**0.89**), too short a window to claim skill. |
| **Crisis regime behaviour** | In **COVID 2020** (`2020-02-19 → 2020-03-23`), SPY fell **−33.7%** vs Max Sharpe **−4.0%** and Min Variance **−7.2%**. In **2022** (`2022-01-03 → 2022-10-12`), stocks and bonds fell together: every strategy lost **−19.8% to −25.0%** vs SPY **−24.5%**. | During the **Bonds 20-23** rate shock (`IEF` peak `2020-08-04 → 2023-10-19`, not recovered by `2026-11-30`), SPY gained **+35.6%** while Min Variance lost **−14.6%** and Risk Parity **−13.6%**. |
| **Turnover & transaction costs** | Active optimisation incurs material drag at 10 bp one-way: Max Sharpe turned over **259.1%/yr** (**0.281%/yr** cost drag) vs **30.1%/yr** (**0.033%/yr**) for 60/40. | Monthly rebalancing, 36-month estimation window, 1-session execution lag, initial 10 bp formation cost booked in first return. `SPY` is a cost-free buy-and-hold benchmark. |

---

## Dashboard Gallery

Six 16:9 report pages (`1600 × 900`) built on a consistent dark-navy grid (`#0B1220` canvas, `#131F32` cards, `#22D3EE` cyan accent, colour-blind-safe series palette). Every page includes a dynamic period header, KPI strip, live slicer-driven insight sentence, reset-filters bookmark, and navigation rail.

### 01. Market Intelligence
> *How did nine ETFs perform, how do they move together, and what is the macroeconomic backdrop?*

![Market Intelligence](assets/screenshots/01_market_intelligence.jpg)

- **Key Metrics:** Total Return, Value of \$10,000, CAGR, Annualized Volatility, Sharpe Ratio, Maximum Drawdown.
- **Analytical Insight:** Over `2015-01-02 → 2026-11-30`, US growth equities dominated (`QQQ +596%`, `SPY +333%`), while long Treasuries lagged (`TLT −10%`). Bond-equity correlation stayed mildly negative (`SPY–TLT −0.17`, `SPY–IEF −0.14`), forming a clear block structure against equities (`SPY–QQQ 0.93`).

---

### 02. Portfolio Analytics
> *What did a portfolio earn, how did it compare with SPY, and which holdings drove return?*

![Portfolio Analytics](assets/screenshots/02_portfolio_analytics.jpg)

- **Key Metrics:** Portfolio Return, Value of \$10,000, SPY Return, Difference vs SPY (`pp`), CAGR, Sharpe Ratio.
- **Analytical Insight:** The 60/40 reference portfolio turned \$10,000 into **\$26,773** vs **\$43,276** for SPY (`−165.03 pp`), while cutting volatility by 40% (`10.5%` vs `17.6%`). Of its `8.84%` arithmetic annual return, `SPY` contributed **8.33 pp** and `IEF` **0.51 pp**.

---

### 03. Risk Intelligence
> *How much could be lost, how does risk evolve over time, and where does portfolio risk actually come from?*

![Risk Intelligence](assets/screenshots/03_risk_intelligence.jpg)

- **Key Metrics:** Annualized Volatility, Maximum Drawdown, Historical VaR 95%, Expected Shortfall 95%, Beta vs SPY, Asset Risk Share.
- **Analytical Insight:** `SPY` drives **97%** of realized risk in 60/40 despite holding 60% of capital, because its volatility is 2.7× `IEF` (`17.6%` vs `6.5%`). Rolling 252-day beta drifted from ~`0.50` to `0.69`, and `TLT` experienced a deeper standalone drawdown (`−48.35%`) than `SPY` (`−33.72%`).

---

### 04. Predictive Analytics
> *Can next month's volatility be forecast, and are historical daily loss limits well calibrated?*

![Predictive Analytics](assets/screenshots/04_predictive_analytics.jpg)

- **Key Metrics:** EWMA Forecast (avg), 63-Day Baseline (avg), Realized Volatility (next 21 sessions), Forecast MAE (`pts`), Forecast RMSE (`pts`), Kupiec p-Value & Test Result.
- **Analytical Insight:** For `SPY`, `EWMA (λ = 0.94)` averaged `5.55 pts` MAE vs `5.99 pts` for the 63-day baseline (`−7.4%`), yet lags sudden crashes (e.g., March 2020 spike). Historical 99% VaR failed Kupiec coverage across 9 of 11 series (`p < 0.05`).

---

### 05. Portfolio Optimization
> *Which mixes would have achieved the best risk-return balance with hindsight — and how does reality compare?*

![Portfolio Optimization](assets/screenshots/05_portfolio_optimization.jpg)

- **Key Metrics:** In-Sample Min Variance & Max Sharpe (Return, Volatility, Sharpe Ratio), Ledoit-Wolf Frontier Points, Optimal Weights (capped at 40%).
- **Analytical Insight:** Keeping the *Illustrative, In-sample* frontier physically separated from the *Walk-forward strategies* table exposes overfitting directly: hindsight Max Sharpe hit **0.86**, whereas out-of-sample Max Sharpe after costs delivered **0.58** over the exact same dates.

---

### 06. Strategy & Backtesting
> *Which rule-based strategy worked after trading costs across normal markets and stress episodes?*

![Strategy & Backtesting](assets/screenshots/06_strategy_backtesting.jpg)

- **Key Metrics:** Value of \$10,000, CAGR, Sharpe Ratio, Maximum Drawdown, Annualized Turnover, Annual Cost Drag, Stress-Period Matrix (`2015-16` through `Bonds 20-23` and `Late 2026`).
- **Analytical Insight:** Over `2015-01-05 → 2026-11-30`, no diversified strategy outperformed cost-free `SPY` (`0.67` Sharpe) — plain `60/40` ranked second (`0.64`, **\$26,331**). Active `Max Sharpe` (`0.58`, **\$25,872**) suffered **259.1%** annual turnover (`0.281%/yr` cost drag) yet protected strongly during COVID 2020 (`−4.0%`).

---

<details>
<summary><b>Interactive Features: Report-Page Hover Tooltip &amp; Drill-Through Detail</b></summary>
<br/>

| Stress-Period Hover Tooltip | Series Drill-Through Page (`Series Detail`) |
|---|---|
| ![Stress-period hover tooltip](assets/screenshots/07_stress_tooltip.jpg) | ![Series Detail drill-through](assets/screenshots/08_drill_through_detail.jpg) |
| Hovering over any cell of the stress-period matrix triggers the hidden **Stress tooltip** page, displaying the trigger series, return, peak date, trough date, and recovery date. | Right-clicking any ETF, portfolio, or strategy opens **Series Detail** with 7 headline KPIs, wealth curve vs `SPY`, drawdown area chart, and year-by-year excess returns in `pp`. |

</details>

---

## Technical Architecture

```mermaid
flowchart LR
    subgraph Sources["1. External Data Sources"]
        Y["Yahoo Finance<br/>(9 ETFs, Daily OHLCV + Divs)"]
        F["FRED / ALFRED<br/>(22 Macro Series + Vintages)"]
        K["Kenneth French Library<br/>(FF3, FF5, MOM, RF)"]
        R["iShares & Nasdaq<br/>(Dividend Cross-Checks)"]
    end

    subgraph Pipeline["2. Python & Data Quality"]
        ING["Ingestion & Manifests<br/>(SHA-256 Snapshots)"]
        VAL["Validation Gate<br/>(80 Checks · 0 FAIL)"]
    end

    subgraph Warehouse["3. DuckDB Warehouse + SQL"]
        STG["staging / core<br/>(PK / FK Star Schema)"]
        MRT["mart<br/>(PIT Macro ASOF JOIN)"]
        SQLT["46 SQL Data Tests<br/>(+ Negative Controls)"]
    end

    subgraph Quant["4. Quantitative Engines"]
        AN["analytics/<br/>KPIs, FF5+MOM HAC, Euler RC"]
        BT["backtest/<br/>Walk-Forward SLSQP (10 bp)"]
        PR["predictive/<br/>EWMA, Kupiec VaR, Frontier"]
    end

    subgraph PBI["5. Power BI PBIP Platform"]
        CSV["38 Contract-Tested CSVs"]
        PQ["Power Query (M)<br/>47 Queries · fnLoadCsv"]
        MDL["TMDL Star Schema<br/>32 Tables · 40 Links"]
        DAX["106 DAX Measures<br/>(max diff ~4e-14 vs Python)"]
        RPT["6-Page PBIR Report<br/>+ Tooltips & Drill-Through"]
    end

    Y & F & K --> ING --> VAL --> STG --> MRT
    R -.-> VAL
    MRT --> SQLT
    MRT --> AN & BT & PR
    MRT & AN & BT & PR --> CSV --> PQ --> MDL --> DAX --> RPT
```

High-resolution vector diagrams: [`assets/diagrams/architecture.svg`](assets/diagrams/architecture.svg) · [`assets/diagrams/semantic_model.svg`](assets/diagrams/semantic_model.svg) · [`docs/architecture/ER_DIAGRAM.md`](docs/architecture/ER_DIAGRAM.md)

---

## Dataset Overview

| Source | Contents | Frequency | Coverage | Access & Redistribution |
|---|---|---|---|---|
| **Yahoo Finance** (`yfinance`) | Daily OHLCV, split-adjusted close, dividends, splits for 9 ETFs | Daily (NYSE) | `2011-12-01 → 2026-11-30` (3,749 analysis sessions from `2012-01-03`) | Personal/research use only; **not redistributed** |
| **FRED / ALFRED** | 22 indicators across rates, curve, inflation, labour, growth, credit, FX, oil, VIX, and NBER recessions (`USREC`) | Daily / Weekly / Monthly / Quarterly | `2010-01 → 2026-11-30` (`INDPRO` to `2026-10`, `GDPC1` to `2026 Q3`) | Official API (free `FRED_API_KEY`); **not redistributed** (`VIXCLS`: CBOE copyright) |
| **Kenneth French Data Library** | Fama-French 3 & 5 factors, Momentum, and 1-month T-bill RF | Daily & Monthly | Daily `2012-01-03 → 2026-10-30` (3,729 sessions); monthly to `2026-10` | Summary statistics allowed; data **not redistributed** (derived from CRSP) |
| **iShares & Nasdaq** | Distribution histories (`TLT, IEF, IWM, EFA, EEM, QQQ`) | Per ex-date | `2011-12 → 2026-11` (validation reference) | Validation cross-check only; **not redistributed** |

### ETF Universe

| Ticker | Fund Name | Asset Class | Sub-Class | Role |
|---|---|---|---|---|
| `SPY` | SPDR S&P 500 ETF Trust | US Equity | Large Cap | Benchmark & Universe |
| `QQQ` | Invesco QQQ Trust | US Equity | Large Cap Growth | Universe |
| `IWM` | iShares Russell 2000 ETF | US Equity | Small Cap | Universe |
| `EFA` | iShares MSCI EAFE ETF | International Equity | Developed ex-US | Universe |
| `EEM` | iShares MSCI Emerging Markets ETF | International Equity | Emerging Markets | Universe |
| `TLT` | iShares 20+ Year Treasury Bond ETF | Fixed Income | Long Treasury | Universe |
| `IEF` | iShares 7-10 Year Treasury Bond ETF | Fixed Income | Intermediate Treasury | Universe |
| `GLD` | SPDR Gold Shares | Commodities | Gold | Universe |
| `VNQ` | Vanguard Real Estate ETF | Real Estate | US REITs | Universe |

Full column-level metadata: [`DATA_DICTIONARY.md`](docs/data-dictionary/DATA_DICTIONARY.md) · [`WAREHOUSE_DICTIONARY.md`](docs/data-dictionary/WAREHOUSE_DICTIONARY.md) · [`DATA_SOURCES_AND_LICENSING.md`](docs/data-dictionary/DATA_SOURCES_AND_LICENSING.md)

---

## Datasets & Data Transparency

The files below are the **actual datasets of this project**, complete and byte-identical to the originals. No file is synthetic, sampled or shortened.

| | Published | Not published | Why not |
|---|--:|--:|---|
| **Power BI input CSV files** | **22 of 38** | 16 | Provider values, or files that can be turned back into them |
| **Analytical outputs** (Parquet) | 21 of 26 | 5 | Same reason |
| **CSV conversions** of Parquet-only outputs | 6 | – | Format change only, every value checked |
| **Cleaned tables** (CSV and Parquet) | 10 of 28 | 18 | Prices, dividends, returns, factors and macro values belong to the providers |
| **Raw downloads** | 0 of 323 | 323 | Every provider restricts redistribution |

The published Power BI files hold 18,727 of 305,262 rows. The largest files are daily price, return and macro tables, and those stay local.

| Topic | Where to look |
|---|---|
| **Browse Actual Datasets** | [`data/`](data/) |
| **Power BI Input CSV Files** | [`data/powerbi/`](data/powerbi/) and the [full list of 38](docs/data-dictionary/DATA_CATALOGUE.md#1-power-bi-input-tables) |
| **Raw Data Sources** | [Snapshots and official links](docs/data-dictionary/DATA_CATALOGUE.md#2-original-raw-data) · [SHA-256 manifests](data/manifests/) |
| **Cleaned Datasets** | [`data/curated/`](data/curated/) · [list](docs/data-dictionary/DATA_CATALOGUE.md#3-cleaned-and-transformed-data) |
| **Analytical Outputs** | [`analytics/csv`](data/analytics/csv/) · [`backtest/csv`](data/backtest/csv/) · [`predictive/csv`](data/predictive/csv/) · [list](docs/data-dictionary/DATA_CATALOGUE.md#4-calculated-analytical-outputs) |
| **Data Dictionary** | [Meaning of the columns](docs/data-dictionary/DATA_DICTIONARY.md) · [column types](docs/data-dictionary/DATASET_SCHEMAS.md) |
| **Data Catalogue** | [Every dataset with source, size, dates and status](docs/data-dictionary/DATA_CATALOGUE.md) |
| **Data Cleaning and Validation** | [Data-quality report](docs/validation/DATA_QUALITY_REPORT.md) · [results of all 80 checks](data/powerbi/dq_check.csv) |
| **Data Lineage** | [From source to visual](#data-lineage) |
| **Data Sources and Licensing** | [Provider terms and the decision for each data type](docs/data-dictionary/DATA_SOURCES_AND_LICENSING.md) |
| **Reproduction Instructions** | [Rebuild the local files](docs/data-dictionary/DATA_CATALOGUE.md#7-how-to-rebuild-the-local-files) · [full setup](#reproducing-the-project) |

<details>
<summary><b>The 22 published Power BI CSV files (direct links)</b></summary>

| File | Rows | Columns | Content |
|---|--:|--:|---|
| [`fact_strategy_target_weight.csv`](data/powerbi/fact_strategy_target_weight.csv) | 7,722 | 5 | Target weights chosen at each rebalance |
| [`dim_date.csv`](data/powerbi/dim_date.csv) | 5,448 | 19 | Calendar with NYSE trading-day flags |
| [`fact_volatility_forecast.csv`](data/powerbi/fact_volatility_forecast.csv) | 3,124 | 7 | 21-day volatility forecasts and outcomes |
| [`fact_strategy_rebalance.csv`](data/powerbi/fact_strategy_rebalance.csv) | 858 | 15 | Every rebalance: dates, turnover, cost, optimizer status |
| [`fact_correlation_matrix.csv`](data/powerbi/fact_correlation_matrix.csv) | 486 | 4 | Pairwise ETF correlations for six periods |
| [`fact_frontier_weight.csv`](data/powerbi/fact_frontier_weight.csv) | 486 | 3 | ETF weights of every frontier portfolio |
| [`fact_factor_regression_coef.csv`](data/powerbi/fact_factor_regression_coef.csv) | 252 | 8 | Factor regression coefficients with Newey-West errors |
| [`dim_frontier_portfolio.csv`](data/powerbi/dim_frontier_portfolio.csv) | 84 | 10 | Efficient-frontier points: return, volatility, Sharpe ratio |
| [`dq_check.csv`](data/powerbi/dq_check.csv) | 80 | 7 | Results of all 80 data-quality checks |
| [`fact_factor_regression_fit.csv`](data/powerbi/fact_factor_regression_fit.csv) | 36 | 11 | Factor regression fit: R-squared, alpha, observations |
| [`dq_coverage.csv`](data/powerbi/dq_coverage.csv) | 33 | 6 | Date coverage per series |
| [`dq_missing.csv`](data/powerbi/dq_missing.csv) | 33 | 8 | Missing-value counts per series |
| [`fact_risk_contribution.csv`](data/powerbi/fact_risk_contribution.csv) | 33 | 8 | Share of portfolio risk per ETF |
| [`fact_portfolio_weight.csv`](data/powerbi/fact_portfolio_weight.csv) | 11 | 3 | Fixed weights of the two reference portfolios |
| [`dim_asset.csv`](data/powerbi/dim_asset.csv) | 9 | 10 | The nine ETFs: name, asset class, benchmark flag |
| [`dim_stress_period.csv`](data/powerbi/dim_stress_period.csv) | 8 | 8 | Eight stress episodes with dates and depth |
| [`audit_source_snapshot.csv`](data/powerbi/audit_source_snapshot.csv) | 6 | 7 | Which raw snapshots were used, with file counts and sizes |
| [`dim_analysis_window.csv`](data/powerbi/dim_analysis_window.csv) | 6 | 5 | Six fixed analysis periods |
| [`dim_strategy.csv`](data/powerbi/dim_strategy.csv) | 6 | 12 | The six rule-based strategies and their settings |
| [`audit_data_correction.csv`](data/powerbi/audit_data_correction.csv) | 2 | 10 | Log of the two verified dividend corrections |
| [`dim_forecast_model.csv`](data/powerbi/dim_forecast_model.csv) | 2 | 3 | The two volatility models |
| [`dim_portfolio.csv`](data/powerbi/dim_portfolio.csv) | 2 | 5 | The two reference portfolios |

</details>

<details>
<summary><b>The 16 Power BI CSV files that are not published</b></summary>

| File | Rows | Columns | Reason |
|---|--:|--:|---|
| `fact_macro_daily_pit.csv` | 78,729 | 10 | FRED values, including Cboe VIX (VIXCLS) and Moody's-based BAA10Y, which are under third-party copyright. FRED's terms do not allow stored content to be passed to third parties. |
| `fact_macro_observation.csv` | 59,966 | 8 | FRED values, including Cboe VIX (VIXCLS) and Moody's-based BAA10Y, which are under third-party copyright. FRED's terms do not allow stored content to be passed to third parties. |
| `fact_price_daily.csv` | 33,741 | 14 | Yahoo Finance prices. Yahoo does not allow redistribution. |
| `fact_return_daily.csv` | 33,741 | 6 | Equivalent to Yahoo's prices: compounding the returns restores the price path. It also holds Yahoo's own adjusted-close return. |
| `fact_var_backtest.csv` | 32,934 | 6 | Each limit is an interpolation between two actual ETF daily returns, so the file largely repeats provider-derived returns (see reconstruction tests). |
| `fact_strategy_return_daily.csv` | 17,964 | 6 | Reversible: with the published rules and turnover it gives back SPY and IEF returns exactly (see reconstruction tests). |
| `fact_strategy_weight_month_end.csv` | 7,722 | 4 | Reversible: the drift of the equal-weight strategy gives back the relative return of every ETF exactly (see reconstruction tests). |
| `fact_portfolio_return_daily.csv` | 7,498 | 3 | Reversible: together with the published 60/40 rule or turnover it gives back SPY and IEF returns (see reconstruction tests). |
| `fact_macro_monthly_pit.csv` | 3,759 | 10 | FRED values, including Cboe VIX (VIXCLS) and Moody's-based BAA10Y, which are under third-party copyright. FRED's terms do not allow stored content to be passed to third parties. |
| `fact_risk_free_daily.csv` | 3,749 | 5 | FRED values (DTB3) next to the Kenneth French risk-free rate; neither may be redistributed under the current terms. |
| `fact_factor_daily.csv` | 3,729 | 10 | Kenneth French data in cleaned form. The library does not allow redistribution in any form. |
| `fact_return_monthly.csv` | 1,611 | 6 | Equivalent to Yahoo's month-end prices: compounding the returns restores the price path. |
| `fact_dividend.csv` | 655 | 6 | Yahoo Finance dividend and price values. Yahoo does not allow redistribution. |
| `dq_dividend_crosscheck.csv` | 537 | 8 | Contains the distribution amounts of Yahoo, iShares and Nasdaq side by side. Yahoo and Nasdaq do not allow redistribution; permission from iShares (BlackRock) is not confirmed. |
| `fact_factor_monthly.csv` | 178 | 11 | Kenneth French data in cleaned form. The library does not allow redistribution in any form. |
| `dim_macro_series.csv` | 22 | 17 | Contains FRED's series notes word for word, including notes for series under third-party copyright (VIXCLS, BAA10Y). FRED's terms do not allow stored FRED content to be passed to third parties. |

The reconstruction tests are in [Data Sources and Licensing](docs/data-dictionary/DATA_SOURCES_AND_LICENSING.md#reconstruction-tests).

</details>

### Data Lineage

| Step | What happens | Where |
|--:|---|---|
| 1. Acquisition | Python downloads prices, factors and macro data and records a SHA-256 for every file | [`src/quantfin/data/`](src/quantfin/data/) |
| 2. Python cleaning | Types, trading calendar, returns, two documented dividend corrections, 80 quality checks | [`build.py`](src/quantfin/data/build.py) · [`validate.py`](src/quantfin/data/validate.py) |
| 3. SQL | Staging, core and point-in-time macro tables, 46 SQL tests | [`sql/`](sql/) |
| 4. DuckDB | One warehouse file; Python adds analytics, backtests and forecasts; 38 export views | [`WAREHOUSE.md`](docs/architecture/WAREHOUSE.md) |
| 5. Power Query | Reads the CSV exports, sets types, combines the return tables (35 of 38 files are loaded) | [`POWER_QUERY.md`](docs/powerbi/POWER_QUERY.md) |
| 6. Data modelling | Star schema with 32 tables and 40 relationships | [`DATA_MODEL.md`](docs/powerbi/DATA_MODEL.md) |
| 7. DAX | 106 measures, checked against Python | [`DAX_MEASURES.md`](docs/powerbi/DAX_MEASURES.md) |
| 8. Visuals | Six report pages | [`VISUAL_DATA_MAPPING.md`](docs/powerbi/VISUAL_DATA_MAPPING.md) |

Check the published files yourself (no packages needed):

```bash
python scripts/verify_published_data.py
```

> The published files alone cannot refresh the Power BI report, because it also needs the 16 local files. Rebuild those with the steps in [Reproducing the Project](#reproducing-the-project).

---

## Power BI Implementation

### Engineering Highlights

- **Parameterised Power Query (`M`) Layer:** All 30 CSV-backed queries read through a single custom function `fnLoadCsv(FileName)` powered by the `DataFolder` parameter — ensuring one folder data source (clean privacy firewall), explicit `en-US` typing, empty-string-to-`null` conversion before typing, UTC timestamp normalisation, and loud failures on missing files.
- **Core ETL Patterns:**
  - **Append:** Unified `Series` (17 rows) and `Returns` (59,203 rows) across ETFs, reference portfolios, and backtested strategies.
  - **Merge (Left Outer):** Enriched `Macro Series` with coverage metadata (`dq_coverage`) and double-merged `Asset` into `Correlation Matrix` for row/column labels.
  - **Unpivot:** Transformed wide daily factor returns into long format (`22,374` rows) so one DAX measure serves every factor.
  - **Filter:** Cut `Macro Releases` on `DataStartDate` (`2012-01-01`), isolating base-period rows used only for YoY transforms.
- **Constellation Star Schema:** 9 dimensions, 18 facts, and 5 standalone DQ/audit tables. All **40 relationships** are active, many-to-one, single-direction (`Dimension → Fact`), with `Date` marked as the Date Table, auto date/time disabled, surrogate keys hidden, implicit measures discouraged, and **0 calculated columns**.
- **Interactive UX:** Native page navigator, 6 per-page reset bookmarks, custom dark-navy theme (`powerbi/theme/QUANTFIN360_Theme.json`), 2 report-page hover tooltips (`Series tooltip`, `Stress tooltip`), `Series Detail` drill-through with Back navigation, and explicit cross-filter isolation so KPI cards never blank out when clicking ranking bars.

<details>
<summary><b>Power Query, Model View &amp; DAX Formula Screenshots</b></summary>
<br/>

| Power Query Editor (47 Queries, Column Quality &amp; Applied Steps) | Model View (Star Schema — Returns &amp; Strategies Tab) |
|---|---|
| ![Power Query Editor](assets/screenshots/09_power_query_editor.jpg) | ![Model View Star Schema](assets/screenshots/10_model_view_star_schema.jpg) |

| Model View (Forecasts &amp; Efficient Frontier Tab) | DAX Measure (`Asset Risk Contribution` — 97% vs 60%) |
|---|---|
| ![Model View Forecasts and Frontier](assets/screenshots/12_model_view_forecasts_frontier.jpg) | ![DAX Risk Contribution](assets/screenshots/11_dax_risk_contribution.jpg) |

</details>

### Representative DAX Measures (Verbatim from `Returns.tmdl`)

```dax
// Guardrail helpers keep common-inception and selection logic in one place
Valid Selection =
HASONEVALUE ( Series[Series Key] )
    && NOT ( ISFILTERED ( 'Analysis Window' ) && NOT HASONEVALUE ( 'Analysis Window'[Window Code] ) )
    && NOT ( ISFILTERED ( 'Stress Period' ) && NOT HASONEVALUE ( 'Stress Period'[Stress Code] ) )

Common Inception =
IF (
    NOT ISEMPTY ( FILTER ( ALLSELECTED ( Series ), Series[Series Type] = "Strategy" ) ),
    CALCULATE ( MIN ( Returns[Date] ), REMOVEFILTERS ( ), Series[Series Type] = "Strategy" )
)

// Daily-frequency Sharpe Ratio aligned with Python (sample std, T-bill excess return, √252)
Sharpe Ratio =
IF (
    [Valid Selection],
    VAR Excess =
        CALCULATETABLE (
            ADDCOLUMNS (
                SUMMARIZE ( Returns, 'Date'[Date] ),
                "@Excess", [Base Return] - [Base Risk-Free Return]
            ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    RETURN
        IF (
            COUNTROWS ( Excess ) >= 2,
            DIVIDE ( AVERAGEX ( Excess, [@Excess] ), STDEVX.S ( Excess, [@Excess] ) ) * SQRT ( 252 )
        )
)

// Euler variance/volatility decomposition (matches Python to < 1e-13)
Asset Risk Contribution =
VAR Period = DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] )
RETURN
    IF (
        [Valid Selection] && SELECTEDVALUE ( Series[Series Type] ) = "Reference portfolio",
        SUMX (
            VALUES ( Asset[Asset Key] ),
            VAR ThisAsset = Asset[Asset Key]
            VAR AssetWeight = CALCULATE ( SUM ( 'Reference Portfolio Weights'[Weight] ) )
            VAR Pairs =
                CALCULATETABLE (
                    ADDCOLUMNS (
                        SUMMARIZE ( Returns, 'Date'[Date] ),
                        "@Portfolio", [Base Return],
                        "@Asset", CALCULATE ( [Base Return], REMOVEFILTERS ( Series ), Series[Series Key] = ThisAsset )
                    ),
                    KEEPFILTERS ( Period )
                )
            VAR MeanPortfolio = AVERAGEX ( Pairs, [@Portfolio] )
            VAR MeanAsset = AVERAGEX ( Pairs, [@Asset] )
            VAR Covariation = SUMX ( Pairs, ( [@Portfolio] - MeanPortfolio ) * ( [@Asset] - MeanAsset ) )
            VAR PortfolioVariation = SUMX ( Pairs, ( [@Portfolio] - MeanPortfolio ) ^ 2 )
            RETURN
                DIVIDE ( AssetWeight * Covariation, SQRT ( PortfolioVariation * ( COUNTROWS ( Pairs ) - 1 ) ) ) * SQRT ( 252 )
        )
    )
```

Complete measure catalogue (all 106 formulas): [`docs/powerbi/DAX_MEASURES.md`](docs/powerbi/DAX_MEASURES.md) · Validation report: [`docs/powerbi/DAX_VALIDATION.md`](docs/powerbi/DAX_VALIDATION.md)

---

## Quantitative Methodology

Every calculation follows a single canonical specification in [`docs/methodology/METRIC_DEFINITIONS.md`](docs/methodology/METRIC_DEFINITIONS.md) shared identically across Python, DuckDB SQL, and DAX.

- **Total return (CRSP-style multiplicative adjustment):**

```math
r_t = \frac{\text{Close}_t}{\text{Close}_{t-1} - D_t} - 1
```

Reproduces Yahoo's adjusted-close return to within `1.9e-6` while retaining full control over issuer-verified dividend corrections.

- **Performance & Risk Ratios** (annualisation factor A = 252 sessions/yr, sample divisor N − 1, excess return $`x_t = r_t - r_{f,t}`$):

```math
\text{CAGR} = \left(\prod_{t=1}^{N}(1+r_t)\right)^{252/N} - 1, \qquad \sigma_{\text{ann}} = s(r_t)\sqrt{252}
```

```math
\text{Sharpe} = \frac{\bar{x}}{s(x_t)}\sqrt{252}, \qquad \text{Sortino} = \frac{\bar{x}\cdot 252}{\sqrt{\frac{1}{N}\sum_{t=1}^{N}\min(x_t, 0)^2}\cdot\sqrt{252}}
```

- **Drawdown, Value at Risk & Expected Shortfall** (losses reported as negative returns):

```math
\text{MDD} = \min_{t}\left(\frac{W_t}{\max_{s \le t} W_s} - 1\right), \qquad \text{VaR}_c = Q_{\text{inc}}(r_t, 1-c), \qquad \text{ES}_c = \mathbb{E}[r_t \mid r_t \le \text{VaR}_c]
```

- **Factor Regressions (Fama-French 5 + Momentum, Newey-West HAC):**

```math
r_t - r_{f,t} = \alpha + \beta_{\text{mkt}}\text{MktRF}_t + \beta_{\text{smb}}\text{SMB}_t + \beta_{\text{hml}}\text{HML}_t + \beta_{\text{rmw}}\text{RMW}_t + \beta_{\text{cma}}\text{CMA}_t + \beta_{\text{mom}}\text{MOM}_t + \varepsilon_t
```

Estimated with Bartlett kernel HAC standard errors ($`L = \lfloor 4(T/100)^{2/9} \rfloor`$) in `statsmodels`.

- **Euler Risk Contribution (reference portfolios):**

```math
\text{RC}_i = w_i \frac{(\Sigma w)_i}{\sqrt{w^\top \Sigma w}} \sqrt{252}, \qquad \sum_i \text{RC}_i = \sigma_p
```

- **EWMA Volatility Forecasting & Kupiec VaR Backtest:**

```math
\hat{\sigma}_t^2 = \lambda \hat{\sigma}_{t-1}^2 + (1-\lambda) r_t^2 \qquad (\lambda = 0.94,\text{ RiskMetrics default — untuned})
```

Evaluated over 142 non-overlapping 21-session windows using MAE, RMSE, bias, and paired t-tests; daily 252-day historical VaR tested via the Kupiec unconditional coverage likelihood-ratio test.

- **Portfolio Optimisation & Walk-Forward Backtesting:**
  Long-only ($`0 \le w_i \le 0.40`$ for estimation-based strategies, $`\sum w_i = 1`$), Ledoit-Wolf shrinkage covariance ($`\Sigma`$), Bayes-Stein (Jorion 1986) expected-return shrinkage ($`\mu_{\text{BS}}`$), SciPy `SLSQP` (`ftol = 1e-12`, KKT-verified on all 143 minimum-variance solutions), 36-month rolling daily estimation window, monthly rebalancing, 1-session execution lag, and 10 bp one-way turnover cost including initial formation.

Detailed specifications: [`METHODOLOGY.md`](docs/methodology/METHODOLOGY.md) · [`ANALYTICS.md`](docs/methodology/ANALYTICS.md) · [`BACKTEST_SPEC.md`](docs/methodology/BACKTEST_SPEC.md) · [`BACKTEST_RESULTS.md`](docs/methodology/BACKTEST_RESULTS.md) · [`PREDICTIVE_METHODS.md`](docs/methodology/PREDICTIVE_METHODS.md)

---

## Data Quality and Validation

| Control Area | Implementation | Verified Outcome |
|---|---|---|
| **Missing values & gaps** | Zero forward-filling or interpolation; FRED `.` entries dropped cleanly; Oct 2025 federal shutdown gaps (`CPIAUCSL`, `CPILFESL`, `UNRATE`) preserved explicitly. | 0 unexpected nulls in keys or prices |
| **Duplicates & calendar** | Every ETF grid validated strictly against the NYSE (`XNYS`) trading calendar via `exchange_calendars`. | 3,749 × 9 = 33,741 complete price/return rows |
| **Corporate actions & dividends** | Yahoo dividends cross-checked against iShares (`475/476` matched) and Nasdaq (`57/58` matched). Two vendor omissions corrected immutably via `config/data_corrections.yaml`: `TLT 2012-11-01 ($0.269553)` and `QQQ 2020-09-21 ($0.38824)`. | 0 splits/cap gains in window; 2 verified corrections logged |
| **Point-in-time macro & look-ahead** | ALFRED first-release dates enforced via DuckDB `ASOF JOIN` (`available_date <= date`); back-filled history flagged `typical_lag_estimate`; ex-post `USREC` excluded from PIT marts. | Perturbation tests confirm future data cannot alter earlier weights or forecasts |
| **Cross-layer reconciliation** | Independent recalculation across **Python**, **DuckDB SQL** (`sql/tests/`), and **DAX** (Power BI Desktop Analysis Services engine). | Python vs SQL: `≤ 1e-9` · DAX regression: **39,700 values, 0 numeric differences** ([`final_pbix_regression.json`](docs/validation/final_pbix_regression.json)) |
| **Negative controls** | Intentional corruptions (broken grids, future macro leakage, vendor mismatches, wrong DAX formulas) tested to prove failures are caught. | All negative controls detected |

Full validation report: [`DATA_QUALITY_REPORT.md`](docs/validation/DATA_QUALITY_REPORT.md) · [`FINAL_REFINEMENT_SUMMARY.md`](docs/validation/FINAL_REFINEMENT_SUMMARY.md)

---

## Reproducing the Project

### 1. Clone and create a Python environment

```bash
git clone https://github.com/ruchirajayamaha/quantfin-360.git
cd quantfin-360

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
pip install -e . --no-deps
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env and set FRED_API_KEY=<your free FRED API key>
# Free key registration: https://fredaccount.stlouisfed.org/apikeys
```

Verify the environment (use `--offline` to skip external reachability checks):

```bash
python scripts/check_environment.py --offline
```

### 3. Acquire data, build DuckDB warehouse, and generate Power BI exports

```bash
# Stage 1: Download raw snapshots, build clean Parquet tables, run 80 DQ checks
python scripts/run_stage02.py download --sources yahoo ken_french fred
python scripts/run_stage02.py build
python scripts/run_stage02.py validate

# Stage 2: Build DuckDB warehouse, run SQL tests, export contract-checked CSVs
python scripts/run_stage03.py all

# Stage 3: Compute reference analytics, walk-forward backtests, and predictive outputs
python scripts/run_stage04.py all
python scripts/run_stage05.py all
python scripts/run_stage06.py all
```

> **Note on snapshot pinning:** `config/project.yaml` pins the original snapshot IDs (`20261215T...`) for exact reproducibility. When downloading fresh snapshots from external providers, set those entries to `null` (to use the newest manifest) or to your newly generated snapshot IDs printed by `run_stage02.py download`.

### 4. Open and refresh the Power BI Project

1. Open `powerbi/QUANTFIN360.pbip` in **Power BI Desktop** (Windows, tested on 2.157+).
2. Go to **Home → Transform data (small arrow) → Edit parameters**.
3. Set **`DataFolder`** to your absolute `data\powerbi\` directory ending with a trailing backslash (e.g., `D:\Projects\quantfin-360\data\powerbi\`).
4. Choose **Organizational** if prompted for privacy levels, then click **Home → Refresh** (refresh twice before saving if `DataStartDate` shows a benign first-refresh `Exception` label).

### 5. Run automated tests

```bash
pytest
```

Tests requiring locally downloaded vendor data or locally generated Power BI engine JSON profiles skip cleanly when those excluded files are absent.

---

## Repository Structure

```text
quantfin-360/
├── assets/
│   ├── branding/            # SVG banner and GitHub social preview PNG
│   ├── diagrams/            # Vector architecture and semantic-model diagrams
│   └── screenshots/         # 6 final dashboard pages, tooltip, drill-through, PQ, Model View, DAX
├── config/                  # Universe, dates, backtest, predictive, corrections & export contracts
├── data/                    # 33 published CSV files, Parquet originals, SHA-256 manifests, data README
├── docs/
│   ├── architecture/        # Architecture overview, DuckDB warehouse docs, Mermaid ER diagram
│   ├── data-dictionary/     # Data catalogue, schemas, column dictionaries, sources & licensing
│   ├── methodology/         # Canonical metric formulas, analytics, backtest & predictive specs
│   ├── powerbi/             # Power Query, Data Model, DAX catalogue, validation & design docs
│   └── validation/          # Data-quality report, refinement summary, regression counts JSON
├── notebooks/               # Colab-compatible wrapper notebooks (no embedded vendor outputs)
├── powerbi/
│   ├── QUANTFIN360.pbip     # Power BI Project entry point
│   ├── QUANTFIN360.Report/  # PBIR report definition (6 main + 3 hidden pages, 6 bookmarks)
│   ├── QUANTFIN360.SemanticModel/  # TMDL star schema (32 tables, 40 links, 106 measures)
│   └── theme/               # Reusable dark-navy / cyan / teal Power BI theme JSON
├── scripts/                 # Pipeline CLIs, environment check, TMDL/PBIR/DAX validation scripts
├── sql/                     # DuckDB SQL: staging, core, marts, analytics, backtest, predictive, 46 tests
├── src/quantfin/            # Installable Python package (single source of truth for computation)
├── tests/                   # Unit, data, analytics, backtest, predictive, warehouse & Power BI tests
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
└── requirements-colab.txt
```

---

## Limitations

- **Survivorship bias:** The 9-ETF universe was selected ex post; all funds existed well before 2012 (inceptions 1993–2004) and survived through 2026.
- **Single historical path:** US large-cap equities strongly outperformed over `2015–2026`, favouring `SPY` and limiting statistical power (only 142 non-overlapping monthly volatility forecast windows per series).
- **Non-synchronous closes:** Daily returns for international ETFs (`EFA`, `EEM`) trade during US hours while underlying markets close earlier, which can slightly understate true correlations with US assets.
- **Transaction-cost assumptions:** Backtests apply a flat 10 bp one-way cost per unit of turnover and ignore bid-ask variation, taxes, and market impact; `SPY` is evaluated without costs.
- **Forecast & frontier scope:** Neither `EWMA` nor the 63-day baseline predicts crashes ahead of time, and the mean-variance efficient frontier is strictly *in-sample* (illustrative only). Volatility forecasts and return contributions are not produced for walk-forward strategies.
- **Data availability & desktop scope:** Kenneth French factors lag market data by ~1 month (`2026-10` latest); October 2025 federal shutdown gaps remain missing in `CPIAUCSL`, `CPILFESL`, and `UNRATE`. The Power BI report targets desktop/laptop screens (`1600 × 900`) without a dedicated mobile layout.

---

## Author & Contact

**Ruchira Jayamaha**  
B.Sc. (Hons) Financial Mathematics & Industrial Statistics  
University of Ruhuna, Sri Lanka

- Portfolio: [https://ruchirajayamaha.me/](https://ruchirajayamaha.me/)
- GitHub: [https://github.com/ruchirajayamaha](https://github.com/ruchirajayamaha)
- LinkedIn: [https://www.linkedin.com/in/ruchira-jayamaha](https://www.linkedin.com/in/ruchira-jayamaha)

---

<sub><i>Notice: Original code, SQL, Power BI project definitions, documentation, and original branding assets are authored for portfolio and educational purposes. No open-source licence is granted over third-party financial datasets referenced by the pipeline; consult each provider's current terms before reproducing or redistributing data.</i></sub>
