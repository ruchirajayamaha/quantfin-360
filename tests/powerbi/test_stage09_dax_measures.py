"""Stage 09 acceptance tests: DAX measures of powerbi/QUANTFIN360.

The numbers under test were produced by the *model's own measures*, executed in Power BI Desktop by
scripts/run_dax.ps1 (queries in tests/powerbi/dax) and stored in
docs/powerbi/evidence/stage09_dax_results.json. They are compared with

* the stored Stage 04 and Stage 05 Python references, and
* an independent Python recalculation from data/powerbi for filters that have no stored reference.

Tolerances are the approved ones (docs/analytics/METRIC_DEFINITIONS.md): 1e-9 for returns and risk,
1e-8 for ratios.
"""

from __future__ import annotations

import json
import math
import re

import numpy as np
import pandas as pd
import pytest
from test_stage07_power_query import DEF, EXPORTS, PROJECT_ROOT, tables

from quantfin.analytics import metrics as M

RESULTS = PROJECT_ROOT / "docs" / "powerbi" / "evidence" / "stage09_dax_results.json"
DAX_DIR = PROJECT_ROOT / "tests" / "powerbi" / "dax"
ANALYTICS, BACKTEST = PROJECT_ROOT / "data" / "analytics", PROJECT_ROOT / "data" / "backtest"
TOL, TOL_RATIO = 1e-9, 1e-8
RATIOS = {"sharpe", "sortino", "beta", "correlation", "information_ratio", "rolling_beta_63", "rolling_beta_252"}
INCEPTION = pd.Timestamp("2015-01-05")
FOLDERS = {
    "1 Performance": {"Daily Return", "Total Return", "Cumulative Return", "CAGR", "Average Annual Return", "Growth of $10,000"},
    "2 Risk": {"Annualized Volatility", "Sharpe Ratio", "Sortino Ratio", "Maximum Drawdown", "Historical VaR 95%",
               "Historical VaR 99%", "Expected Shortfall 95%", "Expected Shortfall 99%"},
    "3 Benchmark Comparison": {"Benchmark Return", "Excess Return vs Benchmark", "Excess CAGR vs Benchmark",
                               "Beta vs Benchmark", "Correlation with Benchmark", "Tracking Error", "Information Ratio"},
    "4 Rolling and Time Intelligence": {"MTD Return", "QTD Return", "YTD Return", "Rolling Return (252D)",
                                        "Rolling Volatility (63D)", "Rolling Volatility (252D)",
                                        "Rolling Beta (63D)", "Rolling Beta (252D)"},
    "5 Portfolio": {"Portfolio Weight", "Strategy Target Weight", "Asset Return Contribution", "Asset Risk Contribution",
                    "Asset Risk Share", "Strategy Expected Risk Share"},
    "6 Trading Costs": {"Total Turnover", "Annualized Turnover", "Total Transaction Costs", "Annual Cost Drag"},
    "7 Selection Info": {"Trading Sessions", "Period Shown", "Selection Status"},
    "Helpers": {"Valid Selection", "Common Inception", "Period Start", "Period End", "As-Of Date", "As-Of Session",
                "Base Return", "Base Benchmark Return", "Base Risk-Free Return", "Base Compound Return",
                "Base Volatility", "Base Beta"},
}


# ------------------------------------------------------------------ static: the measures in the model
def measures() -> dict[str, dict]:
    lines = (DEF / "tables" / "Returns.tmdl").read_text(encoding="utf-8").split("\n")
    out, cur = {}, None
    for i, line in enumerate(lines):
        if line.startswith("\tmeasure "):
            name, expr = re.match(r"\tmeasure ('(?:[^']|'')+'|\S+) =(.*)$", line).groups()
            cur = {"dax": [expr], "hidden": False, "description": lines[i - 1].strip() if lines[i - 1].startswith("\t///") else None}
            out[name.strip("'")] = cur
        elif line.startswith(("\tcolumn ", "\tpartition ")):
            cur = None
        elif cur is not None:
            m = re.match(r"^\t\t(\w+): (.+)$", line)
            if m:
                cur[m.group(1)] = m.group(2).strip()
            elif line == "\t\tisHidden":
                cur["hidden"] = True
            elif line.startswith("\t\t\t"):
                cur["dax"].append(line.strip())
    for v in out.values():
        v["dax"] = "\n".join(v["dax"])
    return out


