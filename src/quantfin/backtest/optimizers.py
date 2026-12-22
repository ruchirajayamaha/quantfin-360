"""Portfolio construction rules (docs/backtest/BACKTEST_SPEC.md, section 5).

All functions are pure: they take estimates (covariance, expected excess returns) computed from the
estimation window only and return weights. Covariances are annualised (x 252) to improve solver
conditioning; weights are scale-invariant to this.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf

A = 252
SLSQP = {"ftol": 1e-12, "maxiter": 1000}
FEAS_TOL = 1e-9


@dataclass
class Solution:
    weights: np.ndarray
    success: bool = True
    message: str = "ok"
    fallback_used: bool = False
    cap_binding: bool = False
    extra: dict = field(default_factory=dict)


# ------------------------------------------------------------------ estimation
def ledoit_wolf(returns: np.ndarray) -> tuple[np.ndarray, float]:
    """Ledoit-Wolf shrunk covariance of daily returns (annualised) and the shrinkage intensity."""
    lw = LedoitWolf().fit(returns)
    return lw.covariance_ * A, float(lw.shrinkage_)


def bayes_stein(mu: np.ndarray, cov: np.ndarray, n_obs: int) -> tuple[np.ndarray, float]:
    """Jorion (1986) Bayes-Stein shrinkage of mean returns toward the GMV portfolio mean.

    mu and cov must be on the same scale (both annualised here); n_obs = estimation sample size.
    """
    n = len(mu)
    inv = np.linalg.inv(cov)
    ones = np.ones(n)
    mu_g = float(ones @ inv @ mu / (ones @ inv @ ones))
    d = mu - mu_g
    # T * d' S^-1 d uses the covariance of single-period returns: annualised cov / A, annualised mu / A
    quad = float((d / A) @ np.linalg.inv(cov / A) @ (d / A))
    phi = (n + 2) / ((n + 2) + n_obs * quad)
    return (1 - phi) * mu + phi * mu_g, float(phi)


# ------------------------------------------------------------------ helpers
def cap_water_fill(w: np.ndarray, cap: float) -> np.ndarray:
    """Cap weights at `cap`, redistributing the excess pro rata over uncapped names (iterative)."""
    w = np.asarray(w, dtype=float).copy()
    if cap * len(w) < 1 - 1e-12:
        raise ValueError("cap too small for a fully invested portfolio")
    for _ in range(len(w)):
        over = w > cap + 1e-15
        if not over.any():
            break
        excess = float((w[over] - cap).sum())
        w[over] = cap
        free = w < cap - 1e-15
        w[free] += excess * w[free] / w[free].sum()
    return w / w.sum()


def _check(w: np.ndarray, cap: float) -> None:
    if abs(w.sum() - 1) > FEAS_TOL or (w < -FEAS_TOL).any() or (w > cap + FEAS_TOL).any():
        raise RuntimeError(f"infeasible weights: sum={w.sum()}, min={w.min()}, max={w.max()}")


def _clean(w: np.ndarray, cap: float) -> np.ndarray:
    """Remove solver noise (|w| < 1e-12, tiny cap overshoot) and renormalise."""
    w = np.clip(w, 0.0, cap)
    w[w < 1e-12] = 0.0
    return w / w.sum()


# ------------------------------------------------------------------ rules
def fixed(weights: np.ndarray) -> Solution:
    return Solution(np.asarray(weights, dtype=float))


def inverse_volatility(cov: np.ndarray, cap: float) -> Solution:
    raw = 1.0 / np.sqrt(np.diag(cov))
    raw = raw / raw.sum()
    w = cap_water_fill(raw, cap)
    _check(w, cap)
    return Solution(w, cap_binding=bool((raw > cap + 1e-12).any()))


def polish_min_variance(cov: np.ndarray, w: np.ndarray, cap: float, tol: float = 1e-7) -> np.ndarray | None:
    """Exact solution of the minimum-variance QP on the active set found by SLSQP.

    With Z = assets at 0, C = assets at the cap, I = interior assets, the KKT conditions give the
    linear system  S_II w_I + S_IC w_C = lambda * 1,  sum(w_I) = 1 - sum(w_C).  The polished
    solution is accepted only if it is feasible (0 < w_I < cap) and satisfies the inequality
    conditions (marginal variance >= lambda on Z, <= lambda on C); otherwise None.
    """
    n = len(w)
    C = w >= cap - tol
    Z = w <= tol
    I = ~(C | Z)
    if not I.any():
        return None
    k = int(I.sum())
    wC = np.where(C, cap, 0.0)
    A = np.zeros((k + 1, k + 1))
    A[:k, :k] = cov[np.ix_(I, I)]
    A[:k, k] = -1.0
    A[k, :k] = 1.0
    b = np.concatenate([-(cov[np.ix_(I, C)] @ wC[C]), [1.0 - wC.sum()]])
    sol = np.linalg.solve(A, b)
    out = wC.copy()
    out[I] = sol[:k]
    lam = sol[k]
    g = cov @ out
    rel = 1e-10 * abs(lam)
    if (out[I] <= 0).any() or (out[I] >= cap).any():
        return None
    if (g[Z] < lam - rel).any() or (g[C] > lam + rel).any():
        return None
    return out


def minimum_variance(cov: np.ndarray, cap: float) -> Solution:
    n = len(cov)
    res = minimize(lambda w: w @ cov @ w, np.full(n, 1 / n), jac=lambda w: 2 * cov @ w,
                   bounds=[(0.0, cap)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}],
                   method="SLSQP", options=SLSQP)
    w = _clean(res.x, cap)
    polished = polish_min_variance(cov, w, cap)
    message = str(res.message)
    if polished is not None and polished @ cov @ polished <= w @ cov @ w * (1 + 1e-12):
        w, message = polished, message + " | active-set polished"
    _check(w, cap)
    return Solution(w, bool(res.success), message, cap_binding=bool((w > cap - 1e-9).any()))


def maximum_sharpe(mu: np.ndarray, cov: np.ndarray, cap: float) -> Solution:
    """Tangency portfolio with long-only and cap constraints via the convex reformulation:
    min y'Sy  s.t.  mu'y = 1, y >= 0, y_i <= cap * sum(y);  w = y / sum(y).
    Falls back to minimum variance if no asset has positive expected excess return."""
    n = len(mu)
    if (mu <= 0).all():
        mv = minimum_variance(cov, cap)
        mv.fallback_used, mv.message = True, "no positive expected excess return: minimum variance used"
        return mv
    y0 = np.where(mu > 0, 1.0, 0.0)
    y0 = y0 / (mu @ y0)
    cons = [{"type": "eq", "fun": lambda y: mu @ y - 1, "jac": lambda y: mu}]
    cons += [{"type": "ineq", "fun": (lambda y, i=i: cap * y.sum() - y[i]),
              "jac": (lambda y, i=i: cap * np.ones(n) - np.eye(n)[i])} for i in range(n)]
    res = minimize(lambda y: y @ cov @ y, y0, jac=lambda y: 2 * cov @ y, bounds=[(0.0, None)] * n,
                   constraints=cons, method="SLSQP", options=SLSQP)
    w = _clean(res.x / res.x.sum(), cap)
    _check(w, cap)
    return Solution(w, bool(res.success), str(res.message), cap_binding=bool((w > cap - 1e-9).any()))


def risk_contributions(w: np.ndarray, cov: np.ndarray) -> np.ndarray:
    """Share of portfolio variance contributed by each asset (sums to 1)."""
    rc = w * (cov @ w)
    return rc / rc.sum()


def risk_parity(cov: np.ndarray, cap: float) -> Solution:
    """Equal risk contribution: minimise sum_i (w_i (Sw)_i - w'Sw / N)^2 subject to the bounds."""
    n = len(cov)
    scale = 1.0 / np.trace(cov)                      # conditioning only
    S = cov * scale

    def obj(w):
        rc = w * (S @ w)
        return float(((rc - rc.sum() / n) ** 2).sum()) * 1e6

    start = inverse_volatility(cov, cap).weights
    res = minimize(obj, start, bounds=[(0.0, cap)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}],
                   method="SLSQP", options=SLSQP)
    w = _clean(res.x, cap)
    _check(w, cap)
    return Solution(w, bool(res.success), str(res.message), cap_binding=bool((w > cap - 1e-9).any()),
                    extra={"max_rc_deviation": float(np.abs(risk_contributions(w, cov) - 1 / n).max())})
