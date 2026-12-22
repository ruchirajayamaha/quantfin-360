"""Stage 08 acceptance tests: the star schema of powerbi/QUANTFIN360 (DM-1 .. DM-6).

Static tests read the TMDL saved by Power BI Desktop. Engine tests read
docs/powerbi/evidence/stage08_model_profile.json, written by scripts/profile_powerbi_model.ps1 from
the model loaded in Desktop's own engine (relationships, DAX-query integrity checks, Date table).
"""

from __future__ import annotations

import json
import re
from collections import Counter, deque

import pytest
from test_stage07_power_query import DEF, EXPECTED_TABLES, EXPORTS, PROJECT_ROOT, SM, STAGE06_TABLES, manifest, tables

PROFILE = PROJECT_ROOT / "docs" / "powerbi" / "evidence" / "stage08_model_profile.json"
STANDALONE = EXPECTED_TABLES["Data Quality"] | {"Stress Period"}
KEYS = {"Date": "Date", "Asset": "Asset Key", "Series": "Series Key", "Macro Series": "Macro Series Key",
        "Factor": "Factor Code", "Analysis Window": "Window Code", "Forecast Model": "Model Code", "Frontier Portfolio": "Point Key"}
EXPECTED = {
    ("Returns", "Date", "Date"), ("Returns", "Series Key", "Series"),
    ("Prices", "Date", "Date"), ("Prices", "Asset Key", "Asset"),
    ("Dividends", "Ex-Date", "Date"), ("Dividends", "Asset Key", "Asset"),
    ("Risk-Free Rate", "Date", "Date"),
    ("Factor Returns", "Date", "Date"), ("Factor Returns", "Factor Code", "Factor"),
    ("Macro Point-in-Time", "Date", "Date"), ("Macro Point-in-Time", "Macro Series Key", "Macro Series"),
    ("Macro Releases", "Observation Date", "Date"), ("Macro Releases", "Macro Series Key", "Macro Series"),
    ("Strategy Rebalances", "Execution Date", "Date"), ("Strategy Rebalances", "Series Key", "Series"),
    ("Strategy Target Weights", "Signal Date", "Date"), ("Strategy Target Weights", "Series Key", "Series"),
    ("Strategy Target Weights", "Asset Key", "Asset"),
    ("Strategy Month-End Weights", "Date", "Date"), ("Strategy Month-End Weights", "Series Key", "Series"),
    ("Strategy Month-End Weights", "Asset Key", "Asset"),
    ("Reference Portfolio Weights", "Series Key", "Series"), ("Reference Portfolio Weights", "Asset Key", "Asset"),
    ("Risk Contribution", "Series Key", "Series"), ("Risk Contribution", "Asset Key", "Asset"),
    ("Risk Contribution", "Window Code", "Analysis Window"),
    ("Correlation Matrix", "Window Code", "Analysis Window"), ("Correlation Matrix", "Row Asset Key", "Asset"),
    ("Factor Regression Coefficients", "Asset Key", "Asset"),
    ("Factor Regression Coefficients", "Window Code", "Analysis Window"),
    ("Factor Regression Coefficients", "Factor Code", "Factor"),
    ("Factor Regression Fit", "Asset Key", "Asset"), ("Factor Regression Fit", "Window Code", "Analysis Window"),
}

# Added by the compact Stage 06
STAGE06_RELATIONSHIPS = {
    ("Volatility Forecasts", "Target Start", "Date"), ("Volatility Forecasts", "Series Key", "Series"),
    ("Volatility Forecasts", "Model Code", "Forecast Model"), ("VaR Backtest", "Date", "Date"),
    ("VaR Backtest", "Series Key", "Series"), ("Frontier Weights", "Point Key", "Frontier Portfolio"),
    ("Frontier Weights", "Asset Key", "Asset")}


def _ref(text: str) -> tuple[str, str]:
    m = re.fullmatch(r"('(?:[^']|'')+'|[^.]+)\.(.+)", text.strip())
    return m.group(1).strip("'"), m.group(2).strip("'")


def relationships() -> list[dict]:
    out = []
    for block in re.split(r"(?m)^relationship ", (DEF / "relationships.tmdl").read_text(encoding="utf-8"))[1:]:
        props = dict(re.findall(r"^\t(\w+): (.+)$", block, flags=re.M))
        (ft, fc), (tt, tc) = _ref(props["fromColumn"]), _ref(props["toColumn"])
        out.append({"from": ft, "from_col": fc, "to": tt, "to_col": tc, **props})
    return out