def test_measure_inventory_and_display_folders():
    ms = {n: v for n, v in measures().items() if v["displayFolder"] in FOLDERS}      # later stages add folders
    assert {f: {n for n, v in ms.items() if v["displayFolder"] == f} for f in FOLDERS} == FOLDERS
    assert len(ms) == 54 and sum(not v["hidden"] for v in ms.values()) == 42
    assert {n for n, v in ms.items() if v["hidden"]} == FOLDERS["Helpers"]


def test_every_measure_is_described_and_formatted():
    for n, v in measures().items():
        assert v["description"], n
        text = v["displayFolder"] == "10 Dashboard Display" and n.startswith(
            ("Title", "Header", "Frontier Info", "Comparison Period", "Data Coverage", "Selected Name", "VaR Test Result",
             "Portfolio Type Note", "Return Contribution Note", "Risk Share Note", "Risk Table Note",
             "Insight ", "Stress Info"))   # final refinement: key-finding and tooltip sentences
        if not text and n not in {"Valid Selection", "Period Shown", "Selection Status", "Forecast Status"}:
            assert v.get("formatString"), n


def test_dax_quality_rules():
    for n, v in measures().items():
        code = re.sub(r"//.*", "", v["dax"])
        for division in re.findall(r"[^\n]*\s/\s[^\n]*", code):     # only constant-by-session divisions, all guarded
            assert re.search(r"252 / Sessions", division), (n, division)
        assert "IFERROR" not in code and "ISERROR" not in code, n
        if v["displayFolder"] in {"1 Performance", "2 Risk", "4 Rolling and Time Intelligence"}:
            assert "[Valid Selection]" in code or "[Trading Sessions]" in code or "ValueAtRisk" in code or "Growth" in code, n


def test_only_measures_were_added_to_the_model():
    assert sum(t["measures"] for t in tables().values()) == len(measures()) == tables()["Returns"]["measures"]
    text = "".join(p.read_text(encoding="utf-8") for p in DEF.rglob("*.tmdl"))
    assert not re.search(r"(?m)^\tcolumn .* = |= calculated$|^\t*calculationGroup|^function ", text)


def test_documentation_prints_the_real_dax():
    """DAX_MEASURES.md must show exactly the formulas stored in the model."""
    doc = (PROJECT_ROOT / "docs" / "powerbi" / "DAX_MEASURES.md").read_text(encoding="utf-8")
    flat = lambda s: re.sub(r"\s+", " ", s).strip()  # noqa: E731
    blocks = {flat(b) for b in re.findall(r"(?ms)^```dax\n(.*?)^```", doc)}
    for n, v in measures().items():
        assert flat(f"{n} = {v['dax']}") in blocks, n


def test_queries_call_model_measures_not_local_definitions():
    files = sorted(DAX_DIR.glob("*.dax"))
    assert len(files) == 15
    text = "".join(f.read_text(encoding="utf-8") for f in files)
    assert "DEFINE" not in text and "MEASURE" not in text
    used = set(re.findall(r"(?<!['\w])\[([^\]]+)\]", text))
    visible = {n for n, v in measures().items() if not v["hidden"] and v["displayFolder"] in FOLDERS}
    assert used == visible, (visible - used, used - visible)         # every visible measure is executed


# ------------------------------------------------------------------ live results vs Python
@pytest.fixture(scope="module")
def dax() -> dict[str, pd.DataFrame]:
    if not RESULTS.exists() or not (EXPORTS / "_export_manifest.json").exists():
        pytest.skip("no Stage 09 results (run scripts/run_dax.ps1 with the project open) or no exports")
    queries = json.loads(RESULTS.read_text(encoding="utf-8-sig"))["queries"]
    assert not {k for k, v in queries.items() if "error" in v}
    out = {k: pd.DataFrame(v["rows"], columns=v["columns"]) for k, v in queries.items()}
    for d in out.values():
        if "Date" in d:
            d["Date"] = pd.to_datetime(d["Date"])
    return out


