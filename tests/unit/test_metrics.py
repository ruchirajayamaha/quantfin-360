"""Hand-checked unit tests for the reference metrics.

Expected values are worked out by hand (shown in comments) or by an independent formula, not by
calling the function under test.
"""

import math

import numpy as np
import pandas as pd
import pytest

from quantfin.analytics import metrics as M

R = [0.10, -0.05, 0.02]          # three daily returns
RF = [0.001, 0.001, 0.001]
B = [0.05, -0.02, 0.01]


def test_total_and_cumulative_return():
    # 1.10 * 0.95 * 1.02 = 1.0659
    assert M.total_return(R) == pytest.approx(0.0659, abs=1e-15)
    assert M.cumulative_return(R) == pytest.approx([0.10, 0.045, 0.0659], abs=1e-15)


def test_cagr_session_basis():
    # (1.0659)^(252/3) - 1
    assert M.cagr(R) == pytest.approx(1.0659 ** 84 - 1, rel=1e-12)
    # a year of 252 sessions at exactly 0.01% a day compounds to CAGR = 1.0001^252 - 1
    assert M.cagr([0.0001] * 252) == pytest.approx(1.0001 ** 252 - 1, rel=1e-12)


def test_ann_volatility_sample_std():
    # mean = 0.07/3; deviations^2: (0.0766667)^2 + (-0.0733333)^2 + (-0.0033333)^2
    m = 0.07 / 3
    s = math.sqrt(((0.10 - m) ** 2 + (-0.05 - m) ** 2 + (0.02 - m) ** 2) / 2)
    assert M.ann_volatility(R) == pytest.approx(s * math.sqrt(252), rel=1e-12)
    assert s == pytest.approx(0.0750555350, abs=1e-9)


def test_max_drawdown_and_dates():
    # wealth: 1 -> 1.10 -> 1.045 -> 1.0659; peak 1.10, trough 1.045: dd = -5%
    assert M.max_drawdown(R) == pytest.approx(-0.05, abs=1e-15)
    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])
    peak, trough, rec = M.max_drawdown_dates(dates, R)
    assert (peak, trough, rec) == (dates[0], dates[1], None)   # not recovered (1.0659 < 1.10)
    # recovery case: 1 -> 0.9 -> 1.0 (recovers on day 2 at exactly the start level)
    p, t, rc = M.max_drawdown_dates(dates[:2], [-0.10, 1 / 0.9 - 1])
    assert p is None and t == dates[0] and rc == dates[1]       # peak = window start
    assert M.max_drawdown([0.01, 0.02]) == 0.0
    assert M.max_drawdown_dates(dates[:2], [0.01, 0.02]) == (None, None, None)
    # a first-day loss counts against the starting value W0 = 1
    assert M.max_drawdown([-0.03, 0.01]) == pytest.approx(-0.03, abs=1e-15)


def test_percentile_inc_matches_excel_definition():
    x = [1, 2, 3, 4]
    # PERCENTILE.INC(k=0.05): rank = 0.05*(4-1) = 0.15 -> 1 + 0.15*(2-1) = 1.15
    assert M.percentile_inc(x, 0.05) == pytest.approx(1.15, abs=1e-15)
    assert M.percentile_inc(x, 0.5) == pytest.approx(2.5, abs=1e-15)


def test_var_and_expected_shortfall():
    r = [-0.04, -0.02, 0.00, 0.01, 0.03]
    # 5th percentile: rank 0.05*4 = 0.2 -> -0.04 + 0.2*0.02 = -0.036; ES = mean of r <= -0.036 = -0.04
    assert M.var_historical(r, 0.95) == pytest.approx(-0.036, abs=1e-15)
    assert M.es_historical(r, 0.95) == pytest.approx(-0.04, abs=1e-15)
    # 50% "VaR" = median 0.00; ES = mean(-0.04, -0.02, 0.00) = -0.02
    assert M.es_historical(r, 0.50) == pytest.approx(-0.02, abs=1e-15)


