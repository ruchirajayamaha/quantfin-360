"""Stage 03 pipeline: DuckDB warehouse build, SQL tests, Power BI exports and documentation.

Usage (from the project root):
  .venv\\Scripts\\python.exe scripts\\run_stage03.py build      # rebuild data/warehouse/quantfin.duckdb
  .venv\\Scripts\\python.exe scripts\\run_stage03.py test       # run sql/tests/*.sql
  .venv\\Scripts\\python.exe scripts\\run_stage03.py export     # write data/powerbi/*.csv (contract-checked)
  .venv\\Scripts\\python.exe scripts\\run_stage03.py docs       # regenerate docs/warehouse/WAREHOUSE_DICTIONARY.md
  .venv\\Scripts\\python.exe scripts\\run_stage03.py contract   # (re)write config/powerbi_export_contract.yaml
  .venv\\Scripts\\python.exe scripts\\run_stage03.py all        # build, test, export, docs

Input: the validated Stage 02 parquet files in data/staging (run scripts/run_stage02.py build first).
"""

from __future__ import annotations

import argparse
import sys

from quantfin import warehouse as wh


def cmd_test() -> int:
    results = wh.run_sql_tests()
    for r in results:
        if r.severity == "skipped":
            status = "SKIP"
        else:
            status = "PASS" if r.passed else ("FAIL" if r.severity == "error" else "WARN")
        print(f"[{status}] {r.name}: {r.description}" + ("" if r.passed else f"  ({r.violations} rows, e.g. {r.sample[:2]})"))
    skipped = [r for r in results if r.severity == "skipped"]
    failed = [r for r in results if not r.passed and r.severity == "error"]
    warned = [r for r in results if not r.passed and r.severity == "warn"]
    print(f"{len(results)} SQL tests: {len(results) - len(failed) - len(warned) - len(skipped)} pass, "
          f"{len(warned)} warn, {len(failed)} fail, {len(skipped)} skipped (layer not built)")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "test", "export", "docs", "contract", "all"])
    args = ap.parse_args()
    if args.cmd in ("build", "all"):
        print("== build"); print(f"  -> {wh.build()}")
    if args.cmd in ("test", "all"):
        print("== SQL tests")
        rc = cmd_test()
        if rc:
            return rc
    if args.cmd == "contract":
        print(f"wrote {wh.write_contract()}")
    if args.cmd in ("export", "all"):
        print("== Power BI export")
        m = wh.export_powerbi()
        for name, f in m["files"].items():
            print(f"  {name:32s} {f['rows']:>8,} rows  {f['columns']:>3} cols")
    if args.cmd in ("docs", "all"):
        print(f"== docs -> {wh.write_dictionary()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