@pytest.fixture(scope="module")
def data() -> dict:
    """Daily returns of all 17 series, benchmark and risk-free rate, from the Power BI exports."""
    read = lambda f, c: pd.read_csv(EXPORTS / f, parse_dates=[c])  # noqa: E731
    assets = pd.read_csv(EXPORTS / "dim_asset.csv").set_index("asset_key")["ticker"]
    ports = pd.read_csv(EXPORTS / "dim_portfolio.csv").set_index("portfolio_key")["portfolio_code"]
    strats = pd.read_csv(EXPORTS / "dim_strategy.csv").set_index("strategy_key")["strategy_code"]
    r = {}
    for k, g in read("fact_return_daily.csv", "date").groupby("asset_key"):
        r[assets[k]] = g.set_index("date")["total_return"]
    for k, g in read("fact_portfolio_return_daily.csv", "date").groupby("portfolio_key"):
        r[ports[k]] = g.set_index("date")["portfolio_return"]
    costs = {}
    for k, g in read("fact_strategy_return_daily.csv", "date").groupby("strategy_key"):
        r[strats[k]] = g.set_index("date")["net_return"]
        costs[strats[k]] = g.set_index("date")[["gross_return", "turnover", "cost"]]
    rf = read("fact_risk_free_daily.csv", "date").set_index("date")["rf_daily"]
    return {"r": {k: v.sort_index() for k, v in r.items()}, "rf": rf, "costs": costs,
            "etfs": list(assets), "ports": list(ports), "strategies": list(strats)}


def close(got, want, metric, where):
    tol = TOL_RATIO if metric in RATIOS else TOL
    if want is None or (isinstance(want, float) and math.isnan(want)):
        assert got is None or pd.isna(got), (where, metric, got, "expected blank")
    else:
        assert got is not None and not pd.isna(got), (where, metric, "blank", want)
        assert abs(float(got) - float(want)) <= tol, (where, metric, got, want, abs(got - want))


def py_metrics(r: pd.Series, d: dict, is_benchmark: bool) -> dict:
    """Independent recalculation of every core metric; undefined values are None (= blank in DAX)."""
    b, rf, n = d["r"]["SPY"].loc[r.index], d["rf"].loc[r.index], len(r)
    two = n >= 2
    te = None if not two else (0.0 if is_benchmark else M.tracking_error(r, b))
    return {
        "n_returns": n, "total_return": M.total_return(r), "cagr": M.cagr(r),
        "arithmetic_mean_annualized": r.mean() * 252, "ann_volatility": M.ann_volatility(r) if two else None,
        "sharpe": M.sharpe(r, rf) if two else None, "sortino": M.sortino(r, rf),
        "max_drawdown": M.max_drawdown(r),
        "var_95": M.var_historical(r, .95), "es_95": M.es_historical(r, .95),
        "var_99": M.var_historical(r, .99), "es_99": M.es_historical(r, .99),
        "beta": M.beta(r, b) if two else None, "correlation": M.correlation(r, b) if two else None,
        "active_return": M.active_return(r, b), "excess_cagr": M.cagr(r) - M.cagr(b),
        "tracking_error": te, "information_ratio": None if is_benchmark or not two else M.information_ratio(r, b),
        "benchmark_return": M.total_return(b)}


def compare_frame(df, keys, want: dict, columns):
    n = 0
    for row in df.to_dict("records"):
        key = tuple(row[k] for k in keys)
        for c in columns:
            close(row[c], want[key].get(c), c, key)
            n += 1
    return n


def test_stage04_reference_all_windows(dax):
    ref = pd.read_parquet(ANALYTICS / "metric_reference.parquet")
    got = dax["01_windows_etf_reference"].set_index(["Window Code", "Series Code"])
    assert len(got) == 66
    checked, skipped = 0, set()
    for r in ref.itertuples():
        if r.metric not in got.columns:
            skipped.add(r.metric)
            continue
        close(got.loc[(r.window_code, r.series_code), r.metric], r.value, r.metric, (r.window_code, r.series_code))
        checked += 1
    assert skipped == {"downside_deviation"}      # internal step of the Sortino Ratio, not a measure
    assert checked == 1242 - 66


