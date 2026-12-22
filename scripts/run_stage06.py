"""Compact Stage 06 pipeline: forecasts, VaR coverage, efficient frontier -> warehouse -> Power BI exports.

Usage (from the project root):
  .venv\\Scripts\\python.exe scripts\\run_stage06.py compute   # data/predictive/*.parquet from the warehouse
  .venv\\Scripts\\python.exe scripts\\run_stage06.py all       # compute, rebuild warehouse, SQL tests, exports, docs
"""

from __future__ import annotations

import argparse
import subprocess
import sys

from quantfin.paths import PROJECT_ROOT
from quantfin.predictive.compute import compute_all


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["compute", "all"])
    args = ap.parse_args()
    print("== predictive analytics and efficient frontier")
    compute_all()
    if args.cmd == "all":
        return subprocess.call([sys.executable, str(PROJECT_ROOT / "scripts" / "run_stage03.py"), "all"])
    return 0


if __name__ == "__main__":
    sys.exit(main())