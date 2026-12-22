"""Volatility forecasts and VaR coverage. Every value stored at position t uses returns up to t only."""

from __future__ import annotations

import numpy as np
from scipy.stats import chi2

A = 252


# ------------------------------------------------------------------ volatility forecasts (annualised)
def ewma_volatility(r: np.ndarray, lam: float, seed: int) -> np.ndarray:
    """RiskMetrics EWMA with zero mean. Element t is the forecast made after the close of t:
    var[t] = lam * var[t-1] + (1 - lam) * r[t]^2, started from the mean squared return of the first
    `seed` returns. The forecast is flat in the horizon, so it applies to any number of days ahead."""
    r = np.asarray(r, dtype=float)
    out = np.full(len(r), np.nan)
    var = float(np.mean(r[:seed] ** 2))
    out[seed - 1] = var
    for t in range(seed, len(r)):
        var = lam * var + (1 - lam) * r[t] ** 2
        out[t] = var
    return np.sqrt(out * A)


def historical_volatility(r: np.ndarray, window: int) -> np.ndarray:
    """Sample standard deviation of the last `window` returns (= the Rolling Volatility measure)."""
    r = np.asarray(r, dtype=float)
    out = np.full(len(r), np.nan)
    for t in range(window - 1, len(r)):
        out[t] = np.std(r[t - window + 1: t + 1], ddof=1) * np.sqrt(A)
    return out


def realised_volatility(r: np.ndarray, start: int, horizon: int) -> float:
    """Target: sqrt(252 x mean squared return) of the `horizon` returns starting at position `start`."""
    x = np.asarray(r, dtype=float)[start: start + horizon]
    if len(x) != horizon:
        raise ValueError("incomplete target window")
    return float(np.sqrt(A * np.mean(x ** 2)))


def forecast_errors(forecast: np.ndarray, realised: np.ndarray) -> dict:
    e = np.asarray(forecast, dtype=float) - np.asarray(realised, dtype=float)
    return {"n_forecasts": len(e), "mae": float(np.abs(e).mean()), "rmse": float(np.sqrt((e ** 2).mean())),
            "bias": float(e.mean())}


# ------------------------------------------------------------------ VaR coverage
def historical_var(r: np.ndarray, window: int, confidence: float) -> np.ndarray:
    """Element t is the VaR for day t, from the `window` returns before t (t itself is excluded)."""
    r = np.asarray(r, dtype=float)
    out = np.full(len(r), np.nan)
    for t in range(window, len(r)):
        out[t] = np.quantile(r[t - window: t], 1 - confidence, method="linear")
    return out


def kupiec(breaches: int, n: int, p: float) -> tuple[float, float]:
    """Kupiec (1995) proportion-of-failures test: likelihood ratio and p-value (chi-square, 1 df)."""
    x, rate = breaches, breaches / n
    log_l = lambda q: (x * np.log(q) if x else 0.0) + ((n - x) * np.log(1 - q) if n - x else 0.0)  # noqa: E731
    lr = max(-2 * (log_l(p) - log_l(rate)), 0.0)
    return float(lr), float(chi2.sf(lr, 1))