def test_stage05_backtest_reference(dax):
    ref = pd.read_parquet(BACKTEST / "strategy_metric.parquet")
    got = dax["02_backtest_strategies"].set_index("Series Code")
    assert set(got["period"]) == {"2015-01-05 to 2026-11-30 (2,994 sessions)"}     # common inception, SPY included
    checked = 0
    for r in ref.itertuples():
        if r.metric != "downside_deviation":
            close(got.loc[r.series_code, r.metric], r.value, r.metric, r.series_code)
            checked += 1
    assert checked == 136 - 7
    assert pd.isna(got.loc["SPY", "annual_turnover"]) and pd.isna(got.loc["SPY", "information_ratio"])


def test_stage05_stress_reference(dax):
    ref = pd.read_parquet(BACKTEST / "strategy_stress_result.parquet").set_index(["stress_code", "series_code"])
    got = dax["03_stress_periods"].set_index(["Stress Code", "Series Code"])
    assert set(got.index) == set(ref.index) and len(got) == 56
    for key, r in ref.iterrows():
        for c in ("n_sessions", "total_return", "max_drawdown"):
            close(got.loc[key, c], r[c], c, key)


def _rolling_expected(r: pd.Series, b: pd.Series) -> pd.DataFrame:
    g = 1 + r
    per = lambda f: g.groupby(r.index.to_period(f)).cumprod() - 1  # noqa: E731
    cum = g.cumprod() - 1
    log = np.log1p(r)
    return pd.DataFrame({
        "mtd": per("M"), "qtd": per("Q"), "ytd": per("Y"),
        "rolling_return_252": np.expm1(log.rolling(252, min_periods=252).sum()),
        "rolling_vol_63": r.rolling(63).apply(M.ann_volatility, raw=True),
        "rolling_vol_252": r.rolling(252).apply(M.ann_volatility, raw=True),
        "cumulative_return": cum, "growth": (1 + cum) * 10000})


def test_rolling_and_to_date_measures(dax, data):
    """Last session of every quarter for all 17 series; ETFs and portfolios also against the stored Stage 04 series."""
    stored = pd.read_parquet(ANALYTICS / "rolling_reference.parquet").set_index(["series_code", "date"])
    days = data["r"]["SPY"].index
    last_session = {f"{q.year}-Q{q.quarter}": g.max() for q, g in pd.Series(days, days).groupby(days.to_period("Q"))}
    checked = 0
    for name, start in (("04_rolling_etf_reference", None), ("05_rolling_strategies", INCEPTION)):
        for code, g in dax[name].groupby("Series Code"):
            full, bench = data["r"][code], data["r"]["SPY"]
            exp_full = _rolling_expected(full, bench)                           # look-back uses all history
            exp = _rolling_expected(full[full.index >= start] if start is not None else full, bench)
            for row in g.to_dict("records"):
                d = last_session[row["Year-Quarter"]]
                for c in ("mtd", "qtd", "ytd", "cumulative_return"):
                    close(row[c], exp.loc[d, c], c, (code, d)); checked += 1
                close(row["growth"] / 10000, exp.loc[d, "growth"] / 10000, "growth", (code, d))
                for c in ("rolling_return_252", "rolling_vol_63", "rolling_vol_252"):
                    close(row[c], exp_full.loc[d, c], c, (code, d)); checked += 1
                pos = full.index.get_loc(d) + 1
                for n in (63, 252):
                    win = full.iloc[max(pos - n, 0):pos]
                    want = M.beta(win, bench.loc[win.index]) if len(win) == n else None
                    close(row[f"rolling_beta_{n}"], want, f"rolling_beta_{n}", (code, d)); checked += 1
                if name.startswith("04"):
                    s = stored.loc[(code, d)]
                    for c in ("rolling_vol_63", "rolling_vol_252", "rolling_beta_63", "rolling_beta_252", "cumulative_return"):
                        close(row[c], float(s[c]), c, ("stored", code, d)); checked += 1
    assert checked > 12000


