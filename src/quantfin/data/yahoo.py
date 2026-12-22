"""Yahoo Finance daily prices, dividends and splits via yfinance (unofficial API).

Raw files are saved exactly as returned (no repair, no adjustment), one CSV per ticker,
plus the instrument metadata Yahoo reports (exchange, timezone, first trade date).
"""

from __future__ import annotations

import json
import time

import pandas as pd

from quantfin.data.snapshot import Snapshot, new_snapshot

EXPECTED_COLUMNS = ["Open", "High", "Low", "Close", "Adj Close", "Volume", "Dividends", "Stock Splits"]


def _fetch(ticker: str, start: str, end_exclusive: str, retries: int = 3) -> tuple[pd.DataFrame, dict]:
    import yfinance as yf

    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            t = yf.Ticker(ticker)
            df = t.history(start=start, end=end_exclusive, interval="1d",
                           auto_adjust=False, actions=True, repair=False, raise_errors=True)
            meta = t.history_metadata or {}
            if df.empty:
                raise ValueError(f"empty response for {ticker}")
            return df, meta
        except Exception as exc:  # network errors, rate limits, empty payloads
            last_exc = exc
            time.sleep(5 * attempt)
    raise RuntimeError(f"Yahoo download failed for {ticker} after {retries} attempts: {last_exc}")


def download(tickers: list[str], cfg: dict) -> Snapshot:
    snap = new_snapshot("yahoo")
    for i, ticker in enumerate(tickers):
        if i:
            time.sleep(cfg.get("pause_seconds", 1.0))
        df, meta = _fetch(ticker, cfg["download_start"], cfg["download_end_exclusive"])
        missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
        if missing:
            raise ValueError(f"{ticker}: Yahoo response lacks columns {missing}")

        out = snap.path("prices", f"{ticker}.csv")
        df.index.name = "Datetime"
        df.to_csv(out, float_format="%.10g")
        snap.register(out, ticker=ticker, rows=len(df),
                      first_date=df.index.min().date().isoformat(),
                      last_date=df.index.max().date().isoformat(),
                      columns=list(df.columns))

        keep = {k: meta.get(k) for k in (
            "currency", "symbol", "exchangeName", "fullExchangeName", "instrumentType",
            "firstTradeDate", "exchangeTimezoneName", "dataGranularity")}
        if isinstance(keep.get("firstTradeDate"), (int, float)):
            keep["firstTradeDate_utc"] = pd.Timestamp(keep["firstTradeDate"], unit="s", tz="UTC").isoformat()
        mpath = snap.path("metadata", f"{ticker}.json")
        mpath.write_text(json.dumps(keep, indent=2, default=str), encoding="utf-8")
        snap.register(mpath, ticker=ticker)
        print(f"  yahoo {ticker}: {len(df)} rows {df.index.min().date()} -> {df.index.max().date()}")

    snap.finalize(
        request={"tickers": tickers, "start": cfg["download_start"],
                 "end_exclusive": cfg["download_end_exclusive"], "interval": "1d",
                 "auto_adjust": False, "actions": True, "repair": False},
        notes=["Unofficial Yahoo Finance endpoint via yfinance; personal-use terms; not redistributed.",
               "'Close' is split-adjusted; 'Adj Close' is split- and dividend-adjusted by Yahoo."],
        packages=["yfinance", "pandas", "requests", "curl_cffi"],
    )
    return snap


def read_raw(manifest: dict, project_root) -> pd.DataFrame:
    """Load all raw ticker CSVs of a snapshot into one long frame (no transformation)."""
    root = project_root / manifest["raw_dir"]
    frames = []
    for f in manifest["files"]:
        if f["path"].startswith("prices/"):
            df = pd.read_csv(root / f["path"])
            df.insert(0, "ticker", f["ticker"])
            frames.append(df)
    return pd.concat(frames, ignore_index=True)
