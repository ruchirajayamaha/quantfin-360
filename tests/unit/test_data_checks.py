"""Unit tests for the data-quality checks, on small synthetic frames.

The frames below are test fixtures built to trigger each rule; they are not market data.
"""

import numpy as np
import pandas as pd
import pytest

from quantfin.data import checks as C

SESSIONS = pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"])


def prices(**over):
    base = {
        "date": list(SESSIONS) * 2,
        "ticker": ["AAA"] * 4 + ["BBB"] * 4,
        "open": [10.0, 10.1, 10.2, 10.3] * 2, "high": [10.5, 10.6, 10.7, 10.8] * 2,
        "low": [9.5, 9.6, 9.7, 9.8] * 2, "close": [10.0, 10.2, 10.1, 10.4] * 2,
        "volume": [100, 110, 120, 130] * 2, "dividend": [0.0] * 8, "split_ratio": [0.0] * 8,
    }
    df = pd.DataFrame(base)
    df["adj_close"] = df["close"]
    for k, v in over.items():
        df[k] = v
    df["adj_factor"] = df["adj_close"] / df["close"]
    return df


def test_unique_key_detects_duplicates():
    df = prices()
    assert C.unique_key(df, ["date", "ticker"], "t").status == "PASS"
    dup = pd.concat([df, df.iloc[[0]]])
    r = C.unique_key(dup, ["date", "ticker"], "t")
    assert r.status == "FAIL" and r.metric == 1


def test_calendar_detects_missing_and_extra_sessions():
    df = prices()
    assert C.dates_match_sessions(df, SESSIONS, "t").status == "PASS"
    missing = df.drop(index=1)
    r = C.dates_match_sessions(missing, SESSIONS, "t")
    assert r.status == "FAIL" and "'missing': 1" in r.detail
    extra = pd.concat([df, df.iloc[[0]].assign(date=pd.Timestamp("2024-01-06"))])
    assert C.dates_match_sessions(extra, SESSIONS, "t").status == "FAIL"


def test_ohlc_violation_detected():
    df = prices()
    df.loc[2, "high"] = 9.0  # high below close
    assert C.ohlc_consistent(df, "t").status == "FAIL"


def test_adjustment_factor_rules():
    ok = prices()
    # a dividend on day 3 of AAA: earlier prices scaled down by (1 - D/close_prev)
    ok.loc[2, "dividend"] = 0.5
    ok.loc[[0, 1], "adj_close"] = ok.loc[[0, 1], "close"] * (1 - 0.5 / 10.2)
    ok["adj_factor"] = ok["adj_close"] / ok["close"]
    assert C.adjustment_factor_behaviour(ok, "t").status == "PASS"
    # the same step with no recorded dividend is unexplained
    bad = ok.copy()
    bad.loc[2, "dividend"] = 0.0
    assert C.adjustment_factor_behaviour(bad, "t").status == "FAIL"
    # rounding-size noise (2e-6) is tolerated
    noisy = prices()
    noisy.loc[1, "adj_close"] = noisy.loc[1, "close"] * (1 + 2e-6)
    noisy["adj_factor"] = noisy["adj_close"] / noisy["close"]
    noisy.loc[1, "adj_factor"] = 1.0  # keep <= 1 bound satisfied; test step size only
    assert C.adjustment_factor_behaviour(noisy, "t").status == "PASS"


def test_return_reconciliation_and_corrections():
    r = pd.DataFrame({"date": SESSIONS, "ticker": "AAA",
                      "total_return": [0.01, 0.02, -0.01, 0.003],
                      "total_return_vendor": [0.01, 0.02, -0.01, 0.003],
                      "is_corrected": [False] * 4})
    assert C.return_reconciliation(r, "t").status == "PASS"
    r.loc[2, "total_return_vendor"] = -0.012
    assert C.return_reconciliation(r, "t").status == "FAIL"
    r.loc[2, "is_corrected"] = True  # a documented correction explains the difference
    assert C.return_reconciliation(r, "t").status == "PASS"
    assert C.corrections_effective(r, "t").status == "INFO"


