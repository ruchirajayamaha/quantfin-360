"""Stage 07 acceptance tests: the Power Query layer of powerbi/QUANTFIN360 (PQ-1 .. PQ-6).

Two kinds of test:

* Static tests read the PBIP source exactly as Power BI Desktop saved it (TMDL) and check the
  Power Query contract: one configurable folder parameter, data/powerbi exports only, named steps,
  explicit types, query groups, descriptions, Append/Merge/Unpivot present, no Stage 08/09 work.
* Refresh tests compare docs/powerbi/evidence/stage07_model_profile.json - written by
  scripts/profile_powerbi_model.ps1 from the model loaded in Power BI Desktop's own engine - with the
  export files: every table's row count and every column's blank count must be explained by the
  source CSV and the documented null rule. Because the model uses returnErrorValuesAsNull, this is
  what proves no value was silently lost to a type-conversion error.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import pytest
import yaml

from quantfin.paths import PROJECT_ROOT

PBI = PROJECT_ROOT / "powerbi"
SM = PBI / "QUANTFIN360.SemanticModel"
DEF = SM / "definition"
EXPORTS = PROJECT_ROOT / "data" / "powerbi"
PROFILE = PROJECT_ROOT / "docs" / "powerbi" / "evidence" / "stage07_model_profile.json"
GROUPS = {"Parameters", "Functions", "Staging", "Dimensions", "Facts", "Data Quality"}
EXPECTED_TABLES = {
    "Dimensions": {"Date", "Asset", "Series", "Macro Series", "Factor", "Analysis Window", "Stress Period"},
    "Facts": {"Returns", "Prices", "Dividends", "Risk-Free Rate", "Factor Returns", "Macro Point-in-Time",
              "Macro Releases", "Strategy Rebalances", "Strategy Target Weights", "Strategy Month-End Weights",
              "Reference Portfolio Weights", "Risk Contribution", "Correlation Matrix",
              "Factor Regression Coefficients", "Factor Regression Fit"},
    "Data Quality": {"DQ Checks", "DQ Missing Data", "Dividend Cross-Check", "Data Corrections", "Source Snapshots"},
}
# Added by the compact Stage 06 (tested in test_stage06_integration.py)
STAGE06_TABLES = {"Dimensions": {"Forecast Model", "Frontier Portfolio"},
                  "Facts": {"Volatility Forecasts", "VaR Backtest", "Frontier Weights"}}
# Desktop's default step names (any case, optional number suffix): a query must not keep them
DEFAULT_STEP = re.compile(
    r"^(changed type|renamed columns|removed columns|removed other columns|filtered rows|added custom|custom|"
    r"merged queries|appended query|expanded .+|promoted headers|replaced value|reordered columns|"
    r"sorted rows|grouped rows|unpivoted (other )?columns|added conditional column|added index|"
    r"inserted .+|kept first rows|removed top rows|removed duplicates|navigation)\d*$", re.I)


# ----------------------------------------------------------------------------- TMDL parsing
def _unquote(name: str) -> str:
    name = name.strip()
    return name[1:-1].replace("''", "'") if name.startswith("'") and name.endswith("'") else name


def _m_block(lines: list[str], start: int) -> str:
    """M text that follows a 'source =' or multi-line 'expression X =' header at lines[start]."""
    body, depth = [], None
    for line in lines[start + 1:]:
        if not line.strip():
            body.append("")
            continue
        ind = len(line) - len(line.lstrip("\t"))
        if depth is None:
            depth = ind
        if ind < depth:
            break
        body.append(line[depth:])
    return "\n".join(body).strip()


@lru_cache(maxsize=None)
def tables() -> dict[str, dict]:
    out = {}
    for p in sorted((DEF / "tables").glob("*.tmdl")):
        lines = p.read_text(encoding="utf-8").splitlines()
        t = {"file": p.name, "columns": {}, "description": None, "group": None, "m": None, "measures": 0}
        col = None
        for i, line in enumerate(lines):
            if line.startswith("table "):
                t["name"] = _unquote(line[6:])
                if i and lines[i - 1].startswith("///"):
                    t["description"] = lines[i - 1][3:].strip()
            elif line.startswith("\tcolumn "):
                col = _unquote(line[8:].split("=")[0])
                t["columns"][col] = {}
            elif line.startswith("\tmeasure "):
                t["measures"] += 1
            elif col and line.startswith("\t\tdataType: "):
                t["columns"][col]["dataType"] = line.split(": ", 1)[1].strip()
            elif col and line.startswith("\t\tsourceColumn: "):
                t["columns"][col]["sourceColumn"] = line.split(": ", 1)[1].strip()
            elif line.startswith("\tpartition "):
                col = None
                t["partition"] = line.strip()
            elif line.startswith("\t\tqueryGroup: "):
                t["group"] = _unquote(line.split(": ", 1)[1])
            elif line.strip() == "source =":
                t["m"] = _m_block(lines, i)
        out[t["name"]] = t
    return out


@lru_cache(maxsize=None)
def expressions() -> dict[str, dict]:
    lines = (DEF / "expressions.tmdl").read_text(encoding="utf-8").splitlines()
    out = {}
    for i, line in enumerate(lines):
        m = re.match(r"^expression (\S+) =(.*)$", line)
        if not m:
            continue
        name, inline = m.group(1), m.group(2).strip()
        e = {"description": lines[i - 1][3:].strip() if i and lines[i - 1].startswith("///") else None,
             "m": inline if inline else _m_block(lines, i), "group": None}
        for nxt in lines[i + 1:]:
            if nxt.startswith("expression ") or nxt.startswith("///"):
                break
            if nxt.startswith("\tqueryGroup: "):
                e["group"] = _unquote(nxt.split(": ", 1)[1])
        out[name] = e
    return out


def all_queries() -> dict[str, str]:
    q = {n: t["m"] for n, t in tables().items()}
    q.update({n: e["m"] for n, e in expressions().items()})
    return q


def step_names(m: str) -> list[str]:
    body = m.split("\nin\n")[0] if "\nin\n" in m else m
    return re.findall(r'^\s*(#"[^"]+"|[A-Za-z_][A-Za-z0-9_]*)\s*=', body, flags=re.M)


def renames(m: str) -> dict[str, str]:
    """new name -> old name for every Table.RenameColumns pair in a query."""
    out = {}
    for call in re.findall(r"Table\.RenameColumns\(.*?\}\}\)", m, flags=re.S):
        for old, new in re.findall(r'\{"([^"]+)",\s*"([^"]+)"\}', call):
            out[new] = old
    return out


def source_file(name: str) -> str | None:
    """Export file a table (or the src_ query it starts from) reads."""
    m = tables()[name]["m"] if name in tables() else expressions()[name]["m"]
    hit = re.search(r'fnLoadCsv\("([^"]+)"\)', m)
    if hit:
        return hit.group(1)
    hit = re.search(r"^\s*Source\s*=\s*(src_\w+)\s*,", m, flags=re.M)
    return source_file(hit.group(1)) if hit else None


@lru_cache(maxsize=None)
def manifest() -> dict:
    return json.loads((EXPORTS / "_export_manifest.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def csv_profile(file: str) -> tuple[int, dict[str, int]]:
    with open(EXPORTS / file, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    blanks = Counter()
    for r in rows:
        for k, v in r.items():
            blanks[k] += v == ""
    return len(rows), dict(blanks)


def csv_rows(file: str) -> list[dict]:
    with open(EXPORTS / file, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ----------------------------------------------------------------------------- static tests
def test_project_files_present_and_local_files_ignored():
    pbip = json.loads((PBI / "QUANTFIN360.pbip").read_text(encoding="utf-8"))
    assert pbip["artifacts"] == [{"report": {"path": "QUANTFIN360.Report"}}]
    pbir = json.loads((PBI / "QUANTFIN360.Report" / "definition.pbir").read_text(encoding="utf-8"))
    assert pbir["datasetReference"]["byPath"]["path"] == "../QUANTFIN360.SemanticModel"
    assert (DEF / "database.tmdl").read_bytes().startswith(b"database\r\n\tcompatibilityLevel: 1606")
    ignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "**/.pbi/cache.abf" in ignore and "**/.pbi/localSettings.json" in ignore


def test_expected_tables_and_query_groups():
    assert set(tables()) == set().union(*EXPECTED_TABLES.values(), *STAGE06_TABLES.values())
    for source in (EXPECTED_TABLES, STAGE06_TABLES):
        for group, names in source.items():
            for n in names:
                assert tables()[n]["group"] == group, n
    exprs = expressions()
    assert {n for n, e in exprs.items() if e["group"] == "Parameters"} == {"DataFolder", "DataStartDate"}
    assert {n for n, e in exprs.items() if e["group"] == "Functions"} == {"fnLoadCsv"}
    staging = {n for n, e in exprs.items() if e["group"] == "Staging"}
    assert staging and all(n.startswith(("src_", "stg_")) for n in staging)
    assert set(exprs) == staging | {"DataFolder", "DataStartDate", "fnLoadCsv"}
    model = (DEF / "model.tmdl").read_text(encoding="utf-8")
    declared = {_unquote(g) for g in re.findall(r"^queryGroup (.+)$", model, flags=re.M)}
    assert declared == GROUPS


def test_every_query_is_described():
    missing = [n for n, t in tables().items() if not t["description"]]
    missing += [n for n, e in expressions().items() if not e["description"]]
    assert not missing


def test_datafolder_parameter_points_to_powerbi_exports():
    m = expressions()["DataFolder"]["m"]
    hit = re.match(r'^"([^"]+)" meta \[(.+)\]$', m)
    assert hit, m
    path, meta = hit.groups()
    assert path.endswith("\\")
    if (EXPORTS / "_export_manifest.json").exists():
        assert Path(path).resolve() == EXPORTS.resolve()
    assert re.search(r'IsParameterQuery\s*=\s*true', meta) and re.search(r'Type\s*=\s*"Text"', meta)
    start = expressions()["DataStartDate"]["m"]
    y, mo, d = map(int, re.match(r"#date\((\d+),\s*(\d+),\s*(\d+)\)", start).groups())
    cfg = yaml.safe_load((PROJECT_ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))
    assert f"{y:04d}-{mo:02d}-{d:02d}" == str(cfg["dates"]["data_start"])


def test_only_the_powerbi_export_folder_is_read():
    connectors = re.compile(r"\b(File\.Contents|Folder\.(Files|Contents)|Csv\.Document|Web\.Contents|"
                            r"Excel\.Workbook|Json\.Document|Sql\.Database|Odbc\.|OleDb\.|Python\.Execute|"
                            r"R\.Execute|Parquet\.Document|DuckDB)", re.I)
    for name, m in all_queries().items():
        if name == "DataFolder":
            continue  # the one place a path lives (checked in the parameter test)
        if name == "fnLoadCsv":
            assert "Folder.Files(DataFolder)" in m and "Csv.Document" in m
            continue
        assert not connectors.search(m), f"{name} reads a source directly"
        assert not re.search(r"[A-Za-z]:\\\\?|data[/\\](curated|warehouse|raw|staging)", m), name
    files = {f for m in all_queries().values() for f in re.findall(r'fnLoadCsv\("([^"]+)"\)', m)}
    assert files
    if not (EXPORTS / "_export_manifest.json").exists():
        pytest.skip("no Power BI exports (run pipeline to generate data/powerbi/_export_manifest.json)")
    assert files <= set(manifest()["files"]), files - set(manifest()["files"])


def test_steps_have_meaningful_names():
    bad = {}
    for name, m in all_queries().items():
        if name in ("DataFolder", "DataStartDate"):
            continue
        steps = [s.strip('#"') for s in step_names(m)]
        assert steps, name
        bad.update({f"{name}: {s}": s for s in steps if DEFAULT_STEP.match(s)})
    assert not bad, sorted(bad)


def test_every_csv_query_sets_explicit_types_with_culture():
    has_exports = (EXPORTS / "_export_manifest.json").exists()
    for name, m in all_queries().items():
        if "fnLoadCsv(" in m:
            assert '#"Set data types" = Table.TransformColumnTypes(' in m, name
            call = m.split('#"Set data types" = Table.TransformColumnTypes(', 1)[1].split("}}, ", 1)[1]
            assert call.startswith('"en-US")'), f"{name}: types must be parsed with an explicit culture"
            if has_exports:
                src = source_file(name)
                typed = set(re.findall(r'\{"([^"]+)",\s*(?:type \w+|Int64\.Type)\}',
                                       m.split('#"Set data types"', 1)[1].split("),", 1)[0]))
                header = set(next(csv.reader(open(EXPORTS / src, encoding="utf-8"))))
                assert typed == header, f"{name}: untyped {header - typed}, unknown {typed - header}"
    if not has_exports:
        pytest.skip("CSV header comparison skipped (run pipeline to generate data/powerbi/*.csv)")


def test_empty_fields_become_nulls_before_typing():
    m = expressions()["fnLoadCsv"]["m"]
    assert re.search(r'Table\.TransformColumns\(#"Used first row as headers", \{\}, each if _ = "" then null else _\)', m)
    assert "Encoding = 65001" in m and "QuoteStyle.Csv" in m
    assert "error Error.Record" in m  # a missing export fails loudly instead of loading nothing


def test_append_merge_and_unpivot_are_present():
    t = tables()
    assert "Table.Combine({stg_Returns_ETF, stg_Returns_Reference, stg_Returns_Strategy})" in t["Returns"]["m"]
    assert "Table.Combine({stg_Series_ETF, stg_Series_Reference, stg_Series_Strategy})" in t["Series"]["m"]
    assert "Table.NestedJoin(" in t["Macro Series"]["m"] and "JoinKind.LeftOuter" in t["Macro Series"]["m"]
    assert t["Correlation Matrix"]["m"].count("Table.NestedJoin(") == 2
    assert "Table.UnpivotOtherColumns(" in t["Factor Returns"]["m"]
    assert "[observation_date] >= DataStartDate" in t["Macro Releases"]["m"]
    # appended staging queries share exactly one schema
    schemas = {n: re.search(r'#"Selected (?:returns|series) columns" = Table\.SelectColumns\([^{]+\{(.+?)\}\)',
                            expressions()[n]["m"], flags=re.S).group(1)
               for n in expressions() if n.startswith("stg_")}
    assert len({v for k, v in schemas.items() if k.startswith("stg_Returns")}) == 1
    assert len({v for k, v in schemas.items() if k.startswith("stg_Series")}) == 1


def test_series_key_rule_is_consistent():
    """Series Key = asset key (1-9), 100 + portfolio key, 200 + strategy key - in every query."""
    for name, m in all_queries().items():
        for expr in re.findall(r'"Series Key", each ([^,]+),', m):
            assert expr in ("[asset_key]", "100 + [portfolio_key]", "200 + [strategy_key]"), (name, expr)


def test_no_calculated_columns_or_tables():
    """All columns come from Power Query; calculations are measures (tested in test_stage09_dax_measures.py)."""
    text = "".join(p.read_text(encoding="utf-8") for p in DEF.rglob("*.tmdl"))
    for pattern in (r"^\tcolumn .* = ", r"^\t*calculationGroup", r"^\t*role ", r"^\t*perspective ", r"= calculated$"):
        assert not re.search(pattern, text, flags=re.M), pattern
    settings = json.loads((SM / ".pbi" / "editorSettings.json").read_text(encoding="utf-8"))
    assert not settings.get("autodetectRelationships") and not settings.get("typeDetectionEnabled")


def test_declared_columns_match_query_output_names():
    for name, t in tables().items():
        for col, c in t["columns"].items():
            assert c["sourceColumn"] == col, f"{name}.{col}"
            assert c["dataType"] in {"string", "int64", "double", "dateTime", "boolean"}


# ----------------------------------------------------------------------------- refresh tests
@pytest.fixture(scope="module")
def profile() -> dict:
    if not PROFILE.exists():
        pytest.skip("no refresh profile (run scripts/profile_powerbi_model.ps1 with the project open)")
    if not (EXPORTS / "_export_manifest.json").exists():
        pytest.skip("data/powerbi exports not built")
    return json.loads(PROFILE.read_text(encoding="utf-8-sig"))


# label columns added in Stage 10, after this profile was taken
STAGE10_COLUMNS = {"Macro Series": {"Indicator"}, "Series": {"Short Name"}, "Stress Period": {"Episode"}}


def test_profile_covers_every_table_with_ready_partitions(profile):
    assert set(profile["tables"]) == set().union(*EXPECTED_TABLES.values())       # the tables of Stage 07
    assert profile["relationships"] == 0 and profile["measures"] == 0
    for name, t in profile["tables"].items():
        assert t["partition_state"] == [1], name          # 1 = Ready
        assert set(t["columns"]) | STAGE10_COLUMNS.get(name, set()) == set(tables()[name]["columns"]), name
        for col, c in t["columns"].items():
            assert c["data_type"] == tables()[name]["columns"][col]["dataType"], f"{name}.{col}"


def _expected_rows(name: str) -> int:
    rows = lambda f: manifest()["files"][f]["rows"]  # noqa: E731
    special = {
        "Returns": rows("fact_return_daily.csv") + rows("fact_portfolio_return_daily.csv")
        + rows("fact_strategy_return_daily.csv"),
        "Series": rows("dim_asset.csv") + rows("dim_portfolio.csv") + rows("dim_strategy.csv"),
        "Factor Returns": rows("fact_factor_daily.csv") * 6,
        "Factor": 7,
        "Macro Releases": sum(r["observation_date"] >= "2012-01-01" for r in csv_rows("fact_macro_observation.csv")),
    }
    return special[name] if name in special else rows(source_file(name))


def test_refreshed_row_counts_match_exports(profile):
    got = {n: t["rows"] for n, t in profile["tables"].items()}
    want = {n: _expected_rows(n) for n in profile["tables"]}
    assert got == want
    assert got["Returns"] == 59203 and got["Series"] == 17 and got["Macro Releases"] == 52900


def test_blank_values_are_explained_by_source_nulls(profile):
    """Every blank in a loaded column is an empty field in the export (no conversion errors)."""
    checked = 0
    for name, t in profile["tables"].items():
        src = source_file(name)
        if src is None or name in ("Macro Releases",):
            continue
        _, src_blanks = csv_profile(src)
        back = renames(tables()[name]["m"])
        for col, c in t["columns"].items():
            origin = back.get(col, col)
            if origin in src_blanks:
                assert c["blanks"] == src_blanks[origin], f"{name}.{col}: {c['blanks']} vs {src_blanks[origin]}"
                checked += 1
    assert checked > 150


def test_null_rule_in_appended_and_derived_columns(profile):
    p = {n: {c: v["blanks"] for c, v in t["columns"].items()} for n, t in profile["tables"].items()}
    rows = lambda f: manifest()["files"][f]["rows"]  # noqa: E731
    etf, ref, strat = rows("fact_return_daily.csv"), rows("fact_portfolio_return_daily.csv"), rows("fact_strategy_return_daily.csv")
    assert p["Returns"]["Return"] == p["Returns"]["Gross Return"] == p["Returns"]["Date"] == 0
    assert p["Returns"]["Price Return"] == ref + strat + csv_profile("fact_return_daily.csv")[1]["price_return"]
    assert p["Returns"]["Turnover"] == etf + ref + csv_profile("fact_strategy_return_daily.csv")[1]["turnover"]
    assert p["Returns"]["Transaction Cost"] == etf + ref
    strategies = csv_rows("dim_strategy.csv")
    assert p["Series"]["Method"] == p["Series"]["Rebalancing"] == 9
    assert p["Series"]["Max Weight"] == 9 + 2 + sum(r["max_weight"] == "" for r in strategies)
    assert p["Series"]["Transaction Cost (bps)"] == 9 + 2
    assert p["Stress Period"]["Is Recovered"] == 0
    assert p["Macro Series"]["Coverage Start"] == p["Macro Series"]["Observations"] == 0   # every series merged
    assert p["Correlation Matrix"]["Row Ticker"] == p["Correlation Matrix"]["Column Ticker"] == 0
    kept = [r for r in csv_rows("fact_macro_observation.csv") if r["observation_date"] >= "2012-01-01"]
    no_first = sum(r["first_release_value"] == "" for r in kept)
    assert p["Macro Releases"]["First Release Value"] == p["Macro Releases"]["Revision"] == no_first
    assert p["DQ Checks"]["Run At (UTC)"] == 0 and p["Source Snapshots"]["Completed At (UTC)"] == 0
