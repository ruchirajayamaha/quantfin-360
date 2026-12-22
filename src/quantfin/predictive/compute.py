"""Compute the compact Stage 06 results from the warehouse and write data/predictive/*.parquet."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yaml

from quantfin import warehouse as wh
from quantfin.analytics import metrics as M
from quantfin.backtest.optimizers import ledoit_wolf, maximum_sharpe
from quantfin.paths import CONFIG_DIR
from quantfin.predictive import forecast as F
from quantfin.predictive import frontier as EF

OUT = wh.PREDICTIVE_DIR
MANIFEST = wh.PREDICTIVE_MANIFEST
A = 252


def load_configs() -> tuple[dict, dict, dict]:
    read = lambda n: yaml.safe_load((CONFIG_DIR / n).read_text(encoding="utf-8"))  # noqa: E731
    return read("predictive.yaml"), read("project.yaml"), read("analytics.yaml")


def load_inputs(con) -> dict:
    """Daily returns by series key: ETFs (1-9), reference portfolios (101-102), strategies (201-206)."""
    df = con.execute("""
        SELECT date, asset_key AS series_key, total_return AS r FROM core.fact_return_daily
        UNION ALL SELECT date, 100 + portfolio_key, portfolio_return FROM analytics.portfolio_return_daily
        UNION ALL SELECT date, 200 + strategy_key, net_return FROM backtest.strategy_return_daily""").df()
    r = df.pivot(index="date", columns="series_key", values="r").sort_index()
    r.index = pd.DatetimeIndex(r.index)
    rf = con.execute("SELECT date, rf_daily FROM mart.risk_free_daily ORDER BY date").df().set_index("date")["rf_daily"]
    rf.index = pd.DatetimeIndex(rf.index)
    tickers = con.execute("SELECT ticker FROM core.dim_asset ORDER BY asset_key").df()["ticker"].tolist()
    names = dict(con.execute("SELECT 200 + strategy_key, strategy_name FROM backtest.dim_strategy").fetchall())
    build = con.execute("SELECT built_at_utc, git_commit FROM audit.warehouse_build").fetchall()[0]
    return {"r": r, "rf": rf, "tickers": tickers, "strategy_names": names, "build": build}


def model_forecast(model: dict, r: np.ndarray) -> np.ndarray:
    if "lambda" in model:
        return F.ewma_volatility(r, model["lambda"], model["seed_sessions"])
    return F.historical_volatility(r, model["window"])


def volatility_forecasts(r: pd.DataFrame, cfg: dict, step: int | None = None) -> pd.DataFrame:
    """Walk-forward forecasts. `step` defaults to the non-overlapping evaluation grid."""
    v, e = cfg["volatility_forecast"], cfg["evaluation"]
    h, step = v["horizon"], step or v["origin_step"]
    first = r.index.get_loc(pd.Timestamp(e["first_origin"]))
    last = r.index.get_loc(pd.Timestamp(e["end"]))
    origins = range(first, last - h + 1, step)
    rows = []
    for key in r.columns:
        x = r[key].to_numpy()
        for m in v["models"]:
            f = model_forecast(m, x)
            for t in origins:
                rows.append((key, m["code"], r.index[t], r.index[t + 1], r.index[t + h], f[t],
                             F.realised_volatility(x, t + 1, h)))
    return pd.DataFrame(rows, columns=["series_key", "model_code", "origin_date", "target_start", "target_end",
                                       "forecast_volatility", "realised_volatility"])


def forecast_summary(fc: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (key, model), g in fc.groupby(["series_key", "model_code"]):
        rows.append({"series_key": key, "model_code": model,
                     **F.forecast_errors(g["forecast_volatility"], g["realised_volatility"])})
    return pd.DataFrame(rows)


def var_backtest(r: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    v, e = cfg["var_backtest"], cfg["evaluation"]
    test = (r.index > pd.Timestamp(e["first_origin"])) & (r.index <= pd.Timestamp(e["end"]))
    daily, summary = [], []
    for key in r.columns:
        x = r[key].to_numpy()
        d = pd.DataFrame({"date": r.index[test], "series_key": key})
        for c in v["confidence_levels"]:
            n = round(c * 100)
            limit = F.historical_var(x, v["window"], c)[test]
            d[f"var_{n}"], d[f"breach_{n}"] = limit, x[test] < limit
            breaches, total = int(d[f"breach_{n}"].sum()), len(d)
            lr, p = F.kupiec(breaches, total, 1 - c)
            summary.append({"series_key": key, "confidence": c, "n_days": total, "breaches": breaches,
                            "breach_rate": breaches / total, "kupiec_lr": lr, "kupiec_p_value": p})
        daily.append(d)
    return pd.concat(daily, ignore_index=True), pd.DataFrame(summary)


def frontier_tables(inp: dict, cfg: dict, project: dict, analytics: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    f, cap = cfg["frontier"], project["backtest"]["max_weight"]
    windows = {w["code"]: w for w in analytics["windows"]}
    first_strategy_day = inp["r"][201].first_valid_index()
    points, weights = [], []
    for wi, code in enumerate(f["windows"], start=1):
        span = slice(windows[code]["start"], windows[code]["end"])
        r, rf = inp["r"].loc[span], float(inp["rf"].loc[span].mean() * A)
        etf = r[list(range(1, 10))].to_numpy()
        mu, (cov, _) = etf.mean(axis=0) * A, ledoit_wolf(etf)
        stats = lambda w: (float(mu @ w), float(np.sqrt(w @ cov @ w)))  # noqa: E731,B023

        ws, _ = EF.efficient_frontier(mu, cov, cap, f["points"])
        tangent = maximum_sharpe(mu - rf, cov, cap).weights
        tangent, _ = EF.frontier_weights(mu, cov, float(mu @ tangent), cap, tangent)
        in_sample = "In-sample (illustrative)"
        items = [("Efficient frontier", f"Frontier {i:02d}", in_sample, *stats(w), w) for i, w in enumerate(ws, 1)]
        items += [("Minimum variance", "Minimum variance", in_sample, *stats(ws[0]), ws[0]),
                  ("Maximum Sharpe", "Maximum Sharpe", in_sample, *stats(tangent), tangent)]
        items += [("Single ETF", t, in_sample, float(mu[i]), float(np.sqrt(cov[i, i])), None)
                  for i, t in enumerate(inp["tickers"])]
        for key, name in inp["strategy_names"].items():
            s = r.loc[r.index >= first_strategy_day, key]
            items.append(("Strategy", name, "Out-of-sample backtest (net of costs)", float(s.mean() * A),
                          M.ann_volatility(s), None))
        for order, (kind, name, basis, ret, vol, w) in enumerate(items, start=1):
            pk = wi * 100 + order
            points.append({"point_key": pk, "window_code": code, "window_label": windows[code]["label"], "basis": basis,
                           "point_type": kind, "point_name": name, "point_order": order, "expected_return": ret,
                           "volatility": vol, "sharpe_ratio": (ret - rf) / vol})
            if w is not None:
                weights += [{"point_key": pk, "asset_key": i + 1, "weight": float(x)} for i, x in enumerate(w)]
    return pd.DataFrame(points), pd.DataFrame(weights)


def compute_all(verbose: bool = True) -> dict[str, pd.DataFrame]:
    cfg, project, analytics = load_configs()
    con = wh.connect()
    try:
        inp = load_inputs(con)
    finally:
        con.close()
    r = inp["r"][[k for k in inp["r"].columns if k < 200]]       # full-history series only
    if r.isna().any().any():
        raise ValueError("returns contain gaps")
    fc = volatility_forecasts(r, cfg)
    var_daily, var_summary = var_backtest(r, cfg)
    points, weights = frontier_tables(inp, cfg, project, analytics)
    T = {"dim_forecast_model": pd.DataFrame([{"model_code": m["code"], "model_name": m["name"], "sort_order": i}
                                             for i, m in enumerate(cfg["volatility_forecast"]["models"], 1)]),
         "volatility_forecast": fc, "forecast_summary": forecast_summary(fc),
         "var_backtest": var_daily, "var_summary": var_summary,
         "frontier_portfolio": points, "frontier_weight": weights}
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, df in T.items():
        path = OUT / f"{name}.parquet"
        df.to_parquet(path, index=False)
        files[path.name] = {"rows": len(df), "columns": list(df.columns),
                            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        if verbose:
            print(f"  {name:22s} {len(df):>7,} rows")
    MANIFEST.write_text(json.dumps({
        "computed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "git_commit": wh._git_commit(),
        "config": "config/predictive.yaml", "assumptions": cfg, "weight_cap": project["backtest"]["max_weight"],
        "inputs": {"warehouse_built_at_utc": inp["build"][0], "warehouse_git_commit": inp["build"][1]},
        "files": files}, indent=2, default=str), encoding="utf-8")
    return T