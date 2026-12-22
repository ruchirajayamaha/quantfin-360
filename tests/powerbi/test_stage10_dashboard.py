"""Stage 10 acceptance tests: the six report pages and the display measures (24 from Stage 10, 10 from the final refinement).

Static tests read the PBIR files saved by Power BI Desktop. Value tests compare the model's own results
(tests/powerbi/dax_stage10, executed by scripts/run_dax.ps1) with independent pandas calculations.
"""

from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd
import pytest
from test_stage07_power_query import EXPORTS, PROJECT_ROOT, tables
from test_stage09_dax_measures import measures

REPORT = PROJECT_ROOT / "powerbi" / "QUANTFIN360.Report"
DEFN = REPORT / "definition"
DAX_DIR = PROJECT_ROOT / "tests" / "powerbi" / "dax_stage10"
DAX_FINAL = PROJECT_ROOT / "tests" / "powerbi" / "dax_final"
RESULTS = PROJECT_ROOT / "docs" / "powerbi" / "evidence" / "stage10_dax_results.json"
TOL = 1e-9
MAIN = ["Market Intelligence", "Portfolio Analytics", "Risk Intelligence", "Predictive Analytics",
        "Portfolio Optimization", "Strategy & Backtesting"]
DISPLAY = {"Benchmark Growth of $10,000", "Drawdown", "EWMA Forecast", "Baseline Forecast", "VaR Test Result 95%",
           "VaR Test Result 99%", "Pairwise Correlation", "Macro Value", "Macro Change (1Y)", "Macro Observation",
           "Comparison Period", "Data Coverage", "Title Growth", "Title Risk", "Title Forecast", "Portfolio Type Note",
           "Return Contribution Note", "Risk Share Note", "Risk Share Shown", "Selected Name", "Header Info",
           "Header Info (Comparison)", "Frontier Info", "Risk Table Note",
           # final refinement: units for the cards, one key finding per page, the stress tooltip text
           "Excess Return (pp)", "Forecast MAE (pts)", "Forecast RMSE (pts)", "Insight ETF", "Insight Portfolio", "Insight Risk",
           "Insight Forecast", "Insight Frontier", "Insight Strategy", "Stress Info"}
HIDDEN = {"Series tooltip": "Tooltip", "Stress tooltip": "Tooltip", "Series Detail": "Drillthrough"}
# Orders checked for colour-blind separation on the dark card colour; SPY is light grey on every page
ETF_COLOURS = {"SPY": "#CBD5E1", "QQQ": "#0EA5C6", "IWM": "#E07B2E", "EFA": "#4C82EE", "EEM": "#7FA61F",
               "TLT": "#8B6FE8", "IEF": "#DB5A9C", "GLD": "#C9920E", "VNQ": "#00A888"}
STRATEGY_COLOURS = {"60/40": "#0EA5C6", "Equal Weight": "#E07B2E", "Inverse Volatility": "#4C82EE", "Minimum Variance": "#DB5A9C",
                    "Maximum Sharpe": "#8B6FE8", "Risk Parity": "#7FA61F", "SPY": "#CBD5E1"}
STRATEGIES = ["S6040", "SEW", "SIV", "SMV", "SMS", "SRP"]
# Short column names of the stress table (final refinement); the dates are in the Stress Info tooltip
EPISODES = {"EQ1": "2015-16", "EQ2": "Feb 2018", "EQ3": "Q4 2018", "EQ4": "COVID 2020", "EQ5": "2022", "EQ6": "Early 2025",
            "EQ7": "Late 2026", "RT1": "Bonds 20-23"}


# ------------------------------------------------------------------ the report files
def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def pages() -> dict[str, dict]:
    out = {}
    for pid in load(DEFN / "pages" / "pages.json")["pageOrder"]:
        d = DEFN / "pages" / pid
        out[load(d / "page.json")["displayName"]] = {
            "page": load(d / "page.json"), "visuals": {p.parent.name: load(p) for p in d.glob("visuals/*/visual.json")}}
    return out


def kind(v):
    return v["visual"]["visualType"]


