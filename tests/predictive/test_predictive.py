"""Compact Stage 06: formulas, absence of look-ahead, and optimality of the frontier."""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
import pytest
from scipy.stats import chi2

from quantfin import warehouse as wh
from quantfin.backtest.optimizers import ledoit_wolf
from quantfin.predictive import compute as C
from quantfin.predictive import forecast as F
from quantfin.predictive import frontier as EF

OUT = wh.PREDICTIVE_DIR
needs_data = pytest.mark.skipif(not wh.PREDICTIVE_MANIFEST.is_file(), reason="Stage 06 results not computed")


# ------------------------------------------------------------------ formulas on small examples
def test_ewma_matches_hand_calculation_and_closed_form():
    r = np.array([0.01, -0.02, 0.03])
    seed = (0.01 ** 2 + 0.02 ** 2) / 2
    assert F.ewma_volatility(r, 0.94, 2)[2] == pytest.approx(np.sqrt((0.94 * seed + 0.06 * 0.0009) * 252), abs=1e-15)
    x = np.random.default_rng(1).normal(0, 0.01, 400)
    weights = 0.06 * 0.94 ** np.arange(400 - 63)[::-1]
    closed = weights @ x[63:] ** 2 + 0.94 ** (400 - 63) * np.mean(x[:63] ** 2)
    assert F.ewma_volatility(x, 0.94, 63)[-1] == pytest.approx(np.sqrt(closed * 252), rel=1e-12)


def test_forecasts_and_var_do_not_use_the_future():
    x = np.random.default_rng(2).normal(0, 0.01, 600)
    y = x.copy()
    y[400:] *= 10                                       # change everything from position 400 on
    for f in (lambda a: F.ewma_volatility(a, 0.94, 63), lambda a: F.historical_volatility(a, 63)):
        assert np.array_equal(f(x)[:400], f(y)[:400], equal_nan=True) and f(x)[400] != f(y)[400]
    a, b = F.historical_var(x, 252, 0.95), F.historical_var(y, 252, 0.95)
    assert np.array_equal(a[:401], b[:401], equal_nan=True)     # the limit for day 400 ignores day 400 itself


def test_realised_volatility_and_errors():
    assert F.realised_volatility(np.array([9, 0.01, -0.01, 9]), 1, 2) == pytest.approx(0.01 * np.sqrt(252))
    with pytest.raises(ValueError):
        F.realised_volatility(np.zeros(5), 3, 3)
    e = F.forecast_errors([0.2, 0.1], [0.1, 0.4])
    assert (e["mae"], e["rmse"], e["bias"]) == pytest.approx((0.2, np.sqrt(0.05), -0.1))


def test_kupiec():
    lr, p = F.kupiec(50, 1000, 0.05)
    assert lr == pytest.approx(0, abs=1e-12) and p == pytest.approx(1)
    lr, p = F.kupiec(0, 250, 0.01)                              # known special case: -2 n ln(1 - p)
    assert lr == pytest.approx(-500 * np.log(0.99)) and p == pytest.approx(chi2.sf(lr, 1))
    assert F.kupiec(25, 250, 0.01)[1] < 1e-10


# ------------------------------------------------------------------ stored results
@pytest.fixture(scope="module")
def inputs():
    con = wh.connect()
    try:
        return C.load_inputs(con)
    finally:
        con.close()


@needs_data
def test_manifest_matches_files():
    for name, f in json.loads(wh.PREDICTIVE_MANIFEST.read_text(encoding="utf-8"))["files"].items():
        assert hashlib.sha256((OUT / name).read_bytes()).hexdigest() == f["sha256"], name


