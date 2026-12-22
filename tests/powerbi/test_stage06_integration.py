"""Compact Stage 06 in Power BI: new tables, relationships and measures, checked in Desktop's engine."""

from __future__ import annotations

import json
import re

import pandas as pd
import pytest
from test_stage07_power_query import DEF, EXPORTS, PROJECT_ROOT, STAGE06_TABLES, manifest, tables
from test_stage08_data_model import EXPECTED, KEYS, STAGE06_RELATIONSHIPS
from test_stage09_dax_measures import measures

from quantfin import warehouse as wh

EVIDENCE = PROJECT_ROOT / "docs" / "powerbi" / "evidence"
DAX_DIR = PROJECT_ROOT / "tests" / "powerbi" / "dax_stage06"
TOL = 1e-9
FOLDERS = {
    "8 Predictive Analytics": {"Forecast Volatility", "Realized Volatility (Next 21D)", "Forecast MAE", "Forecast RMSE",
                               "Forecast Bias", "VaR Forecast 95%", "VaR Forecast 99%", "VaR Breaches 95%", "VaR Breaches 99%",
                               "VaR Breach Rate 95%", "VaR Breach Rate 99%", "Kupiec p-Value 95%", "Kupiec p-Value 99%",
                               "Forecast Status"},
    "9 Efficient Frontier": {"Frontier Average Return", "Frontier Volatility", "Frontier Sharpe Ratio", "Frontier Weight"}}


def test_measure_inventory():
    ms = measures()
    assert {f: {n for n, v in ms.items() if v["displayFolder"] == f} for f in FOLDERS} == FOLDERS
    older = [n for n, v in ms.items() if v["displayFolder"] != "10 Dashboard Display"]      # Stage 10 adds its own folder
    assert len(older) == 72 and all(ms[n]["description"] for f in FOLDERS.values() for n in f)
    text = "".join(f.read_text(encoding="utf-8") for f in DAX_DIR.glob("*.dax"))
    assert "DEFINE" not in text and all(f"[{n}]" in text for f in FOLDERS.values() for n in f)


@pytest.fixture(scope="module")
def profile():
    p = EVIDENCE / "stage06_model_profile.json"
    if not p.exists() or not (EXPORTS / "_export_manifest.json").exists():
        pytest.skip("no Stage 06 profile or exports")
    return json.loads(p.read_text(encoding="utf-8-sig"))


def test_integrated_model(profile):
    assert set(profile["tables"]) == set(tables()) and len(tables()) == 32
    want = EXPECTED | STAGE06_RELATIONSHIPS
    assert {(r["from"], r["to"]) for r in profile["relationship_details"]} == {(f"{f}[{c}]", f"{t}[{KEYS[t]}]") for f, c, t in want}
    for r in profile["relationship_details"]:
        assert (r["active"], r["cross_filter"], r["from_cardinality"], r["to_cardinality"]) == (True, "single", "many", "one")
        assert r["unmatched_rows"] == r["from_blank_keys"] == r["to_blank_keys"] == 0 and r["to_rows"] == r["to_distinct_keys"]
        assert r["matched_rows"] == r["from_rows"] > 0
    for names in STAGE06_TABLES.values():
        for n in names:
            file = re.search(r'fnLoadCsv\("([^"]+)"\)', tables()[n]["m"]).group(1)
            assert profile["tables"][n]["rows"] == manifest()["files"][file]["rows"]
            assert all(c["blanks"] == 0 for c in profile["tables"][n]["columns"].values()), n


def test_existing_tables_unchanged_by_the_integration(profile):
    old = json.loads((EVIDENCE / "stage08_model_profile.json").read_text(encoding="utf-8-sig"))["tables"]
    assert len(old) == 27
    for t, v in old.items():
        new = profile["tables"][t]
        assert new["rows"] == v["rows"] and new["partition_state"] == [1], t
        assert {c: (x["data_type"], x["blanks"]) for c, x in new["columns"].items()} == \
               {c: (x["data_type"], x["blanks"]) for c, x in v["columns"].items()}, t


# ------------------------------------------------------------------ DAX against Python
@pytest.fixture(scope="module")
def dax():
    p = EVIDENCE / "stage06_dax_results.json"
    if not p.exists() or not wh.PREDICTIVE_MANIFEST.is_file():
        pytest.skip("no Stage 06 DAX results")
    q = json.loads(p.read_text(encoding="utf-8"))["queries"]
    assert len(q) == 9 and not [k for k, v in q.items() if "error" in v]
    return {k: pd.DataFrame(v["rows"], columns=v["columns"]) for k, v in q.items()}


@pytest.fixture(scope="module")
def ref():
    codes = {i: t for i, t in enumerate("SPY QQQ IWM EFA EEM TLT IEF GLD VNQ".split(), 1)} | {101: "EW9", 102: "B6040"}
    out = {n: pd.read_parquet(wh.PREDICTIVE_DIR / f"{n}.parquet") for n in
           ("volatility_forecast", "forecast_summary", "var_backtest", "var_summary", "frontier_portfolio", "frontier_weight")}
    for d in out.values():
        if "series_key" in d:
            d["code"] = d["series_key"].map(codes)
    return out


def same(got, want):
    assert got is not None and abs(float(got) - float(want)) <= TOL, (got, want)


