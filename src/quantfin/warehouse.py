"""DuckDB warehouse: build, SQL tests, Power BI exports, contract and data dictionary.

Layout
  sql/staging/*.sql   schemas + typed copies of data/staging parquet
  sql/core/*.sql      star schema (enforced PK/FK) + audit tables
  sql/marts/*.sql     point-in-time macro, risk-free, Power BI export views
  sql/tests/*.sql     data tests: each query returns violating rows (0 rows = pass)

The warehouse file (data/warehouse/quantfin.duckdb) is a derived artifact: it is rebuilt from
scratch on every build (into a temporary file, swapped in only on success).
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import yaml

from quantfin.paths import CONFIG_DIR, MANIFEST_DIR, PROJECT_ROOT, SQL_DIR, STAGING_DIR

WAREHOUSE_DIR = PROJECT_ROOT / "data" / "warehouse"
WAREHOUSE_PATH = WAREHOUSE_DIR / "quantfin.duckdb"
POWERBI_DIR = PROJECT_ROOT / "data" / "powerbi"
ANALYTICS_DIR = PROJECT_ROOT / "data" / "analytics"
ANALYTICS_MANIFEST = ANALYTICS_DIR / "_manifest.json"
BACKTEST_DIR = PROJECT_ROOT / "data" / "backtest"
BACKTEST_MANIFEST = BACKTEST_DIR / "_manifest.json"
PREDICTIVE_DIR = PROJECT_ROOT / "data" / "predictive"
PREDICTIVE_MANIFEST = PREDICTIVE_DIR / "_manifest.json"
CONTRACT_PATH = CONFIG_DIR / "powerbi_export_contract.yaml"
DICTIONARY_PATH = PROJECT_ROOT / "docs" / "warehouse" / "WAREHOUSE_DICTIONARY.md"
BUILD_LAYERS = ["staging", "core", "marts"]          # always built
OPTIONAL_LAYERS = {"analytics": ANALYTICS_MANIFEST,  # built (in this order) when the manifest exists
                   "backtest": BACKTEST_MANIFEST,
                   "predictive": PREDICTIVE_MANIFEST}


# --------------------------------------------------------------------------- helpers
def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=PROJECT_ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def sql_files(layer: str) -> list[Path]:
    return sorted((SQL_DIR / layer).glob("*.sql"))


def render(sql: str) -> str:
    return (sql.replace("{{STAGING}}", STAGING_DIR.as_posix())
               .replace("{{ANALYTICS}}", ANALYTICS_DIR.as_posix())
               .replace("{{BACKTEST}}", BACKTEST_DIR.as_posix())
               .replace("{{PREDICTIVE}}", PREDICTIVE_DIR.as_posix()))


def layers_to_build() -> list[str]:
    return BUILD_LAYERS + [name for name, marker in OPTIONAL_LAYERS.items() if marker.is_file()]


def built_layers(con) -> list[str]:
    return con.execute("SELECT layers FROM audit.warehouse_build").fetchall()[0][0].split(",")


def layer_export_views(layer: str) -> set[str]:
    """Export views (mart.pbi_*) created by a layer's SQL files."""
    names = set()
    for f in sql_files(layer):
        names |= set(re.findall(r"CREATE VIEW mart\.(pbi_\w+)", f.read_text(encoding="utf-8")))
    return names


def connect(read_only: bool = True) -> duckdb.DuckDBPyConnection:
    if not WAREHOUSE_PATH.is_file():
        raise FileNotFoundError("Warehouse not built. Run: scripts/run_stage03.py build")
    return duckdb.connect(str(WAREHOUSE_PATH), read_only=read_only)