def nodes(x):
    """Every dict inside a JSON value."""
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from nodes(v)
    elif isinstance(x, list):
        for v in x:
            yield from nodes(v)


def literal(x):
    return x["expr"]["Literal"]["Value"].strip("'")


def test_six_main_pages_and_three_hidden_helpers(pages):
    assert list(pages)[:6] == MAIN and set(pages) - set(MAIN) == set(HIDDEN)
    for n in MAIN:
        p = pages[n]["page"]
        assert (p["width"], p["height"], p.get("visibility")) == (1600, 900, None), n
    assert {n: pages[n]["page"]["type"] for n in HIDDEN} == HIDDEN
    assert all(pages[n]["page"]["visibility"] == "HiddenInViewMode" for n in HIDDEN)
    meta = load(DEFN / "pages" / "pages.json")
    assert meta["activePageName"] == meta["pageOrder"][0]                    # recruiters land on Market Intelligence


def test_theme_is_registered_and_reusable():
    theme = load(PROJECT_ROOT / "powerbi" / "theme" / "QUANTFIN360_Theme.json")
    assert theme == load(REPORT / "StaticResources" / "RegisteredResources" / "QUANTFIN360_Theme.json")
    assert load(DEFN / "report.json")["themeCollection"]["customTheme"]["name"] == "QUANTFIN360_Theme.json"
    text = json.dumps(theme)
    for c in ("#0B1220", "#131F32", "#22D3EE", "#60A5FA", "#34D399", "#F87171", "#FBBF24", "#F1F5F9", "#A8B6CC", "#26364D"):
        assert c in text, c
    assert "Segoe UI" in text


