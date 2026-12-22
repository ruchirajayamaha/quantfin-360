"""Fama-French 5-factor + momentum regressions with Newey-West (HAC) standard errors."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import statsmodels.api as sm

FACTORS = ["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]


def newey_west_lags(n_obs: int) -> int:
    """Rule of thumb lag length: floor(4 * (T/100)^(2/9))."""
    return int(math.floor(4 * (n_obs / 100.0) ** (2.0 / 9.0)))


def factor_regression(excess: pd.Series, factors: pd.DataFrame, periods_per_year: int) -> tuple[pd.DataFrame, dict]:
    """OLS of excess returns on FF5+MOM; returns (coefficient table, fit summary)."""
    data = pd.concat([excess.rename("y"), factors[FACTORS]], axis=1, join="inner")
    if data.isna().any().any():
        raise ValueError("regression inputs contain NaN")
    lags = newey_west_lags(len(data))
    X = sm.add_constant(data[FACTORS], has_constant="add")
    fit = sm.OLS(data["y"], X).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    coef = pd.DataFrame({
        "term": ["alpha" if t == "const" else t for t in fit.params.index],
        "coefficient": fit.params.to_numpy(),
        "std_error": fit.bse.to_numpy(),
        "t_stat": fit.tvalues.to_numpy(),
        "p_value": fit.pvalues.to_numpy(),
    })
    summary = {
        "start_date": data.index.min(), "end_date": data.index.max(), "n_obs": int(fit.nobs),
        "r_squared": float(fit.rsquared), "adj_r_squared": float(fit.rsquared_adj),
        "alpha_annualized": float(fit.params["const"] * periods_per_year),
        "alpha_t_stat": float(fit.tvalues["const"]), "nw_lags": lags,
    }
    return coef, summary


def ols_coefficients(excess: pd.Series, factors: pd.DataFrame) -> np.ndarray:
    """Plain least-squares coefficients (independent of statsmodels), for cross-checking."""
    data = pd.concat([excess.rename("y"), factors[FACTORS]], axis=1, join="inner")
    X = np.column_stack([np.ones(len(data)), data[FACTORS].to_numpy()])
    return np.linalg.lstsq(X, data["y"].to_numpy(), rcond=None)[0]