def test_sharpe_and_sortino():
    x = np.array(R) - np.array(RF)               # 0.099, -0.051, 0.019
    sharpe = x.mean() / x.std(ddof=1) * math.sqrt(252)
    assert M.sharpe(R, RF) == pytest.approx(sharpe, rel=1e-12)
    # downside: sqrt((0^2 + 0.051^2 + 0^2)/3) * sqrt(252) = 0.051/sqrt(3)*sqrt(252)
    dd = 0.051 / math.sqrt(3) * math.sqrt(252)
    assert M.downside_deviation(x) == pytest.approx(dd, rel=1e-12)
    assert M.sortino(R, RF) == pytest.approx(x.mean() * 252 / dd, rel=1e-12)


def test_benchmark_relative():
    # beta = cov/var with sample divisors (cancel): cov = sum(dr*db)/2, var = sum(db^2)/2
    r, b = np.array(R), np.array(B)
    cov = ((r - r.mean()) * (b - b.mean())).sum() / 2
    var = ((b - b.mean()) ** 2).sum() / 2
    assert M.beta(R, B) == pytest.approx(cov / var, rel=1e-12)
    assert M.correlation(R, B) == pytest.approx(cov / math.sqrt(var * ((r - r.mean()) ** 2).sum() / 2), rel=1e-12)
    d = r - b                                    # 0.05, -0.03, 0.01
    te = d.std(ddof=1) * math.sqrt(252)
    assert M.tracking_error(R, B) == pytest.approx(te, rel=1e-12)
    assert M.information_ratio(R, B) == pytest.approx(d.mean() * 252 / te, rel=1e-12)
    # 1.05*0.98*1.01 = 1.03929 -> active = 0.0659 - 0.03929
    assert M.active_return(R, B) == pytest.approx(0.0659 - 0.03929, abs=1e-14)
    assert M.beta(B, B) == pytest.approx(1.0) and M.correlation(B, B) == pytest.approx(1.0)


def test_rolling_measures_need_full_windows():
    s = pd.Series([0.01, -0.02, 0.03, 0.00])
    b = pd.Series([0.02, -0.01, 0.01, 0.01])
    v = M.rolling_volatility(s, 3)
    assert v.iloc[:2].isna().all()
    assert v.iloc[2] == pytest.approx(np.std([0.01, -0.02, 0.03], ddof=1) * math.sqrt(252), rel=1e-12)
    rb = M.rolling_beta(s, b, 3)
    assert rb.iloc[3] == pytest.approx(M.beta([-0.02, 0.03, 0.00], [-0.01, 0.01, 0.01]), rel=1e-12)
    rc = M.rolling_correlation(s, b, 3)
    assert rc.iloc[3] == pytest.approx(M.correlation([-0.02, 0.03, 0.00], [-0.01, 0.01, 0.01]), rel=1e-12)


def test_portfolio_returns_and_risk_contribution():
    rets = pd.DataFrame({"A": [0.01, -0.02, 0.03], "B": [0.00, 0.01, -0.01]})
    w = pd.Series({"A": 0.6, "B": 0.4})
    # 0.6*0.01 + 0.4*0 = 0.006 ; 0.6*-0.02 + 0.4*0.01 = -0.008 ; 0.6*0.03 + 0.4*-0.01 = 0.014
    assert M.portfolio_returns(rets, w) == pytest.approx([0.006, -0.008, 0.014], abs=1e-15)
    rc = M.risk_contribution(rets, w)
    port_vol = M.ann_volatility(M.portfolio_returns(rets, w))
    assert rc["component_contribution"].sum() == pytest.approx(port_vol, rel=1e-12)
    assert rc["pct_contribution"].sum() == pytest.approx(1.0, rel=1e-12)
    with pytest.raises(ValueError, match="sum to"):
        M.portfolio_returns(rets, pd.Series({"A": 0.5, "B": 0.4}))


def test_nan_inputs_rejected():
    with pytest.raises(ValueError, match="NaN"):
        M.total_return([0.01, float("nan")])