def test_risk_and_return_contributions(dax, data):
    ref = pd.read_parquet(ANALYTICS / "risk_contribution.parquet")
    got = dax["06_risk_contribution"]
    got = got[got["component"].notna()].set_index(["Series Code", "Window Code", "Ticker"])
    win = pd.read_parquet(ANALYTICS / "validation_window.parquet").set_index("window_code")
    assert len(got) == len(ref) * 2 == 66       # stored reference covers 3 windows, DAX all 6
    checked = 0
    for r in ref.itertuples():
        key = (data["ports"][r.portfolio_key - 1], r.window_code, data["etfs"][r.asset_key - 1])
        for c, w in (("weight", r.weight), ("component", r.component_contribution), ("share", r.pct_contribution)):
            close(got.loc[key, c], w, c, key); checked += 1
    for (code, w, ticker), row in got.iterrows():
        a = data["r"][ticker].loc[win.start_date[w]:win.end_date[w]]
        close(row["return_contribution"], row["weight"] * a.mean() * 252, "return_contribution", (code, w, ticker))
    for (code, w), g in got.groupby(level=[0, 1]):
        p = data["r"][code].loc[win.start_date[w]:win.end_date[w]]
        close(g["component"].sum(), M.ann_volatility(p), "sum of risk", (code, w))
        close(g["return_contribution"].sum(), p.mean() * 252, "sum of return", (code, w))
        close(g["share"].sum(), 1.0, "sum of shares", (code, w))
    assert checked == 99


def test_strategy_weights(dax, data):
    w = pd.read_parquet(BACKTEST / "strategy_weight_month_end.parquet")
    t = pd.read_parquet(BACKTEST / "strategy_target_weight.parquet")
    key = lambda d, col: pd.Series(d[col].dt.strftime("%Y-%m"))  # noqa: E731
    w["k"] = list(zip(key(w, "date"), w.strategy_key.map(lambda k: data["strategies"][k - 1]), w.asset_key.map(lambda k: data["etfs"][k - 1])))
    t["k"] = list(zip(key(t, "signal_date"), t.strategy_key.map(lambda k: data["strategies"][k - 1]), t.asset_key.map(lambda k: data["etfs"][k - 1])))
    w, t = w.set_index("k"), t.set_index("k")
    got = dax["07_strategy_weights"]
    assert len(got) == 11 * 6 * 9
    for r in got.to_dict("records"):
        k = (r["Year-Month"], r["Series Code"], r["Ticker"])
        close(r["weight"], w.loc[[k], "weight"].iloc[0], "weight", k)
        close(r["target"], t.loc[[k], "target_weight"].iloc[0], "target", k)
        close(r["risk_share"], t.loc[[k], "ex_ante_risk_contribution"].iloc[0], "risk_share", k)


def test_calendar_year_date_slicer(dax, data):
    """Every year x 17 series. Strategies are in the selection, so all start at the common inception."""
    got, want = dax["08_calendar_years"], {}
    for code, r in data["r"].items():
        for y, g in r[r.index >= INCEPTION].groupby(r[r.index >= INCEPTION].index.year):
            want[(y, code)] = py_metrics(g, data, code == "SPY")
            if code in data["costs"]:
                c = data["costs"][code].loc[g.index]
                want[(y, code)] |= {"turnover": c["turnover"].sum(), "costs": c["cost"].sum()}
    assert {(r["Year"], r["Series Code"]) for r in got.to_dict("records")} == set(want) and len(got) == 204
    n = compare_frame(got, ["Year", "Series Code"], want, [c for c in got.columns if c not in ("Year", "Series Code")])
    assert n == 204 * 21


def test_window_stress_and_date_filters_intersect(dax, data):
    got, want = dax["09_combined_filters"], {}
    for code in got["Series Code"]:
        r = data["r"][code]
        r = r[(r.index > "2022-01-03") & (r.index <= "2022-10-12") & (r.index.month.isin([4, 5, 6]))]
        want[(code,)] = py_metrics(r, data, code == "SPY")
    assert set(got["period"]) == {"2022-04-01 to 2022-06-30 (62 sessions)"}
    assert compare_frame(got, ["Series Code"], want, list(next(iter(want.values())))) == 57


