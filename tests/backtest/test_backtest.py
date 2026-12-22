"""Stage 05 backtest on the real data: no-look-ahead, independent reconstruction, optimality,
reproducibility, assumption lineage and negative controls for the backtest SQL tests."""

import hashlib
import json
import shutil

import duckdb
import numpy as np
import pandas as pd
import pytest
import yaml

from quantfin import warehouse as wh
from quantfin.backtest import compute as C
from quantfin.backtest import engine as E
from quantfin.backtest import optimizers as O
from quantfin.paths import CONFIG_DIR, SQL_DIR

pytestmark = pytest.mark.skipif(not C.MANIFEST.is_file() or not wh.WAREHOUSE_PATH.is_file(),
                                reason="Stage 05 backtest not computed on this machine")


@pytest.fixture(scope="module")
def setup():
    project, bt = C.load_configs()
    con = wh.connect()
    try:
        inp = C.load_inputs(con)
    finally:
        con.close()
    p = E.params_from_config(project)
    sched = E.schedule(inp["returns"].index, inp["month_ends"], p)
    strategies = {s["code"]: s for s in bt["strategies"]}
    return {"project": project, "bt": bt, "inp": inp, "p": p, "sched": sched, "strategies": strategies}


@pytest.fixture(scope="module")
def stored():
    return {name: pd.read_parquet(C.BACKTEST_DIR / f"{name}.parquet")
            for name in ["dim_strategy", "strategy_rebalance", "strategy_target_weight", "strategy_return_daily"]}


def _target(setup, code, signal, returns=None):
    s = setup["strategies"][code]
    ret = setup["inp"]["returns"] if returns is None else returns
    row = setup["sched"].set_index("signal_date").loc[signal]
    win = E.estimation_slice(ret, signal, row["est_start_exclusive"])
    sol, _ = E.target_for(s, win, setup["inp"]["rf"].loc[win.index], list(ret.columns), setup["p"])
    return sol.weights


# ------------------------------------------------------------------ leakage
@pytest.mark.parametrize("code", ["SIV", "SMV", "SMS", "SRP"])
def test_weights_do_not_depend_on_future_data(setup, code):
    rng = np.random.default_rng(7)
    for signal in pd.to_datetime(["2016-06-30", "2020-02-28", "2022-09-30", "2026-10-30"]):
        before = _target(setup, code, signal)
        scrambled = setup["inp"]["returns"].copy()
        future = scrambled.index > signal                       # includes the execution session
        scrambled.loc[future] = rng.normal(0, 0.05, size=(future.sum(), scrambled.shape[1]))
        after = _target(setup, code, signal, scrambled)
        assert np.array_equal(before, after), f"{code} {signal.date()} uses data after its signal"


def test_execution_session_return_uses_previous_weights(setup, stored):
    """Changing the return on an execution session must not change that rebalance's target,
    and the session's gross return must be earned with the pre-trade (drifted) weights."""
    reb = stored["strategy_rebalance"]
    k = int(stored["dim_strategy"].set_index("strategy_code").loc["SMV", "strategy_key"])
    first = reb[(reb.strategy_key == k)].sort_values("signal_date").iloc[5]
    w0 = _target(setup, "SMV", first.signal_date)
    shocked = setup["inp"]["returns"].copy()
    shocked.loc[first.execution_date] = -0.5
    assert np.array_equal(w0, _target(setup, "SMV", first.signal_date, shocked))


# ------------------------------------------------------------------ independent reconstruction
def test_holdings_based_reconstruction_matches_engine(setup, stored):
    """Second accounting method: track dollar holdings instead of drifting weights."""
    rets = setup["inp"]["returns"]
    tw = stored["strategy_target_weight"]
    reb = stored["strategy_rebalance"]
    daily = stored["strategy_return_daily"]
    keys = dict(zip(setup["inp"]["assets"]["asset_key"], setup["inp"]["assets"]["ticker"]))
    for k in stored["dim_strategy"]["strategy_key"]:
        r = reb[reb.strategy_key == k].set_index("execution_date")
        t = tw[tw.strategy_key == k].pivot(index="signal_date", columns="asset_key", values="target_weight")
        t.columns = [keys[c] for c in t.columns]
        t = t[list(rets.columns)]
        exec_targets = {e: t.loc[row.signal_date].to_numpy() for e, row in r.iterrows()}
        inception = min(exec_targets)
        d = daily[daily.strategy_key == k].set_index("date")
        assert d.index.min() > inception
        # inception close: 1.0 of cash buys the first targets, paying 10 bp on turnover 1
        value = 1.0 * (1 - setup["p"].cost_rate * np.abs(exec_targets[inception]).sum())
        holdings, nav_prev = value * exec_targets[inception], 1.0
        for date in d.index:
            holdings = holdings * (1 + rets.loc[date].to_numpy())
            value = holdings.sum()
            if date in exec_targets:
                turnover = np.abs(exec_targets[date] - holdings / value).sum()
                value *= 1 - setup["p"].cost_rate * turnover
                holdings = value * exec_targets[date]
            assert value / nav_prev - 1 == pytest.approx(d.loc[date, "net_return"], abs=1e-12), (k, date)
            nav_prev = value


