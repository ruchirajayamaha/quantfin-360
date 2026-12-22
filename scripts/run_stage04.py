"""Stage 04 pipeline: reference analytics -> warehouse analytics layer -> tests -> exports -> docs.

Usage (from the project root):
  .venv\\Scripts\\python.exe scripts\\run_stage04.py compute   # data/analytics/*.parquet from the warehouse
  .venv\\Scripts\\python.exe scripts\\run_stage04.py all       # compute, rebuild warehouse (incl. analytics),
                                                             # SQL tests, Power BI export, dictionary

Requires the Stage 03 warehouse (scripts/run_stage03.py build).
"""

from __future__ import annotations

import argparse
import subprocess
import sys

from quantfin import warehouse as wh
from quantfin.analytics.compute import compute_all
from quantfin.paths import PROJECT_ROOT


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["compute", "all"])
    args = ap.parse_args()
    print("== compute reference analytics")
    compute_all()
    if args.cmd == "all":
        # rebuild (now including the analytics layer), test, export, document
        return subprocess.call([sys.executable, str(PROJECT_ROOT / "scripts" / "run_stage03.py"), "all"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
