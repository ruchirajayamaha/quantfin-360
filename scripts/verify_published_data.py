"""Verify the datasets published in this repository (standard library only).

Checks every published file in data/PUBLICATION_MANIFEST.json: SHA-256, size and, for CSV files,
row count, column count and foreign keys. Exits with code 1 if anything differs.

Usage: python scripts/verify_published_data.py
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POWERBI = ROOT / "data" / "powerbi"

# (child file, child column) -> (parent file, parent column)
RELATIONSHIPS = {
    ("fact_correlation_matrix.csv", "asset_key_1"): ("dim_asset.csv", "asset_key"),
    ("fact_correlation_matrix.csv", "asset_key_2"): ("dim_asset.csv", "asset_key"),
    ("fact_correlation_matrix.csv", "window_code"): ("dim_analysis_window.csv", "window_code"),
    ("fact_factor_regression_coef.csv", "asset_key"): ("dim_asset.csv", "asset_key"),
    ("fact_factor_regression_fit.csv", "asset_key"): ("dim_asset.csv", "asset_key"),
    ("fact_frontier_weight.csv", "asset_key"): ("dim_asset.csv", "asset_key"),
    ("fact_frontier_weight.csv", "point_key"): ("dim_frontier_portfolio.csv", "point_key"),
    ("fact_portfolio_weight.csv", "asset_key"): ("dim_asset.csv", "asset_key"),
    ("fact_portfolio_weight.csv", "portfolio_key"): ("dim_portfolio.csv", "portfolio_key"),
    ("fact_risk_contribution.csv", "asset_key"): ("dim_asset.csv", "asset_key"),
    ("fact_risk_contribution.csv", "portfolio_key"): ("dim_portfolio.csv", "portfolio_key"),
    ("fact_risk_contribution.csv", "window_code"): ("dim_analysis_window.csv", "window_code"),
    ("fact_strategy_rebalance.csv", "strategy_key"): ("dim_strategy.csv", "strategy_key"),
    ("fact_strategy_rebalance.csv", "execution_date"): ("dim_date.csv", "date"),
    ("fact_strategy_target_weight.csv", "asset_key"): ("dim_asset.csv", "asset_key"),
    ("fact_strategy_target_weight.csv", "strategy_key"): ("dim_strategy.csv", "strategy_key"),
    ("fact_strategy_target_weight.csv", "signal_date"): ("dim_date.csv", "date"),
    ("fact_volatility_forecast.csv", "model_code"): ("dim_forecast_model.csv", "model_code"),
    ("fact_volatility_forecast.csv", "origin_date"): ("dim_date.csv", "date"),
}


def read(path: Path) -> tuple[list[str], list[list[str]]]:
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def column(name: str, col: str) -> set[str]:
    header, rows = read(POWERBI / name)
    i = header.index(col)
    return {r[i] for r in rows if r[i] != ""}


def main() -> int:
    datasets = json.loads((ROOT / "data" / "PUBLICATION_MANIFEST.json").read_text(encoding="utf-8"))["datasets"]
    published = [d for d in datasets if d["published"]]
    errors = []
    for d in published:
        path = ROOT / d["path"]
        if not path.is_file():
            errors.append(f"missing: {d['path']}")
            continue
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != d["sha256"] or len(raw) != d["bytes"]:
            errors.append(f"content differs: {d['path']}")
        if path.suffix == ".csv":
            header, rows = read(path)
            if (len(rows), len(header)) != (d["rows"], d["columns"]) or any(len(r) != len(header) for r in rows):
                errors.append(f"shape differs: {d['path']}")
    for (child, ccol), (parent, pcol) in RELATIONSHIPS.items():
        orphans = column(child, ccol) - column(parent, pcol)
        if orphans:
            errors.append(f"{child}[{ccol}] has {len(orphans)} values missing from {parent}[{pcol}]")
    print(f"{len(published)} published files, {len(RELATIONSHIPS)} relationships, {len(errors)} errors")
    print("\n".join(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
