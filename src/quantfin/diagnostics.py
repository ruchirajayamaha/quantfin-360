"""Toolchain and data-source connectivity checks.

These checks never write market data to disk: they only confirm that each source is
reachable and returns a well-formed response.
"""

from __future__ import annotations

import os
import platform
import sys
from dataclasses import dataclass
from importlib import metadata

import requests

USER_AGENT = "quantfin360-environment-check/0.1"
KEN_FRENCH_FACTORS_URL = (
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
    "F-F_Research_Data_Factors_daily_CSV.zip"
)
FRED_SERIES_URL = "https://api.stlouisfed.org/fred/series"

CORE_PACKAGES = [
    "pandas", "numpy", "scipy", "statsmodels", "scikit-learn",
    "yfinance", "duckdb", "pyarrow", "pyyaml", "requests",
]


@dataclass
class CheckResult:
    name: str
    status: str  # PASS | FAIL | SKIP
    detail: str

    def __str__(self) -> str:
        return f"[{self.status:4s}] {self.name}: {self.detail}"


def check_python() -> CheckResult:
    v = sys.version_info
    ok = (v.major, v.minor) >= (3, 11)
    return CheckResult("python", "PASS" if ok else "FAIL",
                       f"{platform.python_version()} at {sys.executable}")


def check_packages() -> CheckResult:
    found, missing = [], []
    for pkg in CORE_PACKAGES:
        try:
            found.append(f"{pkg}=={metadata.version(pkg)}")
        except metadata.PackageNotFoundError:
            missing.append(pkg)
    if missing:
        return CheckResult("packages", "FAIL", f"missing: {', '.join(missing)}")
    return CheckResult("packages", "PASS", ", ".join(found))


def check_duckdb() -> CheckResult:
    import duckdb
    import pandas as pd

    df = pd.DataFrame({"ticker": ["A", "B", "C"], "ret": [0.01, -0.02, 0.03]})
    con = duckdb.connect(":memory:")
    try:
        n, total = con.execute("SELECT count(*), round(sum(ret), 6) FROM df").fetchone()
    finally:
        con.close()
    ok = n == 3 and abs(total - 0.02) < 1e-12
    return CheckResult("duckdb", "PASS" if ok else "FAIL",
                       f"duckdb {duckdb.__version__}: in-memory query over pandas returned n={n}, sum={total}")


def check_yahoo(ticker: str = "SPY") -> CheckResult:
    """Fetch a few recent daily bars in memory only (nothing is saved)."""
    try:
        import yfinance as yf

        df = yf.Ticker(ticker).history(period="5d", interval="1d", auto_adjust=False)
    except Exception as exc:  # network / API errors
        return CheckResult("yahoo_finance", "FAIL", f"{type(exc).__name__}: {exc}")
    needed = {"Open", "High", "Low", "Close", "Adj Close", "Volume"}
    if df.empty or not needed.issubset(df.columns):
        return CheckResult("yahoo_finance", "FAIL",
                           f"unexpected response: rows={len(df)}, columns={list(df.columns)}")
    last = df.index.max().date().isoformat()
    return CheckResult("yahoo_finance", "PASS",
                       f"{ticker}: {len(df)} daily bars received, latest {last} (not saved)")


def check_ken_french() -> CheckResult:
    try:
        r = requests.head(KEN_FRENCH_FACTORS_URL, timeout=30, allow_redirects=True,
                          headers={"User-Agent": USER_AGENT})
    except requests.RequestException as exc:
        return CheckResult("ken_french", "FAIL", f"{type(exc).__name__}: {exc}")
    ok = r.status_code == 200
    return CheckResult("ken_french", "PASS" if ok else "FAIL",
                       f"HTTP {r.status_code}, content-type={r.headers.get('Content-Type')}")


def check_fred(series_id: str = "DGS10") -> CheckResult:
    key = os.environ.get("FRED_API_KEY")
    if not key:
        return CheckResult("fred_api", "SKIP",
                           "FRED_API_KEY not set (free key needed before Stage 02)")
    try:
        r = requests.get(FRED_SERIES_URL, timeout=30, headers={"User-Agent": USER_AGENT},
                         params={"series_id": series_id, "api_key": key, "file_type": "json"})
    except requests.RequestException as exc:
        return CheckResult("fred_api", "FAIL", f"{type(exc).__name__}: {exc}")
    if r.status_code != 200:
        # Never echo the URL: it contains the API key.
        return CheckResult("fred_api", "FAIL", f"HTTP {r.status_code}")
    title = r.json().get("seriess", [{}])[0].get("title", "?")
    return CheckResult("fred_api", "PASS", f"{series_id}: '{title}' metadata received")


def run_all(include_network: bool = True) -> list[CheckResult]:
    results = [check_python(), check_packages(), check_duckdb()]
    if include_network:
        results += [check_yahoo(), check_ken_french(), check_fred()]
    return results
