"""Reference implementations of every dashboard KPI.

Each function follows docs/analytics/METRIC_DEFINITIONS.md exactly (the same definitions the DAX
measures implement in Stage 09). Inputs are 1-D arrays/Series of daily simple returns; nothing
here reads files, so every function is unit-testable with hand-checked values.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

A = 252  # annualisation factor (sessions per year)


def _arr(x) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    if a.ndim != 1:
        raise ValueError("expected a 1-D series of returns")
    if np.isnan(a).any():
        raise ValueError("returns contain NaN; windows must be complete")
    return a


# ------------------------------------------------------------------ returns
def total_return(r) -> float:
    return float(np.prod(1.0 + _arr(r)) - 1.0)


def cumulative_return(r) -> np.ndarray:
    """Running cumulative return after each observation."""
    return np.cumprod(1.0 + _arr(r)) - 1.0


def wealth_index(r) -> np.ndarray:
    return np.cumprod(1.0 + _arr(r))


def cagr(r, a: int = A) -> float:
    r = _arr(r)
    return float((1.0 + total_return(r)) ** (a / len(r)) - 1.0)


# ------------------------------------------------------------------ risk
def ann_volatility(r, a: int = A) -> float:
    return float(np.std(_arr(r), ddof=1) * np.sqrt(a))


def downside_deviation(excess, a: int = A) -> float:
    """sqrt(mean(min(x, 0)^2)) * sqrt(A): target 0, divisor N (all observations)."""
    x = _arr(excess)
    return float(np.sqrt(np.mean(np.minimum(x, 0.0) ** 2)) * np.sqrt(a))


def drawdown_series(r) -> np.ndarray:
    """W_t / max(W_0..W_t) - 1 with W_0 = 1 before the first return."""
    w = np.concatenate([[1.0], wealth_index(r)])
    dd = w / np.maximum.accumulate(w) - 1.0
    return dd[1:]


def max_drawdown(r) -> float:
    return float(min(drawdown_series(r).min(), 0.0))


def max_drawdown_dates(dates, r) -> tuple[pd.Timestamp | None, pd.Timestamp, pd.Timestamp | None]:
    """(peak date, trough date, recovery date) of the maximum drawdown.

    Peak = last date the wealth index was at its running maximum before the trough (None if the
    peak is the window start, i.e. before the first return). Recovery = first date after the
    trough when the wealth index regains the peak level (None if not recovered in the window).
    """
    dates = pd.DatetimeIndex(dates)
    w = np.concatenate([[1.0], wealth_index(r)])   # w[0] = window start, w[i] = after return i
    run_max = np.maximum.accumulate(w)
    dd = w / run_max - 1.0
    trough = int(np.argmin(dd))
    if dd[trough] >= 0:
        return None, None, None                      # no drawdown in the window
    peak = int(np.nonzero(w[: trough + 1] == run_max[trough])[0][-1])
    later = np.nonzero(w[trough + 1:] >= w[peak])[0]
    recovery = trough + 1 + int(later[0]) if len(later) else None
    as_date = lambda i: None if i is None or i == 0 else dates[i - 1]
    return as_date(peak), dates[trough - 1], as_date(recovery)


def percentile_inc(x, q: float) -> float:
    """Excel PERCENTILE.INC / DAX PERCENTILEX.INC (linear interpolation, closest ranks)."""
    return float(np.quantile(_arr(x), q, method="linear"))


def var_historical(r, confidence: float) -> float:
    return percentile_inc(r, 1.0 - confidence)


def es_historical(r, confidence: float) -> float:
    r = _arr(r)
    v = var_historical(r, confidence)
    return float(r[r <= v].mean())


# ------------------------------------------------------------------ risk-adjusted
def sharpe(r, rf, a: int = A) -> float:
    x = _arr(r) - _arr(rf)
    return float(x.mean() / np.std(x, ddof=1) * np.sqrt(a))


def sortino(r, rf, a: int = A) -> float:
    x = _arr(r) - _arr(rf)
    return float(x.mean() * a / downside_deviation(x, a))


# ------------------------------------------------------------------ benchmark-relative
def beta(r, b) -> float:
    r, b = _arr(r), _arr(b)
    return float(np.cov(r, b, ddof=1)[0, 1] / np.var(b, ddof=1))


def correlation(r, b) -> float:
    return float(np.corrcoef(_arr(r), _arr(b))[0, 1])


def tracking_error(r, b, a: int = A) -> float:
    return float(np.std(_arr(r) - _arr(b), ddof=1) * np.sqrt(a))


def information_ratio(r, b, a: int = A) -> float:
    d = _arr(r) - _arr(b)
    return float(d.mean() * a / (np.std(d, ddof=1) * np.sqrt(a)))


def active_return(r, b) -> float:
    return total_return(r) - total_return(b)


# ------------------------------------------------------------------ rolling (trailing, full windows only)
def rolling_volatility(r: pd.Series, n: int, a: int = A) -> pd.Series:
    return r.rolling(n, min_periods=n).std(ddof=1) * np.sqrt(a)


def rolling_beta(r: pd.Series, b: pd.Series, n: int) -> pd.Series:
    return r.rolling(n, min_periods=n).cov(b, ddof=1) / b.rolling(n, min_periods=n).var(ddof=1)


def rolling_correlation(r: pd.Series, b: pd.Series, n: int) -> pd.Series:
    return r.rolling(n, min_periods=n).corr(b)


# ------------------------------------------------------------------ portfolios
def portfolio_returns(asset_returns: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """Daily-rebalanced portfolio: r_p,t = sum_i w_i r_i,t. Weights must sum to 1."""
    w = weights.reindex(asset_returns.columns).fillna(0.0)
    if not np.isclose(w.sum(), 1.0, atol=1e-12):
        raise ValueError(f"weights sum to {w.sum()}, not 1")
    if asset_returns.isna().any().any():
        raise ValueError("asset returns contain NaN")
    return asset_returns.to_numpy() @ w.to_numpy()


def risk_contribution(asset_returns: pd.DataFrame, weights: pd.Series, a: int = A) -> pd.DataFrame:
    """Euler decomposition of portfolio volatility (annualised); components sum to portfolio vol."""
    w = weights.reindex(asset_returns.columns).fillna(0.0).to_numpy()
    cov = np.cov(asset_returns.to_numpy(), rowvar=False, ddof=1)
    sigma = float(np.sqrt(w @ cov @ w))
    marginal = cov @ w / sigma
    component = w * marginal
    return pd.DataFrame({
        "weight": w,
        "marginal_contribution": marginal * np.sqrt(a),
        "component_contribution": component * np.sqrt(a),
        "pct_contribution": component / sigma,
    }, index=asset_returns.columns)
