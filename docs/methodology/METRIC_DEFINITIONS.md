# Canonical metric definitions

These formulas are the **single source of truth** for QUANTFIN 360. The Python reference
implementation (`src/quantfin/analytics/metrics.py`, Stage 04) and the DAX measures (Stage 09)
must both follow them exactly, so that the DAX results can be validated against Python.

## Notation and conventions

| Symbol | Meaning |
|---|---|
| r_t | Daily total return of a series on session t (`fact_return_daily.total_return`, or a portfolio return) |
| rf_t | Daily risk-free return on session t (`mart.risk_free_daily.rf_daily`, from DTB3) |
| x_t = r_t − rf_t | Daily excess return |
| b_t | Daily total return of the benchmark (SPY) |
| N | Number of daily returns in the selected window |
| A = 252 | Annualisation factor (sessions per year) |

- A **window** is a set of NYSE sessions [start, end]; it contains the returns dated in it. The first
  return already uses the previous session's close, so a window starting on day d measures growth
  from the close of the session before d.
- Standard deviations are **sample** standard deviations (divisor N − 1) = DAX `STDEVX.S`.
- Percentiles use **linear interpolation between closest ranks** = DAX `PERCENTILEX.INC`
  = Excel `PERCENTILE.INC` = NumPy `quantile(method="linear")` = DuckDB `quantile_cont`.
- All returns are **simple** (not log) returns; losses (VaR, ES, drawdown) are reported as
  **negative numbers** (a return), never as positive "loss amounts".

## Return measures

| Metric | Definition | DAX building blocks |
|---|---|---|
| Total return (window) | ∏(1 + r_t) − 1 | `PRODUCTX(…, 1 + r) - 1` |
| Cumulative return (as of date d) | ∏_{t ≤ d, t in window}(1 + r_t) − 1 (running series) | `PRODUCTX` over dates ≤ d |
| Wealth index (as of d) | 1 + cumulative return | — |
| CAGR | (1 + total return)^(A / N) − 1 (session basis) | `POWER(1 + TR, 252 / N) - 1` |
| Arithmetic annualised mean | mean(r_t) × A | — |

## Risk measures

| Metric | Definition |
|---|---|
| Annualised volatility | stdev_s(r_t) × √A |
| Downside deviation (annualised) | √( (1/N) Σ min(x_t, 0)² ) × √A — target 0 on excess returns, divisor N (all observations) |
| Maximum drawdown | min over t of ( W_t / max_{s ≤ t} W_s − 1 ), W = wealth index with W_0 = 1 before the first return; ≤ 0 |
| Historical VaR (confidence c) | percentile_inc(r_t, 1 − c) — e.g. c = 95% → 5th percentile of daily returns (negative number) |
| Historical Expected Shortfall (c) | mean of r_t over returns with r_t ≤ VaR(c) |
| Rolling volatility (n) on date d | stdev_s of the n returns ending on d × √A; undefined (blank) if fewer than n returns |
| Rolling beta (n) on date d | cov(r, b) / var(b) over the n returns ending on d (sample cov/var; the divisor cancels) |
| Rolling correlation (n) | Pearson correlation of r and b over the n returns ending on d |

## Risk-adjusted measures

| Metric | Definition |
|---|---|
| Sharpe ratio | mean(x_t) / stdev_s(x_t) × √A |
| Sortino ratio | mean(x_t) × A / downside deviation (annualised) |

## Benchmark-relative measures (benchmark = SPY)

| Metric | Definition |
|---|---|
| Active return (window) | total return(series) − total return(benchmark) |
| Excess CAGR | CAGR(series) − CAGR(benchmark) |
| Tracking error | stdev_s(r_t − b_t) × √A |
| Information ratio | mean(r_t − b_t) × A / tracking error |
| Beta (window) | cov(r, b) / var(b) over the window |
| Correlation (window) | Pearson correlation of r and b |

## Portfolios

| Metric | Definition |
|---|---|
| Portfolio return (daily rebalanced) | r_p,t = Σ_i w_i r_i,t with Σ w_i = 1 (weights fixed at target every session) |
| Portfolio weight | w_i as configured (reference portfolios) or as selected (Power BI what-if) |
| Risk contribution (window) | Σ = sample covariance of daily returns; σ_p = √(wᵀΣw); marginal_i = (Σw)_i / σ_p; component_i = w_i × marginal_i (Σ component_i = σ_p); share_i = component_i / σ_p. Reported annualised (× √A) |

## Factor regressions (Stage 04 Python only)

OLS of excess returns on Fama-French 5 factors + momentum:
r_t − rf_t = α + β_mkt·MktRF_t + β_smb·SMB_t + β_hml·HML_t + β_rmw·RMW_t + β_cma·CMA_t + β_mom·MOM_t + ε_t,
using the French library's own `rf` for consistency with the factors. Standard errors are
Newey-West (HAC): Bartlett kernel, lags L = ⌊4 (T/100)^(2/9)⌋, **no small-sample (n/(n−k))
correction** (statsmodels `cov_type="HAC"` default; verified against a hand-written estimator to
1e-16). α is annualised as α × 252 (daily) or α × 12 (monthly). Monthly regressions use the French
monthly `rf`; daily regressions use the French daily `rf`; both end with the factor data (2026-10).

## Validation tolerances (Stage 09, DAX vs Python)

| Quantity | Tolerance |
|---|---|
| Returns, CAGR, volatility, drawdown, VaR, ES, active return, tracking error | 1e-9 absolute |
| Ratios (Sharpe, Sortino, information ratio, beta, correlation) | 1e-8 absolute |

DAX and Python both operate on the same double-precision values, so differences larger than
floating-point noise indicate a definition mismatch, not rounding.
