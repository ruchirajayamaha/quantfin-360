"""Stage 03 warehouse tests.

1. Every sql/tests/*.sql data test passes on the real warehouse.
2. Negative controls: the critical SQL tests detect deliberate corruption of a copy.
3. The point-in-time SQL logic is correct on a small synthetic case (incl. out-of-order release).
4. Power BI exports: contract, manifest hashes, and relationship keys checked independently in pandas.
"""

import hashlib
import json
import shutil
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from quantfin import warehouse as wh
from quantfin.paths import SQL_DIR, STAGING_DIR

pytestmark = pytest.mark.skipif(not (STAGING_DIR / "prices_daily.parquet").is_file(),
                                reason="Stage 02 staging data not built on this machine")

SQL_TESTS = sorted(p.stem for p in (SQL_DIR / "tests").glob("*.sql"))


@pytest.fixture(scope="module")
def warehouse():
    if not wh.WAREHOUSE_PATH.is_file():
        wh.build(verbose=False)
    con = wh.connect()
    yield con
    con.close()


def run_one(con, name: str) -> int:
    return len(con.sql((SQL_DIR / "tests" / f"{name}.sql").read_text(encoding="utf-8")).fetchall())


@pytest.mark.parametrize("name", SQL_TESTS)
def test_sql_data_test_passes(warehouse, name):
    assert run_one(warehouse, name) == 0, f"{name} returned violating rows"


# ------------------------------------------------------------------ negative controls
CORRUPTIONS = {
    "010_prices_complete_grid": "DELETE FROM core.fact_price_daily WHERE date = DATE '2020-03-16' AND asset_key = 1",
    "012_returns_reconcile_vendor": "UPDATE core.fact_return_daily SET total_return = total_return + 0.001 "
                                    "WHERE date = DATE '2020-03-16' AND asset_key = 1",
    "014_corrections_match_audit": "UPDATE core.fact_price_daily SET dividend_source = 'correction X' "
                                   "WHERE date = DATE '2019-03-15' AND asset_key = 1",
    "033_macro_pit_never_uses_future": "UPDATE mart.macro_daily_pit SET available_date = date + 1 "
                                       "WHERE date = DATE '2020-03-16' AND macro_series_key = 3",
    "034_macro_pit_is_latest_known": "UPDATE mart.macro_daily_pit SET observation_date = observation_date - 7 "
                                     "WHERE date = DATE '2020-03-16' AND macro_series_key = 3",
    "050_row_counts_match_staging": "DELETE FROM core.fact_macro_observation WHERE macro_series_key = 1 "
                                    "AND observation_date = DATE '2015-06-01'",
}


@pytest.fixture(scope="module")
def corrupt_copy(tmp_path_factory):
    if not wh.WAREHOUSE_PATH.is_file():
        wh.build(verbose=False)
    path = tmp_path_factory.mktemp("wh") / "copy.duckdb"
    shutil.copy2(wh.WAREHOUSE_PATH, path)
    return path


@pytest.mark.parametrize("name", list(CORRUPTIONS))
def test_negative_control_detects_corruption(corrupt_copy, name, tmp_path):
    path = tmp_path / "c.duckdb"
    shutil.copy2(corrupt_copy, path)
    con = duckdb.connect(str(path))
    try:
        assert run_one(con, name) == 0  # clean copy passes
        con.execute(CORRUPTIONS[name])
        assert run_one(con, name) > 0, f"{name} did not detect the corruption"
    finally:
        con.close()


