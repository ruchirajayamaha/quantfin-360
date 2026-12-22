"""In-sample mean-variance efficient frontier: long-only, fully invested, weight cap."""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize

from quantfin.backtest.optimizers import SLSQP, _check, _clean, minimum_variance


def max_return_weights(mu: np.ndarray, cap: float) -> np.ndarray:
    """Highest reachable expected return: fill the best assets up to the cap."""
    w, left = np.zeros(len(mu)), 1.0
    for i in np.argsort(-mu):
        w[i] = min(cap, left)
        left -= w[i]
        if left <= 1e-15:
            break
    return w


def _polish(cov: np.ndarray, mu: np.ndarray, target: float, w: np.ndarray, cap: float, tol: float = 1e-6):
    """Exact solution on the active set found by SLSQP, accepted only if all optimality conditions hold."""
    upper, lower = w >= cap - tol, w <= tol
    free = ~(upper | lower)
    k = int(free.sum())
    if k < 2:
        return None
    fixed = np.where(upper, cap, 0.0)
    K = np.zeros((k + 2, k + 2))
    K[:k, :k] = cov[np.ix_(free, free)]
    K[:k, k], K[:k, k + 1] = -1.0, -mu[free]
    K[k, :k], K[k + 1, :k] = 1.0, mu[free]
    rhs = np.concatenate([-(cov[free] @ fixed), [1 - fixed.sum(), target - mu @ fixed]])
    sol = np.linalg.solve(K, rhs)
    out = fixed.copy()
    out[free] = sol[:k]
    slack = cov @ out - sol[k] - sol[k + 1] * mu          # >= 0 at zero weight, <= 0 at the cap
    eps = 1e-9 * np.abs(cov).max()
    ok = (out >= 0).all() and (out <= cap).all() and (slack[lower] >= -eps).all() and (slack[upper] <= eps).all()
    return out if ok else None


def frontier_weights(mu: np.ndarray, cov: np.ndarray, target: float, cap: float, start: np.ndarray) -> tuple[np.ndarray, bool]:
    """Minimum-variance weights for an expected return of `target`; second value: exactly verified."""
    n = len(mu)
    res = minimize(lambda w: w @ cov @ w, start, jac=lambda w: 2 * cov @ w, bounds=[(0.0, cap)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)},
                                {"type": "eq", "fun": lambda w: mu @ w - target, "jac": lambda w: mu}],
                   method="SLSQP", options=SLSQP)
    if not res.success:
        raise RuntimeError(f"frontier optimisation failed: {res.message}")
    w = _clean(res.x, cap)
    better = _polish(cov, mu, target, w, cap)
    w = w if better is None else better
    _check(w, cap)
    return w, better is not None


def efficient_frontier(mu: np.ndarray, cov: np.ndarray, cap: float, points: int) -> tuple[list[np.ndarray], list[bool]]:
    """Weights of `points` portfolios, evenly spaced in expected return from minimum variance to the maximum."""
    low, high = minimum_variance(cov, cap).weights, max_return_weights(mu, cap)
    out, exact = [low], [True]
    for target in np.linspace(mu @ low, mu @ high, points)[1:-1]:
        w, ok = frontier_weights(mu, cov, target, cap, out[-1])
        out.append(w)
        exact.append(ok)
    return out + [high], exact + [True]