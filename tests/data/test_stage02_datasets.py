"""Tests on the real Stage 02 datasets (skipped when the data has not been built).

Run after:  .venv\\Scripts\\python.exe scripts\\run_stage02.py build
"""

import json

import pandas as pd
import pytest

from quantfin.config import load_config
from quantfin.data.build import trading_sessions
from quantfin.data.validate import run_validation
from quantfin.paths import CURATED_DIR, STAGING_DIR

pytestmark = pytest.mark.skipif(not (STAGING_DIR / "prices_daily.parquet").is_file(),
                                reason="Stage 02 datasets not built on this machine")

CFG = load_config()
SESSIONS = trading_sessions(CFG.data_start.isoformat(), CFG.end.isoformat())


def load(name):
    return pd.read_parquet(STAGING_DIR / f"{name}.parquet")


def test_validation_has_no_failures():
    results = run_validation(write_outputs=False)
    fails = [f"{r.dataset}/{r.check_id}: {r.detail}" for r in results if r.status == "FAIL"]
    assert not fails, fails


def test_prices_cover_every_session_for_every_ticker():
    p = load("prices_daily")
    assert len(p) == len(SESSIONS) * len(CFG.tickers)
    assert sorted(p["ticker"].unique()) == sorted(CFG.tickers)
    assert p["date"].min() == SESSIONS[0] and p["date"].max() == SESSIONS[-1]


def test_no_forward_filled_or_fabricated_prices():
    from quantfin.data.checks import stale_bars

    # a forward-filled session would repeat the previous full bar (OHLC and volume)
    assert stale_bars(load("prices_daily"), "prices_daily").metric == 0


def test_returns_start_from_prior_close_and_have_no_gaps():
    r = load("returns_daily")
    assert r[["total_return", "price_return"]].notna().all().all()
    assert r["date"].min() == SESSIONS[0]  # 2012-01-03 uses the 2011-12-30 close as base


def test_corrections_are_documented_rows_only():
    p = load("prices_daily")
    corrected = p[p["dividend_source"] != "yahoo"]
    assert set(zip(corrected["ticker"], corrected["date"].dt.strftime("%Y-%m-%d"))) == {
        ("TLT", "2012-11-01"), ("QQQ", "2020-09-21")}
    assert (corrected["dividend_vendor"] == 0).all()


def test_factors_are_decimals_and_end_at_library_release():
    f = load("factors_daily")
    assert f["rf"].between(0, 0.001).all()           # daily T-bill rate in decimal
    assert f["mkt_rf"].abs().max() < 0.2              # percent values would be ~100x larger
    assert set(f["date"]).issubset(set(SESSIONS))


def test_curated_exports_exist_and_match_staging():
    info = json.loads((CURATED_DIR / "build_info.json").read_text(encoding="utf-8"))
    for name, rows in info["tables"].items():
        assert rows == len(load(name))
    for f in ["dim_date", "dim_asset", "fact_price_daily", "fact_return_daily",
              "fact_return_monthly", "fact_dividend", "fact_factor_daily", "fact_factor_monthly",
              "fact_dq_check", "fact_dq_missing", "fact_dq_coverage", "fact_dq_dividend_crosscheck"]:
        assert (CURATED_DIR / f"{f}.csv").is_file(), f


def test_macro_available_date_never_precedes_period_end():
    path = STAGING_DIR / "macro_observations.parquet"
    if not path.is_file():
        pytest.skip("FRED data not downloaded yet")
    mo = load("macro_observations")
    ms = load("macro_series").set_index("series_id")
    v = mo[mo["available_date"].notna()]
    daily = v["series_id"].map(ms["frequency_short"]).eq("D")
    assert (v.loc[daily, "available_date"] >= v.loc[daily, "period_end"]).all()
    assert (v.loc[~daily, "available_date"] > v.loc[~daily, "period_end"]).all()
    # ex-post NBER indicator must never look usable in real time
    assert mo.loc[mo["series_id"] == "USREC", "available_date"].isna().all()