# --------------------------------------------------------------------------- provenance loaders
def _load_source_snapshots(con: duckdb.DuckDBPyConnection) -> None:
    pinned = (yaml.safe_load((CONFIG_DIR / "project.yaml").read_text(encoding="utf-8"))
              .get("data_snapshots") or {})
    rows = []
    for path in sorted(MANIFEST_DIR.glob("*.json")):
        m = json.loads(path.read_text(encoding="utf-8"))
        rows.append((m["source"], m["snapshot_id"], m["completed_at_utc"], len(m["files"]),
                     sum(f["bytes"] for f in m["files"]), pinned.get(m["source"]) == m["snapshot_id"],
                     m["raw_dir"]))
    con.executemany("INSERT INTO audit.source_snapshot VALUES (?, ?, ?, ?, ?, ?, ?)", rows)


def _load_corrections(con: duckdb.DuckDBPyConnection) -> None:
    doc = yaml.safe_load((CONFIG_DIR / "data_corrections.yaml").read_text(encoding="utf-8")) or {}
    rows = [(c["id"], c["ticker"], c["date"], c["field"], float(c["vendor_value"]),
             float(c["corrected_value"]), c["evidence"]["issuer"], c["evidence"]["url"],
             c["evidence"]["issuer_snapshot"], c["verified_on"]) for c in doc.get("corrections", [])]
    con.executemany("INSERT INTO audit.data_correction VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)


# --------------------------------------------------------------------------- build
def build(verbose: bool = True) -> Path:
    WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = WAREHOUSE_DIR / "quantfin.building.duckdb"
    for p in (tmp, Path(str(tmp) + ".wal")):
        if p.exists():
            p.unlink()
    executed = []
    layers = layers_to_build()
    con = duckdb.connect(str(tmp))
    try:
        for layer in layers:
            for f in sql_files(layer):
                con.execute(render(f.read_text(encoding="utf-8")))
                executed.append(f.relative_to(PROJECT_ROOT).as_posix())
                if verbose:
                    print(f"  ran {f.relative_to(PROJECT_ROOT).as_posix()}")
            if layer == "core":
                _load_source_snapshots(con)
                _load_corrections(con)
        con.execute("INSERT INTO audit.warehouse_build VALUES (?, ?, ?, ?, ?, ?)", [
            datetime.now(timezone.utc).isoformat(timespec="seconds"), _git_commit(),
            duckdb.__version__, ", ".join(executed),
            "Rebuilt from data/staging parquet (Stage 02) and data/analytics parquet (Stage 04) when present",
            ",".join(layers)])
        con.execute("CHECKPOINT")
    finally:
        con.close()
    if WAREHOUSE_PATH.exists():
        WAREHOUSE_PATH.unlink()
    tmp.replace(WAREHOUSE_PATH)
    return WAREHOUSE_PATH


# --------------------------------------------------------------------------- SQL tests
@dataclass
class SqlTestResult:
    name: str
    description: str
    severity: str
    violations: int
    sample: list

    @property
    def passed(self) -> bool:
        return self.violations == 0


def _header(sql: str, key: str, default: str) -> str:
    m = re.search(rf"^--\s*{key}:\s*(.+)$", sql, flags=re.MULTILINE)
    return m.group(1).strip() if m else default


def run_sql_tests(con: duckdb.DuckDBPyConnection | None = None) -> list[SqlTestResult]:
    """Run sql/tests. A test declaring '-- requires: <layer>' runs only if that layer was built
    (and is reported as severity 'skipped' otherwise, never as a pass)."""
    own = con is None
    con = con or connect()
    results = []
    try:
        layers = built_layers(con)
        for f in sorted((SQL_DIR / "tests").glob("*.sql")):
            sql = f.read_text(encoding="utf-8")
            required = _header(sql, "requires", "")
            if required and required not in layers:
                results.append(SqlTestResult(f.stem, _header(sql, "description", f.stem), "skipped", 0, []))
                continue
            rows = con.sql(sql).fetchall()
            results.append(SqlTestResult(f.stem, _header(sql, "description", f.stem),
                                         _header(sql, "severity", "error"), len(rows),
                                         [tuple(str(v) for v in r) for r in rows[:5]]))
    finally:
        if own:
            con.close()
    return results


# --------------------------------------------------------------------------- Power BI exports
def export_views(con) -> list[str]:
    return [r[0] for r in con.execute(
        "SELECT view_name FROM duckdb_views() WHERE schema_name = 'mart' AND view_name LIKE 'pbi_%' "
        "ORDER BY view_name").fetchall()]


def view_schema(con, view: str) -> list[dict]:
    return [{"name": r[0], "type": r[1]} for r in con.execute(f"DESCRIBE mart.{view}").fetchall()]


CONTRACT_SECTIONS = {"exports": None, "analytics_exports": "analytics",   # section -> optional layer
                     "backtest_exports": "backtest", "predictive_exports": "predictive"}


def _section_of(view: str) -> str:
    for section, layer in CONTRACT_SECTIONS.items():
        if layer and view in layer_export_views(layer):
            return section
    return "exports"


def write_contract(con=None) -> Path:
    """Freeze the current export schema. Use only for a deliberate, reviewed schema change."""
    own = con is None
    con = con or connect()
    try:
        contract = {"description": "Frozen column contract for the Power BI CSV exports (data/powerbi). "
                                   "Changing a column here requires updating the Power Query layer. "
                                   "'exports' are always required; 'analytics_exports', 'backtest_exports' and "
                                   "'predictive_exports' are required whenever the analytics (Stage 04), backtest "
                                   "(Stage 05) or predictive (Stage 06) layer is built.",
                    **{section: {} for section in CONTRACT_SECTIONS}}
        for v in export_views(con):
            contract[_section_of(v)][v.removeprefix("pbi_")] = view_schema(con, v)
    finally:
        if own:
            con.close()
    CONTRACT_PATH.write_text(yaml.safe_dump(contract, sort_keys=False), encoding="utf-8")
    return CONTRACT_PATH


def check_contract(con) -> list[str]:
    doc = yaml.safe_load(CONTRACT_PATH.read_text(encoding="utf-8"))
    layers = built_layers(con)
    contract = {}
    for section, layer in CONTRACT_SECTIONS.items():
        if layer is None or layer in layers:
            contract.update(doc.get(section) or {})
    actual = {v.removeprefix("pbi_"): view_schema(con, v) for v in export_views(con)}
    problems = [f"missing export view: {k}" for k in contract if k not in actual]
    problems += [f"export not in contract: {k}" for k in actual if k not in contract]
    problems += [f"{k}: columns differ from contract" for k in contract
                 if k in actual and contract[k] != actual[k]]
    return problems


def export_powerbi(con=None) -> dict:
    own = con is None
    con = con or connect()
    POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    files = {}
    try:
        problems = check_contract(con)
        if problems:
            raise RuntimeError(f"Export contract violated: {problems}")
        for view in export_views(con):
            name = view.removeprefix("pbi_")
            out = POWERBI_DIR / f"{name}.csv"
            first_col = view_schema(con, view)[0]["name"]
            con.execute(f"COPY (SELECT * FROM mart.{view} ORDER BY ALL) TO '{out.as_posix()}' "
                        f"(HEADER, DELIMITER ',', DATEFORMAT '%Y-%m-%d', TIMESTAMPFORMAT '%Y-%m-%d %H:%M:%S')")
            rows = con.execute(f"SELECT count(*) FROM mart.{view}").fetchall()[0][0]
            files[f"{name}.csv"] = {"rows": rows, "columns": len(view_schema(con, view)),
                                    "bytes": out.stat().st_size,
                                    "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                                    "source_view": f"mart.{view}", "sort": f"ORDER BY ALL (first column {first_col})"}
        build_row = con.execute("SELECT * FROM audit.warehouse_build").fetchall()[0]
    finally:
        if own:
            con.close()
    manifest = {"exported_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "warehouse_built_at_utc": build_row[0], "warehouse_git_commit": build_row[1],
                "format": "CSV, UTF-8, comma, header, ISO dates (YYYY-MM-DD), '.' decimal, empty = NULL",
                "files": files}
    (POWERBI_DIR / "_export_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


# --------------------------------------------------------------------------- data dictionary
def write_dictionary(con=None) -> Path:
    own = con is None
    con = con or connect()
    try:
        tables = con.execute("""
            SELECT schema_name, table_name, comment, estimated_size, 'table' AS kind
            FROM duckdb_tables() WHERE schema_name IN ('core','mart','audit','analytics','backtest','predictive')
            UNION ALL
            SELECT schema_name, view_name, comment, NULL, 'view'
            FROM duckdb_views() WHERE schema_name = 'mart' AND NOT internal
            ORDER BY 1, 5, 2""").fetchall()
        cols = con.execute("""
            SELECT schema_name, table_name, column_name, data_type, is_nullable, comment
            FROM duckdb_columns() WHERE schema_name IN ('core','mart','audit','analytics','backtest','predictive')
            ORDER BY schema_name, table_name, column_index""").fetchall()
        pks = {(r[0], r[1]): r[2] for r in con.execute("""
            SELECT schema_name, table_name, string_agg(constraint_column_names::VARCHAR, ' ')
            FROM duckdb_constraints() WHERE constraint_type = 'PRIMARY KEY' GROUP BY 1, 2""").fetchall()}
        fks = {}
        for s, t, txt in con.execute("""
            SELECT schema_name, table_name, constraint_text FROM duckdb_constraints()
            WHERE constraint_type = 'FOREIGN KEY'""").fetchall():
            fks.setdefault((s, t), []).append(txt)
        counts = {}
        for s, t, *_rest in tables:
            counts[(s, t)] = con.execute(f'SELECT count(*) FROM "{s}"."{t}"').fetchall()[0][0]
    finally:
        if own:
            con.close()

    lines = ["# Warehouse data dictionary (generated)", "",
             "Generated from the DuckDB catalogue (`COMMENT ON` metadata, constraints and row counts) by "
             "`scripts/run_stage03.py docs`. Do not edit by hand.", "",
             "Schemas: `core` (star schema), `mart` (point-in-time marts and Power BI export views), "
             "`analytics` (Stage 04 reference analytics), `backtest` (Stage 05 walk-forward results), `predictive` (Stage 06 forecasts and frontier), `audit` (lineage and data quality). `staging` "
             "holds typed copies of the parquet inputs and is omitted here.", ""]
    for s, t, comment, _size, kind in tables:
        if kind == "view" and t.startswith("pbi_"):
            continue
        lines += [f"## `{s}.{t}` ({kind}, {counts[(s, t)]:,} rows)", "", comment or "", ""]
        if (s, t) in pks:
            lines.append(f"Primary key: `{pks[(s, t)]}`")
        for fk in fks.get((s, t), []):
            lines.append(f"Foreign key: `{fk}`")
        lines += ["", "| Column | Type | Nullable | Description |", "|---|---|---|---|"]
        for cs, ct, cn, dt, nullable, ccomment in cols:
            if (cs, ct) == (s, t):
                lines.append(f"| {cn} | {dt} | {'yes' if nullable else 'no'} | {ccomment or ''} |")
        lines.append("")
    views = [t for s, t, _c, _z, k in tables if k == "view" and t.startswith("pbi_")]
    lines += ["## Power BI export views", "",
              "Each `mart.pbi_*` view is exported to `data/powerbi/<name>.csv` (name without the `pbi_` prefix). "
              "Columns are frozen in `config/powerbi_export_contract.yaml`.", "",
              "| View | Rows | Export file |", "|---|---|---|"]
    lines += [f"| mart.{v} | {counts[('mart', v)]:,} | data/powerbi/{v.removeprefix('pbi_')}.csv |" for v in views]
    DICTIONARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    DICTIONARY_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return DICTIONARY_PATH