def test_only_native_editable_visuals(pages):
    allowed = {"shape", "textbox", "pageNavigator", "actionButton", "slicer", "cardVisual", "lineChart", "areaChart",
               "clusteredBarChart", "clusteredColumnChart", "scatterChart", "tableEx", "pivotTable"}
    for n, p in pages.items():
        assert {kind(v) for v in p["visuals"].values()} <= allowed, n        # no images, gauges, pies or custom visuals
    assert not [f for f in (REPORT / "StaticResources").rglob("*") if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg"}]


def test_layout_has_no_overlaps_and_stays_on_the_page(pages):
    for n, p in pages.items():
        box = {k: v["position"] for k, v in p["visuals"].items() if kind(v) != "shape"}        # shapes are backgrounds
        for k, a in box.items():
            assert a["x"] >= 0 and a["y"] >= 0 and a["x"] + a["width"] <= p["page"]["width"] and a["y"] + a["height"] <= p["page"]["height"], (n, k)
            for j, b in box.items():
                if k < j:
                    apart = (a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"]
                             or a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"])
                    assert apart, (n, kind(p["visuals"][k]), kind(p["visuals"][j]))


def test_main_pages_share_one_frame(pages):
    for n in MAIN:
        types = [kind(v) for v in pages[n]["visuals"].values()]
        assert types.count("pageNavigator") == 1 and types.count("actionButton") == 1 and types.count("slicer") >= 1, n
        assert types.count("cardVisual") >= 2, n                              # header line and KPI cards
        nav = next(v for v in pages[n]["visuals"].values() if kind(v) == "pageNavigator")
        o = nav["visual"]["objects"]["pages"][0]["properties"]
        assert literal(o["showHiddenPages"]) == literal(o["showTooltipPages"]) == "false"


def test_every_field_exists_in_the_model(pages):
    ms, cols = measures(), tables()
    seen = 0
    for n, p in pages.items():
        for x in nodes(p):
            if "Measure" in x and isinstance(x["Measure"], dict) and "Property" in x["Measure"]:
                assert x["Measure"]["Property"] in ms, (n, x)
                seen += 1
            if "Column" in x and isinstance(x["Column"], dict) and "Entity" in x["Column"].get("Expression", {}).get("SourceRef", {}):
                t, c = x["Column"]["Expression"]["SourceRef"]["Entity"], x["Column"]["Property"]
                assert c in cols[t]["columns"], (n, t, c)
                seen += 1
    assert seen > 200


def test_charts_have_titles_and_alternative_text(pages):
    for n in MAIN:
        for v in pages[n]["visuals"].values():
            if kind(v) in {"textbox", "shape"}:
                continue
            c = v["visual"].get("visualContainerObjects", {})
            assert "altText" in c["general"][0]["properties"], (n, kind(v))
            if kind(v) not in {"slicer", "cardVisual", "pageNavigator", "actionButton"}:
                assert "text" in c["title"][0]["properties"], (n, kind(v))


def test_reset_button_restores_the_designed_slicer_defaults(pages):
    marks = {b["name"]: b for b in (load(f) for f in (DEFN / "bookmarks").glob("*.bookmark.json"))}
    assert len(marks) == 6
    for n in MAIN:
        vs = pages[n]["visuals"]
        button = next(v for v in vs.values() if kind(v) == "actionButton")
        link = button["visual"]["visualContainerObjects"]["visualLink"][0]["properties"]
        b = marks[literal(link["bookmark"])]
        assert literal(link["type"]) == "Bookmark" and b["displayName"] == f"Reset - {n}"
        state = b["explorationState"]
        assert state["activeSection"] == pages[n]["page"]["name"]
        saved = state["sections"][state["activeSection"]]["visualContainers"]
        slicers = {k: v for k, v in vs.items() if kind(v) == "slicer"}
        assert slicers.keys() <= saved.keys()
        for k, v in slicers.items():
            want = v["visual"]["objects"].get("general", [{}])[0].get("properties", {}).get("filter")
            got = saved[k]["singleVisual"]["objects"]["merge"].get("general", [{}])[0].get("properties", {}).get("filter")
            assert want == got, (n, k)


def test_chart_clicks_never_change_the_header_or_the_cards(pages):
    """A clicked bar combined with a single-choice slicer would otherwise empty the cards."""
    for n in MAIN:
        vs = pages[n]["visuals"]
        none = {(i["source"], i["target"]) for i in pages[n]["page"]["visualInteractions"] if i["type"] == "NoFilter"}
        cards = [k for k, v in vs.items() if kind(v) == "cardVisual"]
        charts = [k for k, v in vs.items() if "query" in v["visual"] and kind(v) not in {"cardVisual", "slicer"}]
        assert charts and all((a, b) in none for a in charts for b in cards), n


def test_one_fixed_colour_per_series(pages):
    for page, want in (("Market Intelligence", ETF_COLOURS), ("Strategy & Backtesting", STRATEGY_COLOURS)):
        charts = [v for v in pages[page]["visuals"].values() if kind(v) in {"lineChart", "clusteredBarChart"}]
        assert len(charts) == 2 and len(set(want.values())) == len(want)
        for v in charts:
            got = {x["selector"]["data"][0]["scopeId"]["Comparison"]["Right"]["Literal"]["Value"].strip("'"):
                   literal(x["properties"]["fill"]["solid"]["color"]) for x in v["visual"]["objects"]["dataPoint"]}
            assert got == want, (page, kind(v))


def test_wording_required_by_the_approved_methods(pages):
    text = {n: json.dumps(p) for n, p in pages.items()}
    assert "Illustrative, In-sample" in text["Portfolio Optimization"] and "Walk-forward strategies" in text["Portfolio Optimization"]
    assert "not statistically significant" in text["Predictive Analytics"] and "Neither model predicts crashes" in text["Predictive Analytics"]
    assert "strategies after costs, SPY without costs" in text["Strategy & Backtesting"] and "SPY is light grey" in text["Strategy & Backtesting"]
    assert "Ignores the Period slicer" in text["Strategy & Backtesting"]


# ------------------------------------------------------------------ the display measures
def test_display_measures():
    ms = measures()
    assert len(ms) == 106
    assert {n for n, v in ms.items() if v["displayFolder"] == "10 Dashboard Display"} == DISPLAY
    text = "".join(f.read_text(encoding="utf-8") for d in (DAX_DIR, DAX_FINAL) for f in d.glob("*.dax"))
    assert "DEFINE" not in text and all(f"[{n}]" in text for n in DISPLAY)
    for n in DISPLAY:                                                         # no hard-coded results
        assert not re.search(r"[1-9]\d*\.\d+%", ms[n]["dax"]), n


@pytest.fixture(scope="module")
def dax():
    if not RESULTS.exists() or not (EXPORTS / "_export_manifest.json").exists():
        pytest.skip("no Stage 10 results (run scripts/run_dax.ps1 with the project open) or no exports")
    q = json.loads(RESULTS.read_text(encoding="utf-8-sig"))["queries"]
    assert len(q) == 11 and not [k for k, v in q.items() if "error" in v]
    return {k[3:]: pd.DataFrame(v["rows"], columns=v["columns"]) for k, v in q.items()}


@pytest.fixture(scope="module")
def returns():
    read = lambda f: pd.read_csv(EXPORTS / f)  # noqa: E731
    e = read("fact_return_daily.csv").merge(read("dim_asset.csv")[["asset_key", "ticker"]], on="asset_key")
    s = read("fact_strategy_return_daily.csv").merge(read("dim_strategy.csv")[["strategy_key", "strategy_code"]], on="strategy_key")
    b = read("fact_portfolio_return_daily.csv").merge(read("dim_portfolio.csv")[["portfolio_key", "portfolio_code"]], on="portfolio_key")
    col = next(c for c in b.columns if c.endswith("return"))
    w = [e.pivot(index="date", columns="ticker", values="total_return"),
         s.pivot(index="date", columns="strategy_code", values="net_return"),
         b.pivot(index="date", columns="portfolio_code", values=col)]
    r = w[0].join(w[1:], how="left")
    r.index = pd.to_datetime(r.index)
    return r


def wealth(r):
    return (1 + r).cumprod()


def test_month_end_drawdown_and_growth(dax, returns):
    r = returns.loc["2015-01-05":"2026-11-30"]
    spy = wealth(r["SPY"]).resample("ME").last() * 10_000
    got = dax["month_end_drawdown_and_growth"]
    assert len(got) == 143 * 7
    for code, g in got.groupby("Series Code"):
        w = wealth(r[code])
        dd = (w / np.maximum(w.cummax(), 1) - 1).resample("ME").last()
        i = pd.to_datetime(g["Month End"])
        assert np.abs(dd.loc[i].to_numpy() - g["drawdown"].astype(float)).max() < TOL, code
        assert np.abs(w.resample("ME").last().loc[i].to_numpy() * 10_000 / g["growth"].astype(float) - 1).max() < TOL, code
        assert np.abs(spy.loc[i].to_numpy() / g["benchmark"].astype(float) - 1).max() < TOL, code


def test_page_default_cards(dax, returns):
    got = dax["page_defaults"].set_index("Name")
    cases = {"SPY": ("SPY", "2015-01-02"), "60/40 (reference)": ("B6040", "2015-01-02"), "60/40": ("S6040", "2015-01-05")}
    assert set(got.index) == set(cases)
    for name, (code, start) in cases.items():
        r, g = returns.loc[start:"2026-11-30", code], got.loc[name]
        bench = returns.loc[r.index, "SPY"]
        w = wealth(r)
        want = {"total_return": w.iloc[-1] - 1, "cagr": w.iloc[-1] ** (252 / len(r)) - 1, "vol": r.std() * np.sqrt(252),
                "mdd": (w / np.maximum(w.cummax(), 1) - 1).min(), "beta": r.cov(bench) / bench.var()}
        for k, v in want.items():
            assert abs(float(g[k]) - v) < TOL, (name, k)
        assert f"{start} to 2026-11-30 ({len(r):,} sessions)" in g["header"]
        assert pd.isna(g["turnover"]) == pd.isna(g["cost"]) == (name != "60/40")        # blank, not zero, without trading


def test_correlation_heatmap(dax):
    ref = pd.read_csv(EXPORTS / "fact_correlation_matrix.csv")
    t = pd.read_csv(EXPORTS / "dim_asset.csv").set_index("asset_key")["ticker"]
    want = {(x.window_code, t[x.asset_key_1], t[x.asset_key_2]): x.correlation for x in ref.itertuples()}
    got = {(a, b, c): float(v) for a, b, c, v in dax["correlation_heatmap"].itertuples(index=False)}
    assert got.keys() == want.keys() and len(got) == 486
    assert max(abs(got[k] - want[k]) for k in want) < TOL


@pytest.mark.parametrize(("name", "cap"), [("macro_latest", "2026-11-30"), ("macro_end_2020", "2020-12-31")])
def test_macro_values_were_already_published(dax, name, cap):
    m = pd.read_csv(EXPORTS / "fact_macro_daily_pit.csv", parse_dates=["date", "observation_date", "available_date"], low_memory=False)
    m = m.merge(pd.read_csv(EXPORTS / "dim_macro_series.csv")[["macro_series_key", "series_id"]], on="macro_series_key")
    m = m[m["date"] <= cap].dropna(subset=["value_pit"]).sort_values("date")
    got = dax[name].set_index("Series ID")
    assert len(got) == 21
    for s, g in m.groupby("series_id"):
        if s not in got.index:
            continue
        last = g.iloc[-1]
        before = g[g["date"] <= last["date"] - pd.DateOffset(years=1)].iloc[-1]
        assert abs(float(got.loc[s, "value"]) - last["value_pit"]) < TOL, s
        assert abs(float(got.loc[s, "change"]) - (last["value_pit"] - before["value_pit"])) < TOL, s
        assert pd.Timestamp(got.loc[s, "observed"]) == last["observation_date"] and last["available_date"] <= pd.Timestamp(cap), s


def test_fixed_model_forecasts_and_test_words(dax):
    d = dax["forecasts_and_var_tests"]
    assert len(d) == 22
    for r in d.to_dict("records"):
        assert r["selected"] == (r["ewma"] if r["Model Code"] == "EWMA94" else r["baseline"])
        for c, p in (("95", 0.05), ("99", 0.01)):
            want = "OK" if r[f"p{c}"] >= 0.05 else "Too many" if r[f"rate{c}"] > p else "Too few"
            assert r[f"test{c}"] == want


def test_risk_share_uses_the_right_source_and_adds_up(dax):
    d = dax["risk_share"]
    ref = d["Series Code"].isin(["EW9", "B6040"])
    assert (d.loc[ref, "shown"] == d.loc[ref, "realized"]).all() and (d.loc[~ref, "shown"] == d.loc[~ref, "expected"]).all()
    total = d.assign(shown=d["shown"].astype(float)).groupby("Series Code")["shown"].sum()
    assert set(total.index) == {"EW9", "B6040", *STRATEGIES} and np.abs(total - 1).max() < 1e-6      # no single ETFs


def test_texts_and_blank_rules(dax):
    t = dax["texts"].set_index("Series Code")
    assert t["Short Name"].is_unique and len(t) == 17
    assert all("Not available for strategies" in t.loc[s, "contribution"] and "Simulated strategy" in t.loc[s, "type"] for s in STRATEGIES)
    assert all("no trading costs" in t.loc[s, "type"] for s in ("EW9", "B6040"))
    n = dax["no_selection"].iloc[0]
    assert "Please check the filters" in n["header"] and n["name"] == "Select one series" and "select one" in n["frontier"]
    assert n[["drawdown", "benchmark", "corr", "macro", "macro_change", "share", "test"]].isna().all()
    f = dax["frontier_header"]
    assert (f["points"] == 42).all() and f["header"].str.contains("Illustrative, in-sample").all()
    # 25 invisible frontier labels + 9 ETFs + 2 optimal portfolios + 6 strategies, "Minimum variance" is used twice
    assert (f["labels"] == 41).all()


def test_stress_heatmap(dax, returns):
    s = pd.read_csv(EXPORTS / "dim_stress_period.csv", parse_dates=["peak_date", "trough_date"]).set_index("stress_code")
    d = dax["stress_heatmap"]
    assert len(d) == 7 * 8 and d["return"].notna().all()
    for r in d.to_dict("records"):
        x = s.loc[r["Stress Code"]]
        day = returns.index
        want = wealth(returns.loc[(day > x.peak_date) & (day <= x.trough_date), r["Series Code"]]).iloc[-1] - 1
        assert abs(r["return"] - want) < TOL, r
        assert r["Episode"] == EPISODES[r["Stress Code"]]
