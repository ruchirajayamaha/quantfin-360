"""Stage 04 analytics: cross-implementation checks, lineage and negative controls.

The SQL re-implementations (sql/tests/100-108) already check every KPI against DuckDB. These
tests add checks that SQL cannot express easily: regression coefficients against plain least
squares, Newey-West errors against a hand-written estimator, lineage of the analytics manifest,
and negative controls proving the analytics SQL tests detect corruption.
"""

import hashlib
import json
import shutil

import duckdb
import numpy as np
import pandas as pd
import pytest

from quantfin import warehouse as wh
from quantfin.analytics import compute as C
from quantfin.analytics.regression import FACTORS, newey_west_lags, ols_coefficients
from quantfin.paths import SQL_DIR

pytestmark = pytest.mark.skipif(not C.MANIFEST.is_file() or not wh.WAREHOUSE_PATH.is_file(),
                                reason="Stage 04 analytics not computed on this machine")


@pytest.fixture(scope="module")
def con():
    c = wh.connect()
    yield c
    c.close()


@pytest.fixture(scope="module")
def inputs(con):
    return C.load_inputs(con)


def _manual_newey_west(X: np.ndarray, y: np.ndarray, lags: int) -> np.ndarray:
    n, _ = X.shape
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    u = y - X @ b
    S = np.zeros((X.shape[1],) * 2)
    for lag in range(lags + 1):
        g = (X[lag:] * u[lag:, None]).T @ (X[: n - lag] * u[: n - lag, None])
        S += g if lag == 0 else (1 - lag / (lags + 1)) * (g + g.T)
    xtx_inv = np.linalg.inv(X.T @ X)
    return np.sqrt(np.diag(xtx_inv @ S @ xtx_inv))


def test_analytics_layer_built_and_recorded(con):
    assert "analytics" in wh.built_layers(con)
    run = con.execute("SELECT computed_at_utc, input_warehouse_built_at_utc FROM audit.analytics_run").fetchall()
    assert len(run) == 1


def test_manifest_hashes_and_pinned_inputs(con):
    m = json.loads(C.MANIFEST.read_text(encoding="utf-8"))
    for name, meta in m["files"].items():
        assert hashlib.sha256((C.ANALYTICS_DIR / name).read_bytes()).hexdigest() == meta["sha256"], name
    pinned = dict(con.execute("SELECT source, snapshot_id FROM audit.source_snapshot WHERE is_pinned").fetchall())
    assert m["inputs"]["pinned_snapshots"] == pinned


def test_equal_weight_portfolio_is_exactly_one_ninth(con):
    w = con.execute("""SELECT weight FROM analytics.portfolio_weight JOIN analytics.dim_portfolio USING (portfolio_key)
                       WHERE portfolio_code = 'EW9'""").fetchall()
    assert len(w) == 9 and all(v == 1 / 9 for (v,) in w)


@pytest.mark.parametrize("freq", ["daily", "monthly"])
def test_regression_coefficients_match_plain_least_squares(con, inputs, freq):
    coef = con.execute("""SELECT a.ticker, c.window_code, c.term, c.coefficient
                          FROM analytics.factor_regression_coef c JOIN core.dim_asset a USING (asset_key)
                          WHERE c.frequency = ?""", [freq]).df()
    windows = {w["code"]: w for w in C.load_config()["windows"]}
    for (ticker, wcode), g in coef.groupby(["ticker", "window_code"]):
        w = windows[wcode]
        if freq == "daily":
            fd = inputs["factors_daily"]
            idx = C.window_slice(inputs["daily"].index, w["start"], w["end"])
            idx = idx[idx <= fd.index.max()]
            y, X = inputs["daily"].loc[idx, ticker] - fd.loc[idx, "rf"], fd.loc[idx, FACTORS]
        else:
            fm, months = inputs["factors_monthly"], inputs["monthly"].index
            sel = months[(months >= w["start"][:7]) & (months <= w["end"][:7]) & (months <= fm.index.max())]
            y, X = inputs["monthly"].loc[sel, ticker] - fm.loc[sel, "rf"], fm.loc[sel, FACTORS]
        expected = ols_coefficients(y, X)
        got = g.set_index("term").loc[["alpha", *FACTORS], "coefficient"].to_numpy()
        np.testing.assert_allclose(got, expected, rtol=0, atol=1e-10, err_msg=f"{ticker} {wcode}")


