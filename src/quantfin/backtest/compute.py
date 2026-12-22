"""Run the Stage 05 walk-forward backtest from the warehouse and write data/backtest/*.parquet."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yaml

from quantfin import warehouse as wh
from quantfin.analytics import metrics as M
from quantfin.backtest import engine as E
from quantfin.paths import CONFIG_DIR, PROJECT_ROOT

BACKTEST_DIR = PROJECT_ROOT / "data" / "backtest"
MANIFEST = BACKTEST_DIR / "_manifest.json"
# Common inception at the close of 2015-01-02 (first execution); performance comparisons for every
# strategy and for SPY start with the first return after inception (BACKTEST_SPEC.md section 3).
INCEPTION_DATE = "2015-01-02"
BACKTEST_WINDOW = ("2015-01-05", "2026-11-30")


def load_configs() -> tuple[dict, dict]:
    project = yaml.safe_load((CONFIG_DIR / "project.yaml").read_text(encoding="utf-8"))
    bt = yaml.safe_load((CONFIG_DIR / "backtest.yaml").read_text(encoding="utf-8"))
    return project, bt


def load_inputs(con) -> dict:
    assets = con.execute("SELECT asset_key, ticker FROM core.dim_asset ORDER BY asset_key").df()
    r = con.execute("""SELECT r.date, a.ticker, r.total_return FROM core.fact_return_daily r
                       JOIN core.dim_asset a USING (asset_key)""").df()
    returns = r.pivot(index="date", columns="ticker", values="total_return")[list(assets["ticker"])]
    returns.index = pd.DatetimeIndex(returns.index)
    rf = con.execute("SELECT date, rf_daily FROM mart.risk_free_daily ORDER BY date").df().set_index("date")["rf_daily"]
    rf.index = pd.DatetimeIndex(rf.index)
    me = con.execute("SELECT date FROM core.dim_date WHERE is_month_end_trading_day ORDER BY date").df()["date"]
    build = con.execute("SELECT built_at_utc, git_commit, layers FROM audit.warehouse_build").fetchall()[0]
    snaps = dict(con.execute("SELECT source, snapshot_id FROM audit.source_snapshot WHERE is_pinned").fetchall())
    return {"assets": assets, "returns": returns, "rf": rf, "month_ends": pd.DatetimeIndex(me),
            "warehouse_build": build, "snapshots": snaps}


def run_strategies(inp: dict, project: dict, bt: dict) -> dict:
    p = E.params_from_config(project)
    sched = E.schedule(inp["returns"].index, inp["month_ends"], p)
    out = {}
    for s in bt["strategies"]:
        tl = E.targets(s, inp["returns"], inp["rf"], sched, p)
        daily, eod = E.simulate(inp["returns"], tl, p.cost_rate)
        out[s["code"]] = {"targets": tl, "daily": daily, "eod": eod}
    return {"params": p, "schedule": sched, "results": out}


def _metrics(r: pd.Series, rf: pd.Series, b: pd.Series, is_bench: bool) -> dict:
    vals = {"n_returns": len(r), "total_return": M.total_return(r), "cagr": M.cagr(r),
            "ann_volatility": M.ann_volatility(r), "downside_deviation": M.downside_deviation(r - rf),
            "sharpe": M.sharpe(r, rf), "sortino": M.sortino(r, rf), "max_drawdown": M.max_drawdown(r),
            "beta": M.beta(r, b), "correlation": M.correlation(r, b), "active_return": M.active_return(r, b),
            "excess_cagr": M.cagr(r) - M.cagr(b),
            "var_95": M.var_historical(r, 0.95), "es_95": M.es_historical(r, 0.95),
            "var_99": M.var_historical(r, 0.99), "es_99": M.es_historical(r, 0.99)}
    if not is_bench:
        vals["tracking_error"] = M.tracking_error(r, b)
        vals["information_ratio"] = M.information_ratio(r, b)
    return vals


def build_tables(inp: dict, project: dict, bt: dict, run: dict) -> dict[str, pd.DataFrame]:
    tickers = list(inp["assets"]["ticker"])
    akey = dict(zip(inp["assets"]["ticker"], inp["assets"]["asset_key"]))
    skey = {s["code"]: i for i, s in enumerate(bt["strategies"], start=1)}
    p = run["params"]
    T: dict[str, pd.DataFrame] = {}

    T["dim_strategy"] = pd.DataFrame([{
        "strategy_key": skey[s["code"]], "strategy_code": s["code"], "strategy_name": s["name"],
        "family": s["family"], "method": s["method"], "rebalancing": project["backtest"]["rebalance_frequency"],
        "estimation_window_months": p.estimation_window_months, "execution_lag_sessions": p.execution_lag_sessions,
        "transaction_cost_bps": project["backtest"]["transaction_cost_bps"],
        "max_weight": p.max_weight if s.get("apply_weight_cap") else None,
        "covariance": bt["estimation"]["covariance"] if s["method"] != "fixed" else None,
        "expected_returns": bt["estimation"]["expected_returns"] if s["method"] == "maximum_sharpe" else None,
    } for s in bt["strategies"]])

    reb, tw, daily_rows, eod_rows = [], [], [], []
    for code, res in run["results"].items():
        k = skey[code]
        turn = res["daily"].set_index("date")
        for n_reb, t in enumerate(res["targets"]):
            e = t["execution_date"]
            if n_reb == 0:   # inception: formation from cash (cost charged in the first return)
                reb_turnover = float(np.abs(t["weights"]).sum())
                reb_cost = p.cost_rate * reb_turnover
            else:
                reb_turnover, reb_cost = float(turn.loc[e, "turnover"]), float(turn.loc[e, "cost"])
            reb.append({"strategy_key": k, "signal_date": t["signal_date"], "execution_date": e,
                        "est_window_start": t["est_window_start"], "est_window_end": t["est_window_end"],
                        "n_obs": t["n_obs"], "turnover": reb_turnover, "cost": reb_cost,
                        "optimizer_success": t["success"], "optimizer_message": t["message"],
                        "fallback_used": t["fallback_used"], "cap_binding": t["cap_binding"],
                        "lw_shrinkage": t["lw_shrinkage"], "bayes_stein_phi": t["bayes_stein_phi"],
                        "ex_ante_volatility": t["ex_ante_volatility"]})
            for i, tk in enumerate(tickers):
                tw.append({"strategy_key": k, "signal_date": t["signal_date"], "asset_key": akey[tk],
                           "target_weight": float(t["weights"][i]),
                           "ex_ante_risk_contribution": float(t["ex_ante_risk_contribution"][i])})
        d = res["daily"].assign(strategy_key=k)
        daily_rows.append(d)
        me = res["eod"].loc[res["eod"].index.isin(inp["month_ends"])]
        long = me.stack().rename("weight").reset_index()
        long.columns = ["date", "ticker", "weight"]
        long["asset_key"] = long["ticker"].map(akey)
        eod_rows.append(long.assign(strategy_key=k)[["date", "strategy_key", "asset_key", "weight"]])

    T["strategy_rebalance"] = pd.DataFrame(reb)
    T["strategy_target_weight"] = pd.DataFrame(tw)
    T["strategy_return_daily"] = pd.concat(daily_rows, ignore_index=True)[
        ["date", "strategy_key", "gross_return", "turnover", "cost", "net_return"]]
    T["strategy_weight_month_end"] = pd.concat(eod_rows, ignore_index=True)

    # ---------------- metrics (Stage 04 definitions, net returns) over the backtest window
    start, end = map(pd.Timestamp, BACKTEST_WINDOW)
    idx = inp["returns"].index[(inp["returns"].index >= start) & (inp["returns"].index <= end)]
    rf, bench = inp["rf"].loc[idx], inp["returns"].loc[idx, "SPY"]
    series = {code: res["daily"].set_index("date")["net_return"].loc[idx] for code, res in run["results"].items()}
    series["SPY"] = bench
    mrows = []
    for code, r in series.items():
        vals = _metrics(r, rf, bench, code == "SPY")
        if code != "SPY":
            d = run["results"][code]["daily"].set_index("date").loc[idx]
            years = len(idx) / 252
            vals["annual_turnover"] = float(d["turnover"].sum() / years)
            vals["annual_cost_drag"] = float((1 + d["gross_return"]).prod() ** (252 / len(idx))
                                             - (1 + d["net_return"]).prod() ** (252 / len(idx)))
        for m, v in vals.items():
            mrows.append({"window_code": "BACKTEST", "series_code": code, "metric": m, "value": float(v)})
    T["strategy_metric"] = pd.DataFrame(mrows)

    # ---------------- stress episodes (found in the data) and results
    sp, sr = [], []
    for st in bt["stress"]:
        eps = E.drawdown_episodes(idx, inp["returns"].loc[idx, st["series"]].to_numpy(), st["threshold"])
        for n, ep in enumerate(eps, start=1):
            code = f"{st['code']}{n}"
            ep_start = ep["peak_date"] or pd.Timestamp(INCEPTION_DATE)   # W0 = inception close
            sp.append({"stress_code": code, "stress_type": st["code"], "label": st["label"], "series": st["series"],
                       "peak_date": ep_start, "trough_date": ep["trough_date"], "recovery_date": ep["recovery_date"],
                       "depth": ep["depth"]})
            # performance from the close of the peak date to the close of the trough date
            win = idx[(idx > ep_start) & (idx <= ep["trough_date"])]
            for scode, r in series.items():
                rr = r.loc[win]
                sr.append({"stress_code": code, "series_code": scode,
                           "total_return": M.total_return(rr), "max_drawdown": M.max_drawdown(rr),
                           "n_sessions": len(rr)})
    T["stress_period"] = pd.DataFrame(sp)
    T["strategy_stress_result"] = pd.DataFrame(sr)
    return T


def compute_all(verbose: bool = True) -> dict[str, pd.DataFrame]:
    project, bt = load_configs()
    con = wh.connect()
    try:
        inp = load_inputs(con)
    finally:
        con.close()
    run = run_strategies(inp, project, bt)
    tables = build_tables(inp, project, bt, run)
    BACKTEST_DIR.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, df in tables.items():
        path = BACKTEST_DIR / f"{name}.parquet"
        df.to_parquet(path, index=False)
        files[path.name] = {"rows": len(df), "columns": list(df.columns),
                            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        if verbose:
            print(f"  {name:26s} {len(df):>8,} rows")
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=PROJECT_ROOT,
                                capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        commit = None
    manifest = {"computed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "git_commit": commit, "config": ["config/project.yaml#backtest", "config/backtest.yaml"],
                "assumptions": project["backtest"],
                "inception_date": INCEPTION_DATE,
                "backtest_window": list(BACKTEST_WINDOW),
                "benchmark_cost_treatment": "SPY buy-and-hold market-index benchmark, no transaction costs",
                "inputs": {"warehouse_built_at_utc": inp["warehouse_build"][0],
                           "warehouse_git_commit": inp["warehouse_build"][1],
                           "warehouse_layers": inp["warehouse_build"][2],
                           "pinned_snapshots": inp["snapshots"]},
                "files": files}
    MANIFEST.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return tables
