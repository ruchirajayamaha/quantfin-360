"""Stage 02 pipeline: download raw snapshots, build clean datasets, validate, export.

Usage (from the project root):
  .venv\\Scripts\\python.exe scripts\\run_stage02.py download [--sources yahoo ken_french fred]
  .venv\\Scripts\\python.exe scripts\\run_stage02.py build
  .venv\\Scripts\\python.exe scripts\\run_stage02.py validate
  .venv\\Scripts\\python.exe scripts\\run_stage02.py all

'build' and 'validate' use the snapshots pinned in config/project.yaml (data_snapshots),
or the most recent manifest for a source that is not pinned.
"""

from __future__ import annotations

import argparse
import sys

import yaml
from dotenv import load_dotenv

from quantfin.config import load_config
from quantfin.paths import CONFIG_DIR, PROJECT_ROOT

SOURCES = ["yahoo", "ken_french", "fred"]


def load_catalogue() -> dict:
    with open(CONFIG_DIR / "datasets.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def cmd_download(sources: list[str]) -> int:
    from quantfin.data import french, fred, yahoo

    cfg, cat = load_config(), load_catalogue()
    failed = []
    for src in sources:
        print(f"== download {src}")
        try:
            if src == "yahoo":
                snap = yahoo.download(cfg.tickers, cat["yahoo"])
            elif src == "ken_french":
                snap = french.download(cat["ken_french"])
            elif src == "fred":
                snap = fred.download(cat["fred"])
            print(f"   snapshot {snap.snapshot_id} ({len(snap.files)} files)")
        except fred.FredKeyMissing as exc:
            print(f"   SKIPPED: {exc}")
            failed.append(src)
        except Exception as exc:
            print(f"   FAILED: {type(exc).__name__}: {exc}")
            failed.append(src)
    return 1 if failed else 0


def cmd_build() -> int:
    from quantfin.data.build import build_all

    build_all()
    return 0


def cmd_validate() -> int:
    from quantfin.data.validate import run_validation

    results = run_validation(write_outputs=True)
    fails = [r for r in results if r.status == "FAIL"]
    print(f"{len(results)} checks: {sum(r.status == 'PASS' for r in results)} pass, "
          f"{sum(r.status == 'WARN' for r in results)} warn, {len(fails)} fail")
    return 1 if fails else 0


def main() -> int:
    load_dotenv(PROJECT_ROOT / ".env")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download")
    d.add_argument("--sources", nargs="+", choices=SOURCES, default=SOURCES)
    sub.add_parser("build")
    sub.add_parser("validate")
    sub.add_parser("all")
    args = ap.parse_args()

    if args.cmd == "download":
        return cmd_download(args.sources)
    if args.cmd == "build":
        return cmd_build()
    if args.cmd == "validate":
        return cmd_validate()
    rc = cmd_download(SOURCES)
    return rc or cmd_build() or cmd_validate()


if __name__ == "__main__":
    sys.exit(main())
