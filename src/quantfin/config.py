"""Load and validate ``config/project.yaml``."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from quantfin.paths import CONFIG_DIR


@dataclass(frozen=True)
class Asset:
    ticker: str
    name: str
    asset_class: str
    sub_class: str


@dataclass(frozen=True)
class ProjectConfig:
    raw: dict[str, Any]
    assets: tuple[Asset, ...]
    benchmark: str
    data_start: date
    reporting_start: date
    end: date

    @property
    def tickers(self) -> list[str]:
        return [a.ticker for a in self.assets]


def _to_date(value: Any) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def load_config(path: Path | None = None) -> ProjectConfig:
    path = path or CONFIG_DIR / "project.yaml"
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)

    assets = tuple(Asset(**a) for a in raw["universe"]["assets"])
    cfg = ProjectConfig(
        raw=raw,
        assets=assets,
        benchmark=raw["universe"]["benchmark"],
        data_start=_to_date(raw["dates"]["data_start"]),
        reporting_start=_to_date(raw["dates"]["reporting_start"]),
        end=_to_date(raw["dates"]["end"]),
    )
    validate_config(cfg)
    return cfg


def validate_config(cfg: ProjectConfig) -> None:
    tickers = cfg.tickers
    if len(tickers) != len(set(tickers)):
        raise ValueError("Duplicate tickers in universe.")
    if cfg.benchmark not in tickers:
        raise ValueError(f"Benchmark {cfg.benchmark} is not in the asset universe.")
    if not (cfg.data_start < cfg.reporting_start < cfg.end):
        raise ValueError("Dates must satisfy data_start < reporting_start < end.")

    bt = cfg.raw["backtest"]
    if bt["execution_lag_periods"] < 1:
        raise ValueError("execution_lag_periods must be >= 1 to avoid look-ahead bias.")
    if not (0 <= bt["min_weight"] <= bt["max_weight"] <= 1):
        raise ValueError("Weight bounds must satisfy 0 <= min_weight <= max_weight <= 1.")
    if bt["max_weight"] * len(tickers) < 1:
        raise ValueError("max_weight is too small for a fully invested portfolio.")