# ------------------------------------------------------------------ optimality
def _cov(setup, signal):
    row = setup["sched"].set_index("signal_date").loc[signal]
    win = E.estimation_slice(setup["inp"]["returns"], signal, row["est_start_exclusive"])
    return O.ledoit_wolf(win.to_numpy())[0], win


def test_minimum_variance_kkt_all_rebalances(setup):
    cap = setup["p"].max_weight
    for signal in setup["sched"]["signal_date"]:
        cov, _ = _cov(setup, signal)
        w = _target(setup, "SMV", signal)
        g = cov @ w                                                  # marginal variance (gradient / 2)
        interior = (w > 1e-6) & (w < cap - 1e-6)
        lam = g[interior].mean() if interior.any() else g[w > 1e-6].min()
        tol = 1e-9 * abs(lam)                                        # exact (active-set polished) optimum
        assert np.all(np.abs(g[interior] - lam) <= tol), signal
        assert np.all(g[w <= 1e-6] >= lam - tol), signal             # excluded assets would add variance
        assert np.all(g[w >= cap - 1e-6] <= lam + tol), signal       # capped assets want more weight


def test_risk_parity_equal_contributions_all_rebalances(setup):
    for signal in setup["sched"]["signal_date"]:
        cov, _ = _cov(setup, signal)
        w = _target(setup, "SRP", signal)
        assert w.max() < setup["p"].max_weight                       # cap never binds in this sample
        assert np.abs(O.risk_contributions(w, cov) - 1 / len(w)).max() < 1e-6, signal


def test_inverse_volatility_proportional_to_inverse_sigma(setup):
    for signal in setup["sched"]["signal_date"][::12]:
        cov, _ = _cov(setup, signal)
        w = _target(setup, "SIV", signal)
        raw = 1 / np.sqrt(np.diag(cov))
        assert w == pytest.approx(raw / raw.sum(), abs=1e-12)        # cap not binding (max < 40%)


def test_maximum_sharpe_beats_random_and_multistart_portfolios(setup):
    from scipy.optimize import minimize
    rng = np.random.default_rng(11)
    cap = setup["p"].max_weight
    for signal in setup["sched"]["signal_date"][::12]:
        cov, win = _cov(setup, signal)
        excess = win.sub(setup["inp"]["rf"].loc[win.index], axis=0)
        mu, _ = O.bayes_stein(excess.mean().to_numpy() * O.A, cov, len(win))
        w = _target(setup, "SMS", signal)
        sharpe = lambda x: (x @ mu) / np.sqrt(x @ cov @ x)
        best = sharpe(w)
        rand = rng.dirichlet(np.ones(9) * 0.3, 20000)
        rand = rand[(rand <= cap).all(axis=1)]
        assert best >= (rand @ mu / np.sqrt(np.einsum("ij,jk,ik->i", rand, cov, rand))).max() - 1e-12, signal
        for _ in range(5):                                            # direct non-convex formulation
            x0 = rng.dirichlet(np.ones(9))
            res = minimize(lambda x: -sharpe(x), x0, bounds=[(0, cap)] * 9, method="SLSQP",
                           constraints=[{"type": "eq", "fun": lambda x: x.sum() - 1}], options={"ftol": 1e-12, "maxiter": 1000})
            if res.success:
                assert best >= sharpe(res.x) - 1e-8, signal


# ------------------------------------------------------------------ reproducibility and lineage
def test_recompute_in_memory_is_identical(setup):
    run = C.run_strategies(setup["inp"], setup["project"], setup["bt"])
    tables = C.build_tables(setup["inp"], setup["project"], setup["bt"], run)
    for name, df in tables.items():
        on_disk = pd.read_parquet(C.BACKTEST_DIR / f"{name}.parquet")
        pd.testing.assert_frame_equal(df.reset_index(drop=True), on_disk, check_exact=True, check_dtype=False,
                                      obj=name)


