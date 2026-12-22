"""Print a toolchain and data-source readiness report.

Usage:  .venv\\Scripts\\python.exe scripts\\check_environment.py [--offline]
Exit code is 1 if any check FAILs (SKIP does not fail).
"""

from __future__ import annotations

import argparse

from dotenv import load_dotenv

from quantfin import __version__
from quantfin.config import load_config
from quantfin.diagnostics import run_all
from quantfin.paths import PROJECT_ROOT


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="skip network checks")
    args = parser.parse_args()

    load_dotenv(PROJECT_ROOT / ".env")  # optional, untracked
    cfg = load_config()

    print(f"QUANTFIN 360 environment check (quantfin {__version__})")
    print(f"Project root : {PROJECT_ROOT}")
    print(f"Universe     : {', '.join(cfg.tickers)} | benchmark {cfg.benchmark}")
    print(f"Dates        : data {cfg.data_start} | report {cfg.reporting_start} -> {cfg.end}")
    print("-" * 72)

    results = run_all(include_network=not args.offline)
    for r in results:
        print(r)
    failed = [r for r in results if r.status == "FAIL"]
    print("-" * 72)
    print(f"{len(results) - len(failed)} ok/skipped, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
