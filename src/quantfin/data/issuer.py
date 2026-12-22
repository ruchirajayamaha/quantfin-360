"""Issuer-published distribution histories, used as an independent reference for the
Yahoo dividend data.

Source: the public product pages of the fund issuer (iShares / BlackRock), whose
distribution table embeds the full history (ex-date, record date, payable date, total
distribution, income, capital gains, return of capital). The values were read from those
pages in a web browser on the capture date recorded in the
manifest; no automated crawler was used.

These records are reference data for validation and for documented corrections only.
They are not redistributed (BlackRock website terms apply).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from quantfin.data.snapshot import new_snapshot

ISHARES_PAGES = {
    "TLT": "https://www.ishares.com/us/products/239454/ishares-20-year-treasury-bond-etf",
    "IEF": "https://www.ishares.com/us/products/239456/ishares-710-year-treasury-bond-etf",
    "IWM": "https://www.ishares.com/us/products/239710/ishares-russell-2000-etf",
    "EFA": "https://www.ishares.com/us/products/239623/ishares-msci-eafe-etf",
    "EEM": "https://www.ishares.com/us/products/239637/ishares-msci-emerging-markets-etf",
}


def parse_compact(text: str) -> pd.DataFrame:
    """Parse 'YYYYMMDD:amount YYYYMMDD:amount ...' as captured from the issuer page."""
    rows = [tok.split(":") for tok in text.split()]
    df = pd.DataFrame(rows, columns=["ex_date", "total_distribution"])
    df["ex_date"] = pd.to_datetime(df["ex_date"], format="%Y%m%d")
    df["total_distribution"] = df["total_distribution"].astype(float)
    return df.sort_values("ex_date").reset_index(drop=True)


NASDAQ_PAGES = {
    # Nasdaq is QQQ's listing exchange; Invesco's site did not expose a distribution history.
    "QQQ": "https://www.nasdaq.com/market-activity/etf/qqq/dividend-history",
}

REFERENCE_SOURCES = {
    "issuer_ishares": {"pages": ISHARES_PAGES, "label": "iShares (issuer)", "complete": True},
    "reference_nasdaq": {"pages": NASDAQ_PAGES, "label": "Nasdaq (listing exchange)", "complete": False},
}


def register_capture(source: str, capture_dir: Path, captured_at_utc: str, notes: list[str]) -> str:
    """Store a captured distribution history as a raw snapshot with a manifest."""
    pages = REFERENCE_SOURCES[source]["pages"]
    snap = new_snapshot(source)
    for ticker, url in pages.items():
        df = parse_compact((capture_dir / f"{ticker}.txt").read_text(encoding="utf-8"))
        out = snap.path(f"{ticker}_distributions.csv")
        df.assign(ex_date=df["ex_date"].dt.strftime("%Y-%m-%d")).to_csv(out, index=False)
        snap.register(out, ticker=ticker, url=url, rows=len(df),
                      first_date=df["ex_date"].min().date().isoformat(),
                      last_date=df["ex_date"].max().date().isoformat())
    snap.finalize(request={"method": "read from public web pages in a browser", "pages": pages,
                           "window": "ex-dates 2011-12-01..2026-11-30", "captured_at_utc": captured_at_utc},
                  notes=notes, packages=["pandas"])
    return snap.snapshot_id


def register_ishares_capture(capture_dir: Path, captured_at_utc: str) -> str:
    """Store captured issuer tables as a raw snapshot with a manifest."""
    snap = new_snapshot("issuer_ishares")
    for ticker, url in ISHARES_PAGES.items():
        df = parse_compact((capture_dir / f"{ticker}.txt").read_text(encoding="utf-8"))
        out = snap.path(f"{ticker}_distributions.csv")
        df.assign(ex_date=df["ex_date"].dt.strftime("%Y-%m-%d")).to_csv(out, index=False)
        snap.register(out, ticker=ticker, url=url, rows=len(df),
                      first_date=df["ex_date"].min().date().isoformat(),
                      last_date=df["ex_date"].max().date().isoformat())
    snap.finalize(
        request={"method": "read from issuer product pages in a browser (embedded distribution table)",
                 "pages": ISHARES_PAGES, "window": "ex-dates 2011-12-01..2026-11-30",
                 "captured_at_utc": captured_at_utc},
        notes=["Columns kept: ex-date and total distribution. In this window every distribution "
               "was ordinary income (no capital gains, no return of capital).",
               "Reference data for validation/corrections; not redistributed."],
        packages=["pandas"])
    return snap.snapshot_id


def read_raw(manifest: dict, project_root) -> pd.DataFrame:
    root = project_root / manifest["raw_dir"]
    frames = []
    for f in manifest["files"]:
        df = pd.read_csv(root / f["path"], parse_dates=["ex_date"])
        df.insert(0, "ticker", f["ticker"])
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def compare_with_vendor(vendor: pd.DataFrame, issuer: pd.DataFrame, tol: float = 6e-4) -> pd.DataFrame:
    """Outer-join vendor (ticker, ex_date, dividend_per_share) with issuer records.

    status: match | amount_mismatch | missing_in_vendor | missing_in_issuer
    Yahoo reports most amounts rounded to 3 decimals, so tol = 0.0006 per share.
    """
    tickers = issuer["ticker"].unique()
    v = vendor[vendor["ticker"].isin(tickers)][["ticker", "ex_date", "dividend_per_share"]]
    m = v.merge(issuer, on=["ticker", "ex_date"], how="outer", indicator=True)
    diff = (m["dividend_per_share"] - m["total_distribution"]).abs()
    m["abs_difference"] = diff
    m["status"] = "match"
    m.loc[m["_merge"] == "right_only", "status"] = "missing_in_vendor"
    m.loc[m["_merge"] == "left_only", "status"] = "missing_in_issuer"
    m.loc[(m["_merge"] == "both") & (diff > tol), "status"] = "amount_mismatch"
    return m.drop(columns="_merge").sort_values(["ticker", "ex_date"]).reset_index(drop=True)
