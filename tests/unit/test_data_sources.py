"""Unit tests for source parsers, corrections and snapshots (synthetic fixtures only)."""

import io
import json
import zipfile

import pandas as pd
import pytest

from quantfin.data import build, french, issuer, snapshot

FRENCH_SAMPLE = """This file was created by using the 202610 CRSP database.
The Tbill return is the simple daily rate.

,Mkt-RF,SMB,HML,RF
20260101,  0.10, -0.20,  0.30, 0.017
20260102, -99.99,  0.05, -0.10, 0.017

 Annual Factors: January-December
,Mkt-RF,SMB,HML,RF
2025,  10.0,  1.0, -2.0, 4.1
"""


def test_french_parser_reads_first_table_only():
    table, header = french.parse_first_table(FRENCH_SAMPLE)
    assert list(table.columns) == ["Mkt-RF", "SMB", "HML", "RF"]
    assert list(table.index) == ["20260101", "20260102"]  # annual section ignored
    assert table.loc["20260101", "SMB"] == -0.20
    assert "202610 CRSP" in header


def test_french_zip_roundtrip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("F-F_TEST.csv", FRENCH_SAMPLE)
    assert "Mkt-RF" in french.extract_csv_text(buf.getvalue())


def test_issuer_compact_parse_and_compare():
    ref = issuer.parse_compact("20240102:0.250000 20240402:0.260000 20240702:0.270000")
    ref.insert(0, "ticker", "AAA")
    vendor = pd.DataFrame({"ticker": "AAA", "ex_date": pd.to_datetime(["2024-01-02", "2024-04-02", "2024-10-01"]),
                           "dividend_per_share": [0.250, 0.2604, 0.300]})
    cmp = issuer.compare_with_vendor(vendor, ref).set_index("ex_date")["status"]
    assert cmp[pd.Timestamp("2024-01-02")] == "match"
    assert cmp[pd.Timestamp("2024-04-02")] == "match"          # within 3-decimal rounding
    assert cmp[pd.Timestamp("2024-07-02")] == "missing_in_vendor"
    assert cmp[pd.Timestamp("2024-10-01")] == "missing_in_issuer"


def test_dividend_correction_applied_and_guarded(monkeypatch):
    df = pd.DataFrame({"ticker": ["AAA", "AAA"], "date": pd.to_datetime(["2024-01-02", "2024-01-03"]),
                       "dividend": [0.0, 0.0]})
    corr = [{"id": "T-1", "source": "yahoo", "ticker": "AAA", "date": "2024-01-03",
             "field": "dividend", "vendor_value": 0.0, "corrected_value": 0.5}]
    monkeypatch.setattr(build, "load_corrections", lambda: corr)
    out = build.apply_dividend_corrections(df)
    assert out.loc[1, "dividend"] == 0.5 and out.loc[1, "dividend_vendor"] == 0.0
    assert out.loc[1, "dividend_source"] == "correction T-1"
    assert out.loc[0, "dividend_source"] == "yahoo"
    # if the vendor later fixes the value, the build must stop and ask for review
    df.loc[1, "dividend"] = 0.5
    with pytest.raises(ValueError, match="review whether the correction is still needed"):
        build.apply_dividend_corrections(df)


def test_fred_observation_parsing_keeps_missing_as_missing():
    raw = pd.DataFrame({"date": ["2024-01-01", "2024-01-02"], "value": ["4.10", "."],
                        "realtime_start": ["2024-02-13", "2024-02-13"]})
    obs = build._obs(raw)
    assert obs["value"].iloc[0] == 4.10 and pd.isna(obs["value"].iloc[1])


def test_fred_first_release_chunks_and_archive_start(monkeypatch):
    from quantfin.data import fred

    calls = []

    def fake_get(endpoint, params):
        calls.append(params)
        if params["realtime_start"] == "1776-07-04":
            raise RuntimeError("HTTP 400: There are 5169 vintage dates ... maximum number of vintage dates (2000)")
        if params["observation_start"].startswith("2010"):
            raise RuntimeError("HTTP 400: The series does not exist in ALFRED but may exist in FRED.")
        return {"observations": [{"date": params["observation_start"], "value": "1.0",
                                  "realtime_start": params["realtime_start"]}]}

    monkeypatch.setattr(fred, "_get", fake_get)
    monkeypatch.setattr(fred.time, "sleep", lambda s: None)
    chunks = dict(fred._first_release("XYZ", "2010-01-01"))
    assert chunks["_2010"]["observations"] == [] and chunks["_2010"]["no_vintages_in_window"]
    assert len(chunks["_2011"]["observations"]) == 1
    # no real-time window may end after FRED's "today"
    assert all(c["realtime_end"] <= pd.Timestamp.now().date().isoformat() for c in calls[1:])


def test_snapshot_manifest_and_integrity(tmp_path, monkeypatch):
    monkeypatch.setattr(snapshot, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(snapshot, "MANIFEST_DIR", tmp_path / "manifests")
    monkeypatch.setattr(snapshot, "PROJECT_ROOT", tmp_path)
    snap = snapshot.new_snapshot("unit")
    f = snap.path("a.csv")
    f.write_text("x\n1\n", encoding="utf-8")
    snap.register(f, rows=1)
    path = snap.finalize(request={"q": 1})
    manifest = json.loads(path.read_text(encoding="utf-8"))
    assert manifest["files"][0]["rows"] == 1 and len(manifest["files"][0]["sha256"]) == 64
    assert snapshot.verify_snapshot(manifest) == []
    f.write_text("x\n2\n", encoding="utf-8")  # tampering is detected
    assert snapshot.verify_snapshot(manifest) == ["hash mismatch: a.csv"]
