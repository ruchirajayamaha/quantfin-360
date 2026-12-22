"""Hand-checked unit tests for the backtest engine and optimisers (synthetic data only)."""

import numpy as np
import pandas as pd
import pytest

from quantfin.backtest import engine as E
from quantfin.backtest import optimizers as O


def test_simulate_drift_execution_and_costs_by_hand():
    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"])
    rets = pd.DataFrame({"A": [0.05, 0.10, -0.02, 0.01], "B": [0.00, 0.00, 0.02, 0.00]}, index=dates)
    targets = [{"execution_date": dates[0], "weights": np.array([0.5, 0.5])},
               {"execution_date": dates[2], "weights": np.array([0.2, 0.8])}]
    daily, eod = E.simulate(rets, targets, cost_rate=0.001)
    d = daily.set_index("date")
    # common inception at the close of day 0: no return row for day 0
    assert dates[0] not in d.index and d.index[0] == dates[1]
    # day 1 (first return): 0.5*0.10 + 0.5*0 = 0.05, and the formation cost (turnover 1 x 10 bp)
    assert d.loc[dates[1], "gross_return"] == pytest.approx(0.05, abs=1e-15)
    assert d.loc[dates[1], "turnover"] == pytest.approx(1.0) and d.loc[dates[1], "cost"] == pytest.approx(0.001)
    assert d.loc[dates[1], "net_return"] == pytest.approx(1.05 * 0.999 - 1, abs=1e-15)
    wa, wb = 0.55 / 1.05, 0.5 / 1.05           # drifted weights after day 1
    # day 2 (execution): return earned with drifted weights, then trade to 0.2/0.8
    g2 = wa * -0.02 + wb * 0.02
    assert d.loc[dates[2], "gross_return"] == pytest.approx(g2, abs=1e-15)
    wa2, wb2 = wa * 0.98 / (1 + g2), wb * 1.02 / (1 + g2)
    assert d.loc[dates[2], "turnover"] == pytest.approx(abs(0.2 - wa2) + abs(0.8 - wb2), abs=1e-15)
    cost = 0.001 * d.loc[dates[2], "turnover"]
    assert d.loc[dates[2], "net_return"] == pytest.approx((1 + g2) * (1 - cost) - 1, abs=1e-15)
    # day 3: new weights apply from the session after execution
    assert d.loc[dates[3], "gross_return"] == pytest.approx(0.2 * 0.01, abs=1e-15)
    assert eod.loc[dates[2]].tolist() == pytest.approx([0.2, 0.8])
    assert eod.loc[dates[0]].tolist() == pytest.approx([0.5, 0.5])          # held from the inception close
    # wealth from inception: 0.999 * 1.05 * (1 + g2)(1 - cost) * 1.002
    wealth = (1 + d["net_return"]).prod()
    assert wealth == pytest.approx(0.999 * 1.05 * (1 + g2) * (1 - cost) * 1.002, rel=1e-14)


def test_schedule_requires_full_window_and_next_session_execution():
    sessions = pd.bdate_range("2012-01-03", "2015-03-31")
    month_ends = pd.DatetimeIndex(pd.Series(sessions).groupby(sessions.to_period("M")).max().to_numpy())
    p = E.Params(36, 1, 0.001, 0.4, 0.0)
    s = E.schedule(sessions, month_ends, p)
    assert s["signal_date"].iloc[0] == pd.Timestamp("2014-12-31")       # first full 36 months
    assert (s["execution_date"] > s["signal_date"]).all()
    for row in s.itertuples():
        assert sessions[sessions.get_loc(row.signal_date) + 1] == row.execution_date
    assert pd.Timestamp("2015-03-31") not in set(s["signal_date"])     # execution would be outside data


def test_estimation_slice_excludes_future():
    idx = pd.bdate_range("2020-01-01", "2020-03-31")
    df = pd.DataFrame({"A": np.arange(len(idx), dtype=float)}, index=idx)
    win = E.estimation_slice(df, pd.Timestamp("2020-02-28"), pd.Timestamp("2020-01-31"))
    assert win.index.min() > pd.Timestamp("2020-01-31") and win.index.max() == pd.Timestamp("2020-02-28")


def test_cap_water_fill():
    w = O.cap_water_fill(np.array([0.7, 0.2, 0.1]), 0.5)
    # excess 0.2 goes to the others in proportion 2:1 -> 0.2 + 0.1333.., 0.1 + 0.0666..
    assert w.tolist() == pytest.approx([0.5, 0.2 + 0.2 * 2 / 3, 0.1 + 0.2 / 3])
    w = O.cap_water_fill(np.array([0.6, 0.39, 0.01]), 0.4)                  # needs two passes
    assert w.max() <= 0.4 + 1e-12 and w.sum() == pytest.approx(1.0)


def test_bayes_stein_limits():
    cov = np.diag([0.04, 0.09, 0.01])
    mu_eq = np.array([0.05, 0.05, 0.05])
    shrunk, phi = O.bayes_stein(mu_eq, cov, 500)
    assert phi == pytest.approx(1.0) and shrunk == pytest.approx(mu_eq)      # nothing to shrink
    shrunk, phi = O.bayes_stein(np.array([0.30, -0.10, 0.05]), cov, 500)
    assert 0 < phi < 1


def test_maximum_sharpe_falls_back_without_positive_returns():
    cov = np.diag([0.04, 0.09, 0.01])
    sol = O.maximum_sharpe(np.array([-0.01, -0.02, -0.005]), cov, 0.6)
    assert sol.fallback_used and sol.weights == pytest.approx(O.minimum_variance(cov, 0.6).weights)


def test_minimum_variance_diagonal_closed_form():
    cov = np.diag([0.04, 0.16, 0.01])                    # uncapped solution w ∝ 1/var = 25, 6.25, 100
    w = O.minimum_variance(cov, 1.0).weights
    expected = np.array([25, 6.25, 100]) / 131.25
    assert w == pytest.approx(expected, abs=1e-8)


def test_risk_parity_diagonal_closed_form():
    cov = np.diag([0.04, 0.16, 0.01])                    # ERC with zero correlation: w ∝ 1/sigma
    w = O.risk_parity(cov, 1.0).weights
    expected = np.array([5, 2.5, 10]) / 17.5
    assert w == pytest.approx(expected, abs=1e-7)


def test_drawdown_episodes():
    dates = pd.bdate_range("2024-01-01", periods=7)
    # wealth: 1.1, 0.88 (-20%), 1.12 (new high), 1.008 (-10%), 0.9 (-19.6%), 0.99, 0.95
    r = np.array([0.10, -0.20, 1.12 / 0.88 - 1, 1.008 / 1.12 - 1, 0.9 / 1.008 - 1, 0.1, 0.95 / 0.99 - 1])
    eps = E.drawdown_episodes(dates, r, -0.15)
    assert len(eps) == 2
    assert eps[0]["peak_date"] == dates[0] and eps[0]["trough_date"] == dates[1]
    assert eps[0]["recovery_date"] == dates[2] and eps[0]["depth"] == pytest.approx(-0.2)
    assert eps[1]["peak_date"] == dates[2] and eps[1]["trough_date"] == dates[4] and eps[1]["recovery_date"] is None
    assert E.drawdown_episodes(dates, r, -0.25) == []