def _errors(g):
    e = g.forecast_volatility - g.realised_volatility
    return {"n_mae": e.abs().mean(), "rmse": (e ** 2).mean() ** 0.5, "bias": e.mean(),
            "forecast": g.forecast_volatility.mean(), "realized": g.realised_volatility.mean()}


def test_forecast_accuracy(dax, ref):
    s = ref["forecast_summary"].set_index(["code", "model_code"])
    got = dax["01_forecast_accuracy"]
    assert len(got) == 22 and set(got.status) == {"OK"}
    for r in got.to_dict("records"):
        k = s.loc[(r["Series Code"], r["Model Code"])]
        for c, w in (("n_mae", k.mae), ("rmse", k.rmse), ("bias", k.bias)):
            same(r[c], w)
    f = ref["volatility_forecast"]
    want = {k: _errors(g) for k, g in f.groupby([f.target_start.dt.year, "code", "model_code"])}
    years = dax["02_forecast_by_year"]
    for r in years.to_dict("records"):
        k = (r["Year"], r["Series Code"], r["Model Code"])
        if k in want:
            for c, w in want[k].items():
                same(r[c], w)
        else:
            assert r["Year"] < 2015 and pd.isna(r["n_mae"]) and r["status"] == "No forecast starts in the selected period"
    assert len(want) == 12 * 22
    one = f[f.code == "TLT"].set_index(["target_start", "model_code"])
    assert len(dax["03_forecast_single_blocks"]) == 284
    for r in dax["03_forecast_single_blocks"].to_dict("records"):
        k = one.loc[(pd.Timestamp(r["Date"]), r["Model Code"])]
        same(r["forecast"], k.forecast_volatility), same(r["realized"], k.realised_volatility)


def test_var_coverage(dax, ref):
    from quantfin.predictive.forecast import kupiec
    s = ref["var_summary"].set_index(["code", "confidence"])
    for r in dax["04_var_coverage"].to_dict("records"):
        for c in (95, 99):
            k = s.loc[(r["Series Code"], c / 100)]
            same(r[f"breaches_{c}"], k.breaches), same(r[f"rate_{c}"], k.breach_rate), same(r[f"p_{c}"], k.kupiec_p_value)
    v, zero = ref["var_backtest"], 0
    groups = dict(list(v.groupby([v.date.dt.year, "code"])))
    got = dax["05_var_by_year"]
    assert len(got) == len(groups) == 132
    for r in got.to_dict("records"):
        g = groups[(r["Year"], r["Series Code"])]
        for c in (95, 99):
            b = int(g[f"breach_{c}"].sum())
            zero += b == 0
            same(r[f"breaches_{c}"], b), same(r[f"rate_{c}"], b / len(g)), same(r[f"p_{c}"], kupiec(b, len(g), 1 - c / 100)[1])
    assert zero > 0                       # years without a breach show 0, not blank


def test_windows_and_stress_periods(dax, ref):
    f, v = ref["volatility_forecast"], ref["var_backtest"]
    f, v = f[(f.code == "SPY") & (f.model_code == "EWMA94")], v[v.code == "SPY"]
    span = {"LAST3Y": ("2023-12-01", "2026-11-30"), "EQ4": ("2020-02-20", "2020-03-23")}
    for r in dax["08_windows_and_stress"].to_dict("records"):
        a, b = map(pd.Timestamp, span[r["case"]])
        for c, w in _errors(f[f.target_start.between(a, b)]).items():
            same(r[c], w)
        same(r["breaches_95"], v[v.date.between(a, b)].breach_95.sum())


def test_frontier(dax, ref):
    p = ref["frontier_portfolio"].set_index(["window_code", "point_order"])
    got = dax["06_frontier_points"]
    assert len(got) == 84
    for r in got.to_dict("records"):
        k = p.loc[(r["Frontier Window Code"], r["Point Order"])]
        assert (r["Point Name"], r["Basis"]) == (k.point_name, k.basis)
        same(r["ret"], k.expected_return), same(r["vol"], k.volatility), same(r["sharpe"], k.sharpe_ratio)
        if k.point_type in ("Single ETF", "Strategy"):
            assert pd.isna(r["total_weight"])
        else:
            same(r["total_weight"], 1)
    w = ref["frontier_weight"].merge(ref["frontier_portfolio"], on="point_key").set_index(["window_code", "point_order", "asset_key"])["weight"]
    assert len(dax["07_frontier_weights"]) == 486
    for r in dax["07_frontier_weights"].to_dict("records"):
        same(r["weight"], w[(r["Frontier Window Code"], r["Point Order"], "SPY QQQ IWM EFA EEM TLT IEF GLD VNQ".split().index(r["Ticker"]) + 1)])


def test_unavailable_results_are_blank_and_explained(dax):
    c = dax["09_selection_cases"].set_index("case")
    assert c["status"].to_dict() == {
        "nothing selected": "Select one series (17 in selection)", "no model": "Select one forecast model",
        "one series and model": "OK", "two series": "Select one series (2 in selection)",
        "strategy": "Forecasts cover ETFs and reference portfolios only",
        "before first forecast": "No forecast starts in the selected period", "single day": "No forecast starts in the selected period"}
    numbers = [x for x in c.columns if x != "status"]
    for case in ("nothing selected", "two series", "strategy", "before first forecast"):
        assert c.loc[case, numbers].isna().all(), case                  # includes strategy return and risk contributions