def test_manifest_hashes_and_assumptions_unchanged():
    m = json.loads(C.MANIFEST.read_text(encoding="utf-8"))
    for name, meta in m["files"].items():
        assert hashlib.sha256((C.BACKTEST_DIR / name).read_bytes()).hexdigest() == meta["sha256"], name
    approved = yaml.safe_load((CONFIG_DIR / "project.yaml").read_text(encoding="utf-8"))["backtest"]
    assert m["assumptions"] == approved
    assert approved == {"rebalance_frequency": "monthly", "estimation_window_months": 36, "execution_lag_periods": 1,
                        "transaction_cost_bps": 10, "long_only": True, "max_weight": 0.40, "min_weight": 0.00}


def test_common_inception_convention(setup, stored):
    """Approved convention: inception at the 2015-01-02 close; comparisons from 2015-01-05 for all
    series; 10 bp formation cost in each strategy's first return; SPY cost-free."""
    from quantfin.analytics import metrics as M
    daily = stored["strategy_return_daily"]
    assert (daily.groupby("strategy_key")["date"].min() == pd.Timestamp("2015-01-05")).all()
    first = daily.sort_values("date").groupby("strategy_key").first()
    assert np.allclose(first["net_return"], (1 + first["gross_return"]) * (1 - 0.001) - 1, atol=1e-15)
    m = pd.read_parquet(C.BACKTEST_DIR / "strategy_metric.parquet").set_index(["series_code", "metric"])["value"]
    idx = setup["inp"]["returns"].index
    idx = idx[(idx >= pd.Timestamp("2015-01-05")) & (idx <= pd.Timestamp("2026-11-30"))]
    spy, rf = setup["inp"]["returns"].loc[idx, "SPY"], setup["inp"]["rf"].loc[idx]
    assert m[("SPY", "cagr")] == pytest.approx(M.cagr(spy), abs=1e-15)          # SPY measured from 2015-01-05
    assert m[("SPY", "sharpe")] == pytest.approx(M.sharpe(spy, rf), abs=1e-15)
    n = {s: m[(s, "n_returns")] for s in m.index.get_level_values(0).unique()}
    assert len(set(n.values())) == 1 and next(iter(n.values())) == len(idx)    # same window for every series
    assert ("SPY", "annual_cost_drag") not in m.index                            # benchmark carries no costs
    manifest = json.loads(C.MANIFEST.read_text(encoding="utf-8"))
    assert manifest["inception_date"] == "2015-01-02" and manifest["backtest_window"][0] == "2015-01-05"


def test_all_solves_succeeded_without_fallback(stored):
    reb = stored["strategy_rebalance"]
    assert reb["optimizer_success"].all() and not reb["fallback_used"].any()
    assert reb.groupby("strategy_key").size().eq(143).all()


# ------------------------------------------------------------------ negative controls (backtest SQL tests)
CORRUPTIONS = {
    "201_backtest_schedule_no_lookahead": "UPDATE backtest.strategy_rebalance SET est_window_end = execution_date "
                                          "WHERE strategy_key = 4 AND signal_date = DATE '2020-02-28'",
    "203_backtest_cost_accounting": "UPDATE backtest.strategy_return_daily SET cost = cost * 0.5 "
                                    "WHERE strategy_key = 5 AND date = DATE '2020-03-02'",
    "204_backtest_static_weights": "UPDATE backtest.strategy_target_weight SET target_weight = 0.61 "
                                   "WHERE strategy_key = 1 AND signal_date = DATE '2019-05-31' AND asset_key = 1",
    "205_backtest_metrics_recompute": "UPDATE backtest.strategy_metric SET value = value + 1e-6 "
                                      "WHERE series_code = 'SMS' AND metric = 'sharpe'",
    "206_backtest_stress_recompute": "UPDATE backtest.strategy_stress_result SET total_return = total_return + 1e-6 "
                                     "WHERE stress_code = 'EQ4' AND series_code = 'SRP'",
    "208_backtest_common_inception": "UPDATE backtest.strategy_return_daily SET turnover = 0, cost = 0, net_return = gross_return "
                                     "WHERE strategy_key = 3 AND date = DATE '2015-01-05'",
}


@pytest.mark.parametrize("name", list(CORRUPTIONS))
def test_backtest_negative_controls(name, tmp_path):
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
        path.unlink(missing_ok=True)