# ------------------------------------------------------------------ point-in-time logic (synthetic)
def test_point_in_time_logic_on_synthetic_case():
    con = duckdb.connect(":memory:")
    con.execute("CREATE SCHEMA core; CREATE SCHEMA mart;")
    con.execute("""CREATE TABLE core.dim_date AS SELECT * FROM (VALUES
        (DATE '2024-03-01', true,  false), (DATE '2024-03-04', true, false),
        (DATE '2024-03-05', true,  false), (DATE '2024-03-29', true, true)) t(date, is_trading_day, is_month_end_trading_day)""")
    con.execute("""CREATE TABLE core.dim_macro_series AS SELECT * FROM (VALUES
        (1, 'X', false), (2, 'REC', true)) t(macro_series_key, series_id, is_ex_post)""")
    # series X: Jan value published 03-02; Feb value published 03-05; a late-published
    # December revision-like record (older period) appears 03-04 and must NOT replace Jan.
    con.execute("""CREATE TABLE core.fact_macro_observation AS SELECT * FROM (VALUES
        (1, DATE '2024-01-01', DATE '2024-01-31', 10.5, 10.0, DATE '2024-03-02', DATE '2024-03-02', 'first_release'),
        (1, DATE '2023-12-01', DATE '2023-12-31',  9.5,  9.0, DATE '2024-03-04', DATE '2024-03-04', 'first_release'),
        (1, DATE '2024-02-01', DATE '2024-02-29', 11.5, NULL, NULL,              DATE '2024-03-05', 'typical_lag_estimate'),
        (2, DATE '2024-01-01', DATE '2024-01-31',  1.0, NULL, NULL,              NULL,              'ex_post_label')
        ) t(macro_series_key, observation_date, period_end, value_latest, first_release_value,
            first_release_date, available_date, availability_basis)""")
    con.execute((SQL_DIR / "marts" / "210_macro_point_in_time.sql").read_text(encoding="utf-8"))
    got = con.sql("SELECT date, observation_date, value_pit, value_vintage FROM mart.macro_daily_pit ORDER BY date").df()
    assert list(got["date"].astype(str)) == ["2024-03-01", "2024-03-04", "2024-03-05", "2024-03-29"]
    assert pd.isna(got.loc[0, "observation_date"])                      # nothing published yet
    assert str(got.loc[1, "observation_date"])[:10] == "2024-01-01"     # older period published later is ignored
    assert got.loc[1, "value_pit"] == 10.0 and got.loc[1, "value_vintage"] == "first_release"
    assert str(got.loc[2, "observation_date"])[:10] == "2024-02-01"     # Feb known from 03-05
    assert got.loc[2, "value_pit"] == 11.5 and got.loc[2, "value_vintage"] == "latest_revised"
    assert con.execute("SELECT count(*) FROM mart.macro_daily_pit WHERE macro_series_key = 2").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM mart.macro_monthly_pit").fetchone()[0] == 1


# ------------------------------------------------------------------ Power BI exports
@pytest.fixture(scope="module")
def exports(warehouse):
    if not (wh.POWERBI_DIR / "_export_manifest.json").is_file():
        wh.export_powerbi(warehouse)
    return json.loads((wh.POWERBI_DIR / "_export_manifest.json").read_text(encoding="utf-8"))


def test_export_contract_unchanged(warehouse):
    assert wh.check_contract(warehouse) == []


def test_export_manifest_matches_files(exports):
    for name, meta in exports["files"].items():
        data = (wh.POWERBI_DIR / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == meta["sha256"], name
        assert len(pd.read_csv(wh.POWERBI_DIR / name, low_memory=False)) == meta["rows"], name
        assert data.count(b"\n") == meta["rows"] + 1, f"{name}: a record spans several lines"


def read(name):
    return pd.read_csv(wh.POWERBI_DIR / f"{name}.csv", low_memory=False)


def test_powerbi_relationship_keys_are_valid(exports):
    """Independent (pandas) check of every relationship the Power BI model will use."""
    dates = set(read("dim_date")["date"])
    assets = set(read("dim_asset")["asset_key"])
    series = set(read("dim_macro_series")["macro_series_key"])
    assert read("dim_date")["date"].is_unique and read("dim_asset")["asset_key"].is_unique
    assert read("dim_macro_series")["macro_series_key"].is_unique
    for fact, date_col in [("fact_price_daily", "date"), ("fact_return_daily", "date"),
                           ("fact_return_monthly", "month_end_date"), ("fact_dividend", "ex_date")]:
        f = read(fact)
        assert set(f[date_col]) <= dates, fact
        assert set(f["asset_key"]) <= assets, fact
        assert not f.duplicated([date_col, "asset_key"]).any(), fact
    for fact, date_col in [("fact_factor_daily", "date"), ("fact_factor_monthly", "month_end_date"),
                           ("fact_risk_free_daily", "date")]:
        f = read(fact)
        assert set(f[date_col]) <= dates and f[date_col].is_unique, fact
    for fact in ["fact_macro_daily_pit", "fact_macro_monthly_pit"]:
        f = read(fact)
        assert set(f["date"]) <= dates and set(f["macro_series_key"]) <= series, fact
        assert not f.duplicated(["date", "macro_series_key"]).any(), fact
    obs = read("fact_macro_observation")
    outside = obs[~obs["observation_date"].isin(dates)]
    # only the documented 2010-2011 base-period rows fall outside the date dimension
    assert outside["observation_date"].str[:4].isin(["2010", "2011"]).all()
    assert set(obs["macro_series_key"]) <= series


def test_dictionary_covers_all_core_tables(warehouse):
    path = wh.write_dictionary(warehouse)
    text = path.read_text(encoding="utf-8")
    for (t,) in warehouse.execute("SELECT table_name FROM duckdb_tables() WHERE schema_name = 'core'").fetchall():
        assert f"`core.{t}`" in text