def test_cumulative_restarts_with_year_slicer(dax, data):
    for r in dax["10_cumulative_with_year_slicer"].to_dict("records"):
        s = data["r"][r["Series Code"]].loc["2022"]
        upto, month = s.loc[:r["Year-Month"]], s.loc[r["Year-Month"]]
        close(r["cumulative_return"], M.total_return(upto), "cumulative", r["Year-Month"])
        close(r["total_return"], M.total_return(month), "total_return", r["Year-Month"])
        close(r["mtd"], M.total_return(month), "mtd", r["Year-Month"])


def test_cumulative_compounds_every_session_when_the_axis_has_gaps(dax, data):
    got = dax["15_cumulative_with_gaps"]
    assert len(got) == 24 and got["Date"].min() == pd.Timestamp("2022-01-31")
    for r in got.to_dict("records"):
        s = data["r"][r["Series Code"]].loc["2022-01-31":r["Date"]]
        close(r["cumulative_return"], M.total_return(s), "cumulative_return", r["Date"])


def test_asset_slicer_splits_portfolios_but_not_series_performance(dax):
    got, tot = dax["11_asset_slicer"], dax["12_portfolio_totals"].set_index("Series Code")
    for code, g in got.groupby("Series Code"):
        assert g["total_return"].nunique() == 1 and g["volatility"].nunique() == 1, code
        for c in ("weight", "component", "return_contribution"):
            if pd.notna(tot.loc[code, c]):
                close(g[c].sum(), tot.loc[code, c], c, code)
            else:
                assert g[c].isna().all(), (code, c)


def test_portfolio_totals(dax, data):
    t = dax["12_portfolio_totals"].set_index("Series Code")
    for code in t.index:
        portfolio = code not in data["etfs"]
        close(t.loc[code, "weight"], 1.0 if portfolio else None, "weight", code)
        close(t.loc[code, "target"], 1.0 if code in data["strategies"] else None, "target", code)
        close(t.loc[code, "risk_share"], 1.0 if code in data["strategies"] else None, "risk_share", code)
        ref = code in data["ports"]
        close(t.loc[code, "component"], t.loc[code, "volatility"] if ref else None, "component", code)
        close(t.loc[code, "return_contribution"], t.loc[code, "average_return"] if ref else None, "return", code)


def test_daily_returns_and_single_day_guards(dax, data):
    got = dax["13_daily_returns"]
    assert got["Date"].min() == INCEPTION and len(got) == 42                 # 6 sessions x 7 series, no weekend rows
    for r in got.to_dict("records"):
        close(r["daily_return"], data["r"][r["Series Code"]].loc[r["Date"]], "daily_return", r["Date"])
        close(r["benchmark_return"], data["r"]["SPY"].loc[r["Date"]], "benchmark_return", r["Date"])
        assert pd.isna(r["volatility"])                                        # one return has no volatility
        close(r["max_drawdown"], min(r["daily_return"], 0), "max_drawdown", r["Date"])


def test_invalid_selections_return_blank(dax):
    c = dax["14_selection_cases"].set_index("case")
    values = [x for x in c.columns if x not in ("status", "period")]
    expected = {"no series selected": "Select one series (17 in selection)", "two series": "Select one series (2 in selection)",
                "no matching series": "No series matches the filters", "two windows": "Select one analysis window",
                "two stress periods": "Select one stress period",
                "strategy before inception": "No returns in the selected period",
                "window and year do not overlap": "No returns in the selected period", "weekend": "No returns in the selected period"}
    for case, status in expected.items():
        assert c.loc[case, "status"] == status, case
        blanks = [v for v in values if not (v == "weight" and case == "strategy before inception")]
        assert c.loc[case, blanks].isna().all(), (case, c.loc[case].to_dict())
    assert c.loc["one series", "status"] == "OK" and pd.notna(c.loc["one series", "sharpe"])
    assert c.loc["single trading day", "status"] == "OK" and pd.isna(c.loc["single trading day", "volatility"])