def column_props(table: str) -> dict[str, dict]:
    text = (DEF / "tables" / f"{table}.tmdl").read_text(encoding="utf-8").split("\n\tpartition ")[0]
    out = {}
    for block in re.split(r"(?m)^\tcolumn ", text)[1:]:
        lines = block.split("\n")
        out[lines[0].strip().strip("'")] = {
            "hidden": "\t\tisHidden" in lines, "key": "\t\tisKey" in lines,
            **dict(re.findall(r"^\t\t(\w+): (.+)$", block, flags=re.M))}
    return out


# ------------------------------------------------------------------ static design
def test_relationships_are_exactly_the_documented_design():
    rels = relationships()
    assert len(rels) == 40
    assert {(r["from"], r["from_col"], r["to"]) for r in rels} == EXPECTED | STAGE06_RELATIONSHIPS
    assert all(r["to_col"] == KEYS[r["to"]] for r in rels)


def test_star_schema_facts_connect_only_to_dimensions():
    facts = EXPECTED_TABLES["Facts"] | STAGE06_TABLES["Facts"]
    dims = EXPECTED_TABLES["Dimensions"] | STAGE06_TABLES["Dimensions"]
    rels = relationships()
    assert all(r["from"] in facts and r["to"] in dims for r in rels)      # no fact-fact, no dim-dim
    assert {r["from"] for r in rels} == facts                              # every fact is connected
    connected = {r["from"] for r in rels} | {r["to"] for r in rels}
    assert set(tables()) - connected == STANDALONE


def test_no_bidirectional_many_to_many_or_inactive_relationships():
    text = (DEF / "relationships.tmdl").read_text(encoding="utf-8")
    for token in ("crossFilteringBehavior", "isActive", "fromCardinality", "toCardinality"):
        assert token not in text, f"{token}: only defaults (single, active, many-to-one) are allowed"


def test_filter_paths_are_unambiguous():
    """At most one filter path from any dimension to any fact."""
    edges = [(r["to"], r["from"]) for r in relationships()]
    assert max(Counter(edges).values()) == 1
    for start in EXPECTED_TABLES["Dimensions"] | STAGE06_TABLES["Dimensions"]:
        paths, queue = Counter(), deque([start])
        while queue:
            node = queue.popleft()
            for a, b in edges:
                if a == node:
                    paths[b] += 1
                    queue.append(b)
        assert all(n == 1 for n in paths.values()), (start, paths)


def test_date_table_is_marked_and_auto_date_time_off():
    assert "\tdataCategory: Time" in (DEF / "tables" / "Date.tmdl").read_text(encoding="utf-8")
    assert column_props("Date")["Date"]["key"]
    assert [t for t in tables() if any(c["key"] for c in column_props(t).values())] == ["Date"]
    model = (DEF / "model.tmdl").read_text(encoding="utf-8")
    assert "annotation __PBI_TimeIntelligenceEnabled = 0" in model
    assert not list((DEF / "tables").glob("LocalDateTable*")) and not list((DEF / "tables").glob("DateTableTemplate*"))


def test_technical_keys_and_sort_helpers_are_hidden():
    for r in relationships():
        assert column_props(r["from"])[r["from_col"]]["hidden"], (r["from"], r["from_col"])
    for t, c in (("Date", "Date Key"), ("Asset", "Asset Key"), ("Series", "Series Key"),
                 ("Macro Series", "Macro Series Key"), ("Asset", "Sort Order"), ("Series", "Sort Order"),
                 ("Factor", "Sort Order"), ("DQ Checks", "Status Order"), ("Correlation Matrix", "Column Asset Key"),
                 ("Correlation Matrix", "Row Sort Order"), ("Correlation Matrix", "Column Sort Order")):
        assert column_props(t)[c]["hidden"], (t, c)
    assert not column_props("Date")["Date"]["hidden"]


def test_sort_by_columns():
    expected = {("Date", "Month"): "Month Number", ("Date", "Weekday"): "Weekday Number",
                ("Date", "Quarter"): "Quarter Number", ("Asset", "Ticker"): "Sort Order",
                ("Series", "Series Name"): "Sort Order", ("Factor", "Factor"): "Sort Order",
                ("DQ Checks", "Status"): "Status Order"}
    for (t, c), by in expected.items():
        assert column_props(t)[c]["sortByColumn"].strip("'") == by, (t, c)


def test_summarisation_only_for_additive_quantities():
    summed = {(t, c) for t in tables() for c, p in column_props(t).items() if p["summarizeBy"] != "none"}
    assert summed == {("Prices", "Volume"), ("Source Snapshots", "Files"), ("Source Snapshots", "Bytes"),
                      ("DQ Missing Data", "Expected Rows"), ("DQ Missing Data", "Present Rows"),
                      ("DQ Missing Data", "Missing in Coverage"), ("DQ Missing Data", "Not Yet Published"),
                      ("DQ Missing Data", "Null Values")}