@needs_data
def test_forecast_schedule_and_baseline():
    fc = pd.read_parquet(OUT / "volatility_forecast.parquet")
    assert len(fc) == 11 * 2 * 142 and fc["series_key"].max() < 200
    assert (fc["origin_date"] < fc["target_start"]).all()
    g = fc[(fc.series_key == 1) & (fc.model_code == "EWMA94")]
    assert g["target_start"].min() == pd.Timestamp("2015-01-05")
    assert (g["origin_date"].to_numpy()[1:] == g["target_end"].to_numpy()[:-1]).all()        # no overlap, no gap
    ref = pd.read_parquet(wh.ANALYTICS_DIR / "rolling_reference.parquet")
    base = fc[(fc.model_code == "HIST63") & (fc.series_key == 1)].merge(
        ref[ref.series_code == "SPY"], left_on="origin_date", right_on="date")
    assert len(base) == 142 and np.abs(base.forecast_volatility - base.rolling_vol_63).max() < 1e-12


@needs_data
def test_frontier_is_optimal(inputs):
    cfg, project, analytics = C.load_configs()
    points = pd.read_parquet(OUT / "frontier_portfolio.parquet")
    weights = pd.read_parquet(OUT / "frontier_weight.parquet").pivot(index="point_key", columns="asset_key", values="weight")
    rng, cap = np.random.default_rng(3), project["backtest"]["max_weight"]
    assert cap == 0.40
    for w in analytics["windows"]:
        if w["code"] not in cfg["frontier"]["windows"]:
            continue
        r = inputs["r"].loc[w["start"]:w["end"], list(range(1, 10))].to_numpy()
        mu, (cov, shrink) = r.mean(axis=0) * 252, ledoit_wolf(r)
        assert 0 < shrink < 1
        p = points[(points.window_code == w["code"]) & (points.point_type == "Efficient frontier")].set_index("point_key")
        assert len(p) == 25
        W = weights.loc[p.index].to_numpy()
        assert np.allclose(W @ mu, p.expected_return, atol=1e-12)
        assert np.allclose(np.sqrt(np.einsum("ij,jk,ik->i", W, cov, W)), p.volatility, atol=1e-12)
        _, exact = EF.efficient_frontier(mu, cov, cap, 25)
        assert sum(exact) >= 23                                  # optimality conditions verified exactly
        # no random feasible portfolio lies above the frontier
        X = rng.dirichlet(np.full(9, 0.4), 60000)
        X = X[X.max(axis=1) <= cap]
        ret, vol = X @ mu, np.sqrt(np.einsum("ij,jk,ik->i", X, cov, X))
        inside = (ret >= p.expected_return.iloc[0]) & (ret <= p.expected_return.iloc[-1])
        assert inside.sum() > 5000
        gap = vol[inside] - np.interp(ret[inside], p.expected_return, p.volatility)
        for i in np.argsort(gap)[:60]:                           # the 60 strongest challengers, solved exactly
            target = ret[inside][i]
            start = W[np.abs(p.expected_return.to_numpy() - target).argmin()]
            best_w, _ = EF.frontier_weights(mu, cov, float(target), cap, start)
            assert vol[inside][i] >= np.sqrt(best_w @ cov @ best_w) - 1e-9
        assert vol.min() >= p.volatility.iloc[0] - 1e-12
        best = points[(points.window_code == w["code"]) & (points.point_type == "Maximum Sharpe")].iloc[0]
        rf = inputs["rf"].loc[w["start"]:w["end"]].mean() * 252
        assert best.sharpe_ratio >= p.sharpe_ratio.max() - 1e-9 and best.sharpe_ratio >= ((ret - rf) / vol).max()


@needs_data
def test_strategy_points_come_from_the_backtest():
    points = pd.read_parquet(OUT / "frontier_portfolio.parquet")
    s = points[(points.point_type == "Strategy") & (points.window_code == "REPORTING")].set_index("point_name")
    ref = pd.read_parquet(wh.BACKTEST_DIR / "strategy_metric.parquet")
    names = pd.read_parquet(wh.BACKTEST_DIR / "dim_strategy.parquet").set_index("strategy_code")["strategy_name"]
    vol = ref[(ref.metric == "ann_volatility") & (ref.series_code != "SPY")].set_index("series_code")["value"]
    for code, v in vol.items():
        assert s.loc[names[code], "volatility"] == pytest.approx(v, abs=1e-14)
    assert s["basis"].str.startswith("Out-of-sample").all()
    assert points.loc[points.point_type != "Strategy", "basis"].str.startswith("In-sample").all()