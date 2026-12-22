import copy
from dataclasses import replace

import pytest

from quantfin.config import load_config, validate_config
from quantfin.paths import PROJECT_ROOT, find_project_root

EXPECTED = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "GLD", "VNQ"]


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def test_project_root_detected():
    assert (PROJECT_ROOT / "pyproject.toml").is_file()
    assert find_project_root(PROJECT_ROOT / "src" / "quantfin") == PROJECT_ROOT


def test_universe_and_benchmark(cfg):
    assert cfg.tickers == EXPECTED
    assert cfg.benchmark == "SPY"
    assert all(a.asset_class and a.name for a in cfg.assets)


def test_dates(cfg):
    assert cfg.data_start.isoformat() == "2012-01-01"
    assert cfg.reporting_start.isoformat() == "2015-01-01"
    assert cfg.end.isoformat() == "2026-11-30"


def test_backtest_guards_against_lookahead(cfg):
    assert cfg.raw["backtest"]["execution_lag_periods"] >= 1


def _with_backtest(cfg, **changes):
    raw = copy.deepcopy(cfg.raw)
    raw["backtest"].update(changes)
    return replace(cfg, raw=raw)


@pytest.mark.parametrize("changes, message", [
    ({"execution_lag_periods": 0}, "look-ahead"),
    ({"min_weight": 0.5, "max_weight": 0.4}, "Weight bounds"),
    ({"max_weight": 0.1}, "fully invested"),
])
def test_invalid_backtest_settings_rejected(cfg, changes, message):
    with pytest.raises(ValueError, match=message):
        validate_config(_with_backtest(cfg, **changes))


def test_benchmark_must_be_in_universe(cfg):
    with pytest.raises(ValueError, match="Benchmark"):
        validate_config(replace(cfg, benchmark="XYZ"))


def test_dates_must_be_ordered(cfg):
    with pytest.raises(ValueError, match="Dates"):
        validate_config(replace(cfg, reporting_start=cfg.data_start))