def test_formats_are_explicit():
    for t in tables():
        for c, p in column_props(t).items():
            if p["dataType"] != "string":
                assert p.get("formatString"), f"{t}[{c}] has no format"
            if p["dataType"] == "dateTime":
                assert p["formatString"].startswith("yyyy-mm-dd"), f"{t}[{c}]"
    for t, c in (("Returns", "Return"), ("Factor Returns", "Factor Return"), ("Strategy Target Weights", "Target Weight")):
        assert "%" in column_props(t)[c]["formatString"]


def test_model_view_layout_is_organised():
    layout = json.loads((SM / "diagramLayout.json").read_text(encoding="utf-8"))
    names = {d["name"]: d["nodes"] for d in layout["diagrams"]}
    assert set(names) == {"All tables", "Returns & strategies", "Prices, risk & factors", "Macro",
                          "Forecasts & frontier", "Data quality (standalone)"}
    assert {n["nodeIndex"] for n in names["All tables"]} == set(tables())
    for name, nodes in names.items():          # no overlapping cards
        boxes = [(n["location"]["x"], n["location"]["y"], n["size"]["width"], n["size"]["height"]) for n in nodes]
        for i, (x1, y1, w1, h1) in enumerate(boxes):
            for x2, y2, w2, h2 in boxes[i + 1:]:
                assert x1 + w1 <= x2 or x2 + w2 <= x1 or y1 + h1 <= y2 or y2 + h2 <= y1, name


def test_parameter_result_types_have_no_exception():
    """Stage 07 observation, resolved in Stage 08: Desktop labels DataStartDate as Date."""
    text = (DEF / "expressions.tmdl").read_text(encoding="utf-8")
    assert "PBI_ResultType = Exception" not in text
    assert "annotation PBI_ResultType = Date" in text.split("expression DataStartDate")[1].split("\nexpression ")[0]


# ------------------------------------------------------------------ Desktop engine evidence
@pytest.fixture(scope="module")
def profile() -> dict:
    if not PROFILE.exists() or not (EXPORTS / "_export_manifest.json").exists():
        pytest.skip("no Stage 08 engine profile or no exports")
    return json.loads(PROFILE.read_text(encoding="utf-8-sig"))


def test_engine_relationships_match_design(profile):
    got = {(r["from"], r["to"]) for r in profile["relationship_details"]}
    assert got == {(f"{f}[{c}]", f"{t}[{KEYS[t]}]") for f, c, t in EXPECTED}
    for r in profile["relationship_details"]:
        assert r["active"] and r["state"] == 1, r["from"]
        assert (r["cross_filter"], r["from_cardinality"], r["to_cardinality"]) == ("single", "many", "one"), r["from"]


def test_engine_dimension_keys_unique_and_no_orphans(profile):
    for r in profile["relationship_details"]:
        assert r["to_rows"] == r["to_distinct_keys"] > 0 and r["to_blank_keys"] == 0, r["to"]
        assert r["from_blank_keys"] == 0 and r["unmatched_rows"] == 0, r["from"]
        assert r["matched_rows"] == r["from_rows"] == profile["tables"][r["from"].split("[")[0]]["rows"] > 0, r["from"]


def test_engine_date_table(profile):
    d = profile["date_table_check"]
    assert profile["date_tables"] == ["Date"] and d["key"] == "Date"
    assert d["rows"] == d["distinct"] == d["calendar_days"] == 5448     # unique and gap-free
    assert (d["first"], d["last"]) == ("2012-01-01", "2026-11-30")


def test_engine_filters_propagate_through_relationships(profile):
    f, rows = profile["filter_propagation"], {k: v["rows"] for k, v in manifest()["files"].items()}
    assert f["Returns by Series[Series Type]"] == {
        "ETF": rows["fact_return_daily.csv"], "Reference portfolio": rows["fact_portfolio_return_daily.csv"],
        "Strategy": rows["fact_strategy_return_daily.csv"]}
    assert set(f["Prices by Asset[Ticker]"].values()) == {3749} and len(f["Prices by Asset[Ticker]"]) == 9
    assert sum(f["Returns by Date[Is Reporting Period]"].values()) == 59203
    assert set(f["Correlation Matrix by Analysis Window[Window Code]"].values()) == {81}


def test_engine_data_unchanged_from_stage_07(profile):
    old = json.loads((PROFILE.parent / "stage07_model_profile.json").read_text(encoding="utf-8-sig"))
    simple = lambda p: {t: (v["rows"], {c: (x["data_type"], x["blanks"]) for c, x in v["columns"].items()})  # noqa: E731
                        for t, v in p["tables"].items()}
    assert simple(profile) == simple(old)
    assert profile["measures"] == 0
    assert all(v["partition_state"] == [1] for v in profile["tables"].values())