def test_stale_bar_requires_identical_full_bar():
    df = prices()
    df.loc[1, "close"] = df.loc[0, "close"]  # repeated close only: genuine
    assert C.stale_bars(df, "t").status == "PASS"
    for c in ["open", "high", "low", "close", "volume"]:
        df.loc[1, c] = df.loc[0, c]
    assert C.stale_bars(df, "t").status == "WARN"


def test_lineage_rowcount():
    assert C.lineage_rowcount(10, 10, "t", "x").status == "PASS"
    assert C.lineage_rowcount(10, 11, "t", "x").status == "FAIL"  # a row was fabricated


def test_no_lookahead():
    obs = pd.DataFrame({"series_id": ["X", "X"],
                        "observation_date": pd.to_datetime(["2024-01-01", "2024-02-01"]),
                        "period_end": pd.to_datetime(["2024-01-31", "2024-02-29"]),
                        "available_date": pd.to_datetime(["2024-02-13", "2024-03-12"])})
    assert C.no_lookahead(obs, "t").status == "PASS"
    obs.loc[1, "available_date"] = pd.Timestamp("2024-02-15")  # published before month end
    assert C.no_lookahead(obs, "t").status == "FAIL"
    # daily closing values may be available on their own date, but never before it
    daily = pd.DataFrame({"series_id": ["D", "D"], "frequency": ["D", "D"],
                          "observation_date": pd.to_datetime(["2024-01-02", "2024-01-03"]),
                          "period_end": pd.to_datetime(["2024-01-02", "2024-01-03"]),
                          "available_date": pd.to_datetime(["2024-01-02", "2024-01-04"])})
    assert C.no_lookahead(daily, "t").status == "PASS"
    daily.loc[0, "available_date"] = pd.Timestamp("2024-01-01")
    assert C.no_lookahead(daily, "t").status == "FAIL"


def test_availability_uses_genuine_release_else_typical_lag():
    from quantfin.data.build import assign_availability

    f = pd.DataFrame({"date": pd.to_datetime(["2024-01-01", "2024-02-01", "2024-03-01", "2018-01-01"]),
                      "first_release_date": pd.to_datetime(["2024-02-13", "2024-03-12", pd.NaT, "2019-02-11"])})
    out, typical = assign_availability(f, "M")
    assert typical == 12.5  # median of 13 and 12 days after month end
    assert list(out["availability_basis"]) == ["first_release", "first_release",
                                               "typical_lag_estimate", "typical_lag_estimate"]
    # missing release and the 2019 back-fill both get period end + ceil(12.5) days
    assert out.loc[2, "available_date"] == pd.Timestamp("2024-04-13")
    assert out.loc[3, "available_date"] == pd.Timestamp("2018-02-13")


def test_reference_crosscheck_tolerates_incomplete_reference_only():
    cmp = pd.DataFrame({"ticker": ["AAA"] * 3,
                        "ex_date": pd.to_datetime(["2024-01-02", "2024-04-02", "2024-07-02"]),
                        "status": ["match", "missing_in_issuer", "missing_in_vendor"],
                        "abs_difference": [0.0001, np.nan, np.nan],
                        "corrected": [False, False, True]})
    assert C.reference_crosscheck(cmp, "t", "s", "Ref", reference_complete=False).status == "PASS"
    assert C.reference_crosscheck(cmp, "t", "s", "Ref", reference_complete=True).status == "FAIL"
    cmp.loc[2, "corrected"] = False  # vendor gap not corrected
    assert C.reference_crosscheck(cmp, "t", "s", "Ref", reference_complete=False).status == "FAIL"


def test_coverage_reports_gap_days():
    r = C.coverage("2012-01-03", "2026-10-30", "2012-01-03", "2026-11-30", "t")
    assert r.status == "WARN" and r.metric == 31
