"""Stage 05 pipeline: walk-forward backtest -> warehouse backtest layer -> tests -> exports -> docs.

Usage (from the project root):
  .venv\\Scripts\\python.exe scripts\\run_stage05.py compute   # data/backtest/*.parquet from the warehouse
  .venv\\Scripts\\python.exe scripts\\run_stage05.py all       # compute, rebuild warehouse (incl. analytics and
                                                             # backtest layers), SQL tests, exports, dictionary

Requires the warehouse (Stage 03) and, for the full layer set, the Stage 04 analytics.
Specification: docs/backtest/BACKTEST_SPEC.md. Assumptions: config/project.yaml -> backtest.
"""

from __future__ import annotations

import argparse
import subprocess
import sys

from quantfin.backtest.compute import compute_all
from quantfin.paths import PROJECT_ROOT


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["compute", "all"])
    args = ap.parse_args()
    print("== walk-forward backtest")
    compute_all()
    if args.cmd == "all":
        return subprocess.call([sys.executable, str(PROJECT_ROOT / "scripts" / "run_stage03.py"), "all"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