def test_newey_west_errors_match_manual_estimator(con, inputs):
    fm, months = inputs["factors_monthly"], inputs["monthly"].index
    sel = months[(months >= "2015-01") & (months <= fm.index.max())]
    for ticker in ["SPY", "QQQ", "TLT", "GLD"]:
        y = (inputs["monthly"].loc[sel, ticker] - fm.loc[sel, "rf"]).to_numpy()
        X = np.column_stack([np.ones(len(sel)), fm.loc[sel, FACTORS].to_numpy()])
        manual = _manual_newey_west(X, y, newey_west_lags(len(sel)))
        got = con.execute("""SELECT std_error FROM analytics.factor_regression_coef c JOIN core.dim_asset a USING (asset_key)
                             WHERE a.ticker = ? AND frequency = 'monthly' AND window_code = 'REPORTING'
                             ORDER BY CASE term WHEN 'alpha' THEN 0 WHEN 'mkt_rf' THEN 1 WHEN 'smb' THEN 2
                                  WHEN 'hml' THEN 3 WHEN 'rmw' THEN 4 WHEN 'cma' THEN 5 ELSE 6 END""",
                          [ticker]).fetchall()
        np.testing.assert_allclose([v for (v,) in got], manual, rtol=1e-10, atol=0, err_msg=ticker)


def test_every_window_series_has_complete_metric_set(con):
    counts = con.execute("""SELECT series_code, count(*) FROM analytics.metric_reference
                            WHERE window_code = 'REPORTING' GROUP BY 1""").fetchall()
    per_series = dict(counts)
    assert len(per_series) == 11                       # 9 ETFs + 2 reference portfolios
    assert per_series["SPY"] == 17                     # no tracking error / IR vs itself
    assert all(v == 19 for k, v in per_series.items() if k != "SPY")


# ------------------------------------------------------------------ negative controls (analytics SQL tests)
CORRUPTIONS = {
    "101_portfolio_returns_recompute": "UPDATE analytics.portfolio_return_daily SET portfolio_return = portfolio_return + 1e-6 "
                                       "WHERE date = DATE '2022-06-13' AND portfolio_key = 1",
    "102_metric_reference_recompute": "UPDATE analytics.metric_reference SET value = value + 1e-6 "
                                      "WHERE window_code = 'Y2022' AND series_code = 'TLT' AND metric = 'sharpe'",
    "103_rolling_reference_recompute": "UPDATE analytics.rolling_reference SET rolling_vol_63 = rolling_vol_63 * 1.001 "
                                       "WHERE date = DATE '2020-03-16' AND series_code = 'SPY'",
    "105_risk_contribution_consistent": "UPDATE analytics.risk_contribution SET component_contribution = component_contribution + 0.001 "
                                        "WHERE portfolio_key = 2 AND window_code = 'FULL' AND asset_key = 1",
    "108_analytics_referential_integrity": "UPDATE analytics.correlation_matrix SET asset_key_2 = 99 "
                                           "WHERE window_code = 'COVID' AND asset_key_1 = 1 AND asset_key_2 = 2",
}


@pytest.mark.parametrize("name", list(CORRUPTIONS))
def test_analytics_negative_controls(name, tmp_path):
    path = tmp_path / "copy.duckdb"
    shutil.copy2(wh.WAREHOUSE_PATH, path)
    c = duckdb.connect(str(path))
    try:
        sql = (SQL_DIR / "tests" / f"{name}.sql").read_text(encoding="utf-8")
        assert len(c.sql(sql).fetchall()) == 0
        c.execute(CORRUPTIONS[name])
        assert len(c.sql(sql).fetchall()) > 0, f"{name} did not detect the corruption"
    finally:
        c.close()
