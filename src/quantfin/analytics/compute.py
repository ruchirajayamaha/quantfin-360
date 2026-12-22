"""Compute all Stage 04 reference analytics from the DuckDB warehouse.

Reads only from the warehouse (read-only connection) and writes parquet tables plus a lineage
manifest to data/analytics/. The warehouse build then loads them (sql/analytics) so they become
tested warehouse tables and Power BI exports.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantfin import warehouse as wh
from quantfin.analytics import metrics as M
from quantfin.analytics.regression import FACTORS, factor_regression
from quantfin.paths import CONFIG_DIR, PROJECT_ROOT

ANALYTICS_DIR = PROJECT_ROOT / "data" / "analytics"
MANIFEST = ANALYTICS_DIR / "_manifest.json"


def load_config() -> dict:
    return yaml.safe_load((CONFIG_DIR / "analytics.yaml").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ inputs
def load_inputs(con) -> dict:
    assets = con.execute("SELECT asset_key, ticker FROM core.dim_asset ORDER BY asset_key").df()
    r = con.execute("""
        SELECT r.date, a.ticker, r.total_return FROM core.fact_return_daily r
        JOIN core.dim_asset a USING (asset_key)""").df()
    daily = r.pivot(index="date", columns="ticker", values="total_return")[assets["ticker"]]
    daily.index = pd.DatetimeIndex(daily.index)
    rf = con.execute("SELECT date, rf_daily FROM mart.risk_free_daily ORDER BY date").df().set_index("date")["rf_daily"]
    rf.index = pd.DatetimeIndex(rf.index)
    fd = con.execute("SELECT * FROM core.fact_factor_daily ORDER BY date").df().set_index("date")
    fd.index = pd.DatetimeIndex(fd.index)
    fm = con.execute("SELECT * FROM core.fact_factor_monthly ORDER BY month_end_date").df().set_index("year_month")
    rm = con.execute("""
        SELECT m.year_month, a.ticker, m.total_return FROM core.fact_return_monthly m
        JOIN core.dim_asset a USING (asset_key)""").df()
    monthly = rm.pivot(index="year_month", columns="ticker", values="total_return")[assets["ticker"]]
    build = con.execute("SELECT built_at_utc, git_commit FROM audit.warehouse_build").fetchall()[0]
    snaps = con.execute("SELECT source, snapshot_id FROM audit.source_snapshot WHERE is_pinned ORDER BY source").fetchall()
    return {"assets": assets, "daily": daily, "rf": rf, "factors_daily": fd, "factors_monthly": fm,
            "monthly": monthly, "warehouse_build": build, "snapshots": dict(snaps)}


def window_slice(index: pd.DatetimeIndex, start: str, end: str) -> pd.DatetimeIndex:
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    if s not in index or e not in index:
        raise ValueError(f"window {start}..{end} must start and end on NYSE sessions")
    return index[(index >= s) & (index <= e)]


def portfolio_weights(cfg: dict, tickers: list[str]) -> dict[str, pd.Series]:
    out = {}
    for p in cfg["reference_portfolios"]:
        if p["weights"] == "equal":
            w = pd.Series(1.0 / len(tickers), index=tickers)
        else:
            w = pd.Series(p["weights"], dtype=float)
            unknown = set(w.index) - set(tickers)
            if unknown:
                raise ValueError(f"{p['code']}: unknown tickers {unknown}")
        if not np.isclose(w.sum(), 1.0, atol=1e-12):
            raise ValueError(f"{p['code']}: weights sum to {w.sum()}")
        out[p["code"]] = w
    return out


# ------------------------------------------------------------------ computations
def series_returns(inp: dict, weights: dict[str, pd.Series]) -> dict[str, tuple[str, pd.Series]]:
    daily = inp["daily"]
    out = {t: ("ETF", daily[t]) for t in daily.columns}
    for code, w in weights.items():
        out[code] = ("Reference portfolio", pd.Series(M.portfolio_returns(daily, w), index=daily.index))
    return out


def metric_reference(series: dict, inp: dict, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, dd_rows = [], []
    bench = inp["daily"][cfg["benchmark"]]
    for wdw in cfg["windows"]:
        idx = window_slice(inp["daily"].index, wdw["start"], wdw["end"])
        rf, b = inp["rf"].loc[idx], bench.loc[idx]
        for code, (stype, s) in series.items():
            r = s.loc[idx]
            vals = {
                "n_returns": len(r), "total_return": M.total_return(r), "cagr": M.cagr(r),
                "arithmetic_mean_annualized": float(r.mean() * M.A),
                "ann_volatility": M.ann_volatility(r), "downside_deviation": M.downside_deviation(r - rf),
                "sharpe": M.sharpe(r, rf), "sortino": M.sortino(r, rf), "max_drawdown": M.max_drawdown(r),
                "beta": M.beta(r, b), "correlation": M.correlation(r, b),
                "active_return": M.active_return(r, b), "excess_cagr": M.cagr(r) - M.cagr(b),
            }
            if code != cfg["benchmark"]:
                vals["tracking_error"] = M.tracking_error(r, b)
                vals["information_ratio"] = M.information_ratio(r, b)
            for c in cfg["var_confidence_levels"]:
                pct = int(round(c * 100))
                vals[f"var_{pct}"] = M.var_historical(r, c)
                vals[f"es_{pct}"] = M.es_historical(r, c)
            for k, v in vals.items():
                rows.append({"window_code": wdw["code"], "series_code": code, "series_type": stype,
                             "metric": k, "value": float(v)})
            peak, trough, rec = M.max_drawdown_dates(idx, r)
            dd_rows.append({"window_code": wdw["code"], "series_code": code, "max_drawdown": vals["max_drawdown"],
                            "peak_date": peak, "trough_date": trough, "recovery_date": rec})
    return pd.DataFrame(rows), pd.DataFrame(dd_rows)


def rolling_reference(series: dict, inp: dict, cfg: dict) -> pd.DataFrame:
    bench = inp["daily"][cfg["benchmark"]]
    frames = []
    for code, (stype, s) in series.items():
        f = pd.DataFrame({"date": s.index, "series_code": code, "series_type": stype})
        for n in cfg["rolling_windows"]:
            f[f"rolling_vol_{n}"] = M.rolling_volatility(s, n).to_numpy()
            f[f"rolling_beta_{n}"] = M.rolling_beta(s, bench, n).to_numpy()
            f[f"rolling_corr_{n}"] = M.rolling_correlation(s, bench, n).to_numpy()
        f["cumulative_return"] = M.cumulative_return(s)   # anchored at the FULL window start
        f["drawdown"] = M.drawdown_series(s)
        frames.append(f)
    out = pd.concat(frames, ignore_index=True)
    # the benchmark's beta/correlation with itself is identically 1; keep it explicit, not NaN noise
    return out


def factor_regressions(inp: dict, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    coefs, fits = [], []
    windows = {w["code"]: w for w in cfg["windows"]}
    fd, fm = inp["factors_daily"], inp["factors_monthly"]
    for wcode in cfg["factor_regression"]["windows"]:
        w = windows[wcode]
        for freq in cfg["factor_regression"]["frequencies"]:
            for _, a in inp["assets"].iterrows():
                if freq == "daily":
                    idx = window_slice(inp["daily"].index, w["start"], w["end"])
                    idx = idx[idx <= fd.index.max()]              # factor coverage
                    y = inp["daily"].loc[idx, a.ticker] - fd.loc[idx, "rf"]
                    X, ppy = fd.loc[idx, FACTORS], 252
                else:
                    months = inp["monthly"].index
                    sel = months[(months >= w["start"][:7]) & (months <= w["end"][:7]) & (months <= fm.index.max())]
                    y = inp["monthly"].loc[sel, a.ticker] - fm.loc[sel, "rf"]
                    X, ppy = fm.loc[sel, FACTORS], 12
                coef, fit = factor_regression(y, X, ppy)
                key = {"asset_key": int(a.asset_key), "frequency": freq, "window_code": wcode}
                coefs.append(coef.assign(**key))
                fit.update(key)
                fits.append(fit)
    c = pd.concat(coefs, ignore_index=True)[["asset_key", "frequency", "window_code", "term",
                                             "coefficient", "std_error", "t_stat", "p_value"]]
    f = pd.DataFrame(fits)
    for col in ("start_date", "end_date"):
        f[col] = f[col].map(lambda v: pd.Timestamp(f"{v}-01") + pd.offsets.MonthEnd(0) if isinstance(v, str) else pd.Timestamp(v))
    return c, f[["asset_key", "frequency", "window_code", "start_date", "end_date", "n_obs",
                 "r_squared", "adj_r_squared", "alpha_annualized", "alpha_t_stat", "nw_lags"]]


def correlation_matrix(inp: dict, cfg: dict) -> pd.DataFrame:
    rows = []
    key = dict(zip(inp["assets"]["ticker"], inp["assets"]["asset_key"]))
    for w in cfg["windows"]:
        idx = window_slice(inp["daily"].index, w["start"], w["end"])
        c = inp["daily"].loc[idx].corr()
        for t1 in c.index:
            for t2 in c.columns:
                rows.append({"window_code": w["code"], "asset_key_1": key[t1], "asset_key_2": key[t2],
                             "correlation": float(c.loc[t1, t2])})
    return pd.DataFrame(rows)


def risk_contributions(inp: dict, weights: dict, cfg: dict, pkeys: dict) -> pd.DataFrame:
    rows = []
    key = dict(zip(inp["assets"]["ticker"], inp["assets"]["asset_key"]))
    windows = {w["code"]: w for w in cfg["windows"]}
    for code, w in weights.items():
        for wcode in cfg["risk_contribution"]["windows"]:
            idx = window_slice(inp["daily"].index, windows[wcode]["start"], windows[wcode]["end"])
            rc = M.risk_contribution(inp["daily"].loc[idx], w)
            port_vol = float(rc["component_contribution"].sum())
            for t, row in rc.iterrows():
                if row["weight"] == 0:
                    continue
                rows.append({"portfolio_key": pkeys[code], "window_code": wcode, "asset_key": key[t],
                             "weight": row["weight"], "marginal_contribution": row["marginal_contribution"],
                             "component_contribution": row["component_contribution"],
                             "pct_contribution": row["pct_contribution"], "portfolio_volatility": port_vol})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ orchestration
def compute_all(verbose: bool = True) -> dict:
    cfg = load_config()
    con = wh.connect()
    try:
        inp = load_inputs(con)
    finally:
        con.close()
    tickers = list(inp["assets"]["ticker"])
    weights = portfolio_weights(cfg, tickers)
    pkeys = {p["code"]: i for i, p in enumerate(cfg["reference_portfolios"], start=1)}
    akey = dict(zip(inp["assets"]["ticker"], inp["assets"]["asset_key"]))
    series = series_returns(inp, weights)

    tables: dict[str, pd.DataFrame] = {}
    tables["dim_portfolio"] = pd.DataFrame([{
        "portfolio_key": pkeys[p["code"]], "portfolio_code": p["code"], "portfolio_name": p["name"],
        "portfolio_type": "Reference", "rebalancing": p["rebalancing"]} for p in cfg["reference_portfolios"]])
    tables["portfolio_weight"] = pd.DataFrame([{"portfolio_key": pkeys[c], "asset_key": akey[t], "weight": float(v)}
                                               for c, w in weights.items() for t, v in w.items() if v != 0])
    tables["portfolio_return_daily"] = pd.concat([
        pd.DataFrame({"date": s.index, "portfolio_key": pkeys[c], "portfolio_return": s.to_numpy()})
        for c, (t, s) in series.items() if t == "Reference portfolio"], ignore_index=True)
    tables["validation_window"] = pd.DataFrame([{
        "window_code": w["code"], "start_date": pd.Timestamp(w["start"]), "end_date": pd.Timestamp(w["end"]),
        "label": w["label"], "n_sessions": len(window_slice(inp["daily"].index, w["start"], w["end"]))}
        for w in cfg["windows"]])
    tables["metric_reference"], tables["drawdown_episode"] = metric_reference(series, inp, cfg)
    tables["rolling_reference"] = rolling_reference(series, inp, cfg)
    tables["factor_regression_coef"], tables["factor_regression_fit"] = factor_regressions(inp, cfg)
    tables["correlation_matrix"] = correlation_matrix(inp, cfg)
    tables["risk_contribution"] = risk_contributions(inp, weights, cfg, pkeys)

    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, df in tables.items():
        path = ANALYTICS_DIR / f"{name}.parquet"
        df.to_parquet(path, index=False)
        files[path.name] = {"rows": len(df), "columns": list(df.columns),
                            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        if verbose:
            print(f"  {name:24s} {len(df):>8,} rows")
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=PROJECT_ROOT,
                                capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        commit = None
    manifest = {"computed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "git_commit": commit, "config": "config/analytics.yaml",
                "inputs": {"warehouse_built_at_utc": inp["warehouse_build"][0],
                           "warehouse_git_commit": inp["warehouse_build"][1],
                           "pinned_snapshots": inp["snapshots"]},
                "files": files}
    MANIFEST.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return tables
