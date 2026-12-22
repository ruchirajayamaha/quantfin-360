"""Build clean, analysis-ready datasets from raw snapshots.

Principles
- Source values are never altered; derived columns are computed explicitly.
- No forward-filling, interpolation or back-filling. A missing observation stays missing
  (or absent) and is reported by the validation step.
- Every row is traceable to a raw snapshot (snapshot ids are written to build_info.json).
- Macro data carry an ``available_date``: the first date the value was public. Analyses
  must only use a value on or after its available_date (no look-ahead).

Outputs
  data/staging/*.parquet   analysis datasets (Python / DuckDB)
  data/curated/*.csv       Power BI-ready tables (dim_ / fact_ naming)
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone

import exchange_calendars as xcals
import numpy as np
import pandas as pd
import yaml

from quantfin.config import load_config
from quantfin.data import french, fred, yahoo
from quantfin.data.snapshot import load_manifest, verify_snapshot
from quantfin.paths import CONFIG_DIR, CURATED_DIR, PROJECT_ROOT, STAGING_DIR

FACTOR_RENAME = {"Mkt-RF": "mkt_rf", "SMB": "smb", "HML": "hml", "RMW": "rmw",
                 "CMA": "cma", "RF": "rf", "Mom": "mom"}


# --------------------------------------------------------------------------- helpers
def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=PROJECT_ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def pinned_snapshots() -> dict[str, str | None]:
    return load_config().raw.get("data_snapshots", {}) or {}


class SnapshotUnavailable(RuntimeError):
    pass


def get_manifest(source: str) -> dict:
    m = load_manifest(source, pinned_snapshots().get(source))
    problems = verify_snapshot(m)
    if problems and all(p.startswith("missing:") for p in problems):
        raise SnapshotUnavailable(
            f"Raw files of snapshot {source}/{m['snapshot_id']} are not on this machine (data/raw is "
            f"git-ignored). Either copy data/raw from the original machine, or run "
            f"'run_stage02.py download --sources {source}' and set data_snapshots.{source} in "
            f"config/project.yaml to the new snapshot id (or to null for the latest).")
    if problems:
        raise RuntimeError(f"Raw snapshot {source}/{m['snapshot_id']} failed integrity check: {problems}")
    return m


def trading_sessions(start: str, end: str) -> pd.DatetimeIndex:
    return xcals.get_calendar("XNYS").sessions_in_range(start, end).tz_localize(None)


# --------------------------------------------------------------------------- corrections
def load_corrections() -> list[dict]:
    path = CONFIG_DIR / "data_corrections.yaml"
    if not path.is_file():
        return []
    with open(path, encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get("corrections", []) or []


def apply_dividend_corrections(df: pd.DataFrame) -> pd.DataFrame:
    """Apply documented, evidence-backed dividend corrections (config/data_corrections.yaml).

    Keeps the vendor value in `dividend_vendor` and marks the row in `dividend_source`.
    Fails loudly if a correction no longer matches the vendor data (e.g. Yahoo fixed it).
    """
    df = df.copy()
    df["dividend_vendor"] = df["dividend"]
    df["dividend_source"] = "yahoo"
    for c in load_corrections():
        if c["source"] != "yahoo" or c["field"] != "dividend":
            continue
        mask = (df["ticker"] == c["ticker"]) & (df["date"] == pd.Timestamp(c["date"]))
        if mask.sum() != 1:
            raise ValueError(f"Correction {c['id']}: no unique price row for {c['ticker']} {c['date']}")
        current = float(df.loc[mask, "dividend"].iloc[0])
        if abs(current - float(c["vendor_value"])) > 1e-9:
            raise ValueError(f"Correction {c['id']}: vendor value is now {current}, expected "
                             f"{c['vendor_value']} - review whether the correction is still needed")
        df.loc[mask, "dividend"] = float(c["corrected_value"])
        df.loc[mask, "dividend_source"] = f"correction {c['id']}"
    return df


# --------------------------------------------------------------------------- prices
def build_prices(manifest: dict, start: str, end: str) -> dict[str, pd.DataFrame]:
    raw = yahoo.read_raw(manifest, PROJECT_ROOT)
    df = pd.DataFrame({
        "date": pd.to_datetime(raw["Datetime"].str[:10]),
        "ticker": raw["ticker"],
        "open": raw["Open"], "high": raw["High"], "low": raw["Low"],
        "close": raw["Close"], "adj_close": raw["Adj Close"],
        "volume": raw["Volume"].astype("int64"),
        "dividend": raw["Dividends"].astype(float),
        "split_ratio": raw["Stock Splits"].astype(float),
        "capital_gain": raw.get("Capital Gains", pd.Series(0.0, index=raw.index)).astype(float),
    }).sort_values(["ticker", "date"]).reset_index(drop=True)
    df["adj_factor"] = df["adj_close"] / df["close"]
    df = apply_dividend_corrections(df)

    g = df.groupby("ticker", sort=False)
    prev_close = g["close"].shift(1)
    prev_adj = g["adj_close"].shift(1)
    returns = pd.DataFrame({
        "date": df["date"], "ticker": df["ticker"],
        "price_return": df["close"] / prev_close - 1.0,
        # Primary total return: raw close + (corrected) cash dividend, using Yahoo's
        # CRSP-style multiplicative convention: prior prices are scaled by
        # (1 - D / close_{t-1}), so r_t = close_t / (close_{t-1} - D_t) - 1.
        "total_return": df["close"] / (prev_close - df["dividend"]) - 1.0,
        # Vendor reference: Yahoo's dividend-adjusted close. Must agree with total_return
        # except on documented corrections (checked in validation).
        "total_return_vendor": df["adj_close"] / prev_adj - 1.0,
        "is_corrected": df["dividend_source"].ne("yahoo"),
    })

    in_window = (df["date"] >= start) & (df["date"] <= end)
    prices = df[in_window].reset_index(drop=True)
    # first return in the window uses the prior (2011-12-30) close as base
    returns = returns[(returns["date"] >= start) & (returns["date"] <= end)].reset_index(drop=True)

    dividends = prices.loc[prices["dividend"] > 0, ["ticker", "date", "dividend", "dividend_source"]].rename(
        columns={"date": "ex_date", "dividend": "dividend_per_share"})
    prior = df.assign(prev_close=prev_close).set_index(["ticker", "date"])["prev_close"]
    dividends["prior_close"] = prior.loc[list(zip(dividends["ticker"], dividends["ex_date"]))].to_numpy()
    dividends["dividend_yield_on_ex"] = dividends["dividend_per_share"] / dividends["prior_close"]

    # monthly returns: last trading day of each month, compounded from daily returns
    r = returns.assign(ym=returns["date"].dt.to_period("M"))
    monthly = (r.groupby(["ticker", "ym"])
                 .agg(month_end_date=("date", "max"), trading_days=("date", "size"),
                      price_return=("price_return", lambda x: float(np.prod(1 + x) - 1)),
                      total_return=("total_return", lambda x: float(np.prod(1 + x) - 1)))
                 .reset_index())
    monthly["year_month"] = monthly["ym"].astype(str)
    monthly = monthly.drop(columns="ym")[["ticker", "year_month", "month_end_date",
                                          "trading_days", "price_return", "total_return"]]
    return {"prices_daily": prices, "returns_daily": returns,
            "returns_monthly": monthly, "dividends": dividends.reset_index(drop=True)}


# --------------------------------------------------------------------------- factors
def build_factors(manifest: dict, start: str) -> dict[str, pd.DataFrame]:
    tables = french.read_raw(manifest, PROJECT_ROOT)
    out = {}
    for freq in ("daily", "monthly"):
        ff5 = tables[f"ff5_{freq}"][0].rename(columns=FACTOR_RENAME)
        ff3 = tables[f"ff3_{freq}"][0].rename(columns=FACTOR_RENAME)
        mom = tables[f"mom_{freq}"][0].rename(columns=lambda c: "mom" if c.strip().lower().startswith("mom") else c)
        wide = ff5.join(ff3[["smb", "hml"]].add_suffix("_ff3"), how="left").join(mom[["mom"]], how="left")
        wide = wide.replace(list(french.MISSING_CODES), np.nan) / 100.0  # percent -> decimal
        if freq == "daily":
            wide.index = pd.to_datetime(wide.index, format="%Y%m%d")
            wide = wide[wide.index >= start]
            wide.index.name = "date"
        else:
            idx = pd.PeriodIndex(wide.index, freq="M")
            wide.index = idx
            wide = wide[wide.index >= pd.Period(start[:7], "M")]
            wide.index.name = "year_month"
        wide = wide.reset_index()
        if freq == "monthly":
            wide["month_end_date"] = wide["year_month"].dt.to_timestamp(how="end").dt.normalize()
            wide["year_month"] = wide["year_month"].astype(str)
        cols = ["mkt_rf", "smb", "hml", "rmw", "cma", "mom", "rf", "smb_ff3", "hml_ff3"]
        key = ["date"] if freq == "daily" else ["year_month", "month_end_date"]
        out[f"factors_{freq}"] = wide[key + cols]
    return out


# --------------------------------------------------------------------------- macro
def _obs(df: pd.DataFrame | None) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=["date", "value", "realtime_start"])
    out = pd.DataFrame({
        "date": pd.to_datetime(df["date"]),
        "value": pd.to_numeric(df["value"].replace(".", np.nan), errors="coerce"),
        "realtime_start": pd.to_datetime(df["realtime_start"]),
    })
    return out


MAX_PLAUSIBLE_LAG_DAYS = {"D": 31, "W": 45, "M": 92, "Q": 150}


def period_end(dates: pd.Series, freq: str) -> pd.Series:
    """End of the period an observation describes. FRED dates monthly/quarterly data at the
    period start; weekly data at the week-ending date; daily data at the day itself."""
    if freq == "M":
        return dates + pd.offsets.MonthEnd(0)
    if freq == "Q":
        return dates + pd.offsets.QuarterEnd(0)
    return dates


def assign_availability(frame: pd.DataFrame, freq: str) -> tuple[pd.DataFrame, float | None]:
    """Set available_date from the first-release date where it is a genuine release.

    A first release more than MAX_PLAUSIBLE_LAG_DAYS after the period end means the value
    was back-filled later (series introduced or rebased after the fact), and a missing first
    release means ALFRED has no vintage for it. Those rows get period end + the series'
    median observed publication lag, flagged 'typical_lag_estimate'.
    """
    f = frame.copy()
    f["period_end"] = period_end(f["date"], freq)
    lag = (f["first_release_date"] - f["period_end"]).dt.days
    genuine = f["first_release_date"].notna() & lag.between(0, MAX_PLAUSIBLE_LAG_DAYS.get(freq, 92))
    typical = float(lag[genuine].median()) if genuine.any() else None
    f["availability_basis"] = np.where(genuine, "first_release", "typical_lag_estimate")
    f["available_date"] = f["first_release_date"].where(genuine)
    if typical is not None:
        est = f["period_end"] + pd.to_timedelta(int(np.ceil(typical)), unit="D")
        f.loc[~genuine, "available_date"] = est[~genuine]
    else:
        f.loc[~genuine, "availability_basis"] = "unknown"
    return f, typical


def build_macro(manifest: dict, catalogue: dict, end: str) -> dict[str, pd.DataFrame]:
    """Macro observations from observation_start (2010, base for YoY changes) to the project
    end date. Observations dated after `end` are outside the window and dropped; values
    observed inside the window but published later keep their (later) available_date."""
    raw = fred.read_raw(manifest, PROJECT_ROOT)
    series_rows, obs_frames = [], []
    for s in catalogue["series"]:
        sid = s["id"]
        entry = raw[sid]
        meta = entry["meta"]
        latest = _obs(entry["latest"]).rename(columns={"value": "value"})
        n_reported_missing = int(latest["value"].isna().sum())
        latest = latest.dropna(subset=["value"])  # '.' = no observation (e.g. market holiday)

        freq = meta.get("frequency_short")
        frame = latest[["date", "value"]].copy()
        typical_lag = None
        if s.get("vintage"):
            first = _obs(entry["first_release"]).dropna(subset=["value"])
            first = (first.rename(columns={"value": "first_release_value",
                                           "realtime_start": "first_release_date"})
                          .sort_values("first_release_date").drop_duplicates("date"))
            frame = frame.merge(first[["date", "first_release_value", "first_release_date"]],
                                on="date", how="left")
            frame, typical_lag = assign_availability(frame, freq)
            availability = "first_release_date (else period end + typical lag)"
        else:
            frame["first_release_value"] = np.nan
            frame["first_release_date"] = pd.NaT
            frame["period_end"] = period_end(frame["date"], freq)
            frame["available_date"] = pd.NaT
            frame["availability_basis"] = "ex_post_label" if s.get("ex_post") else "unknown"
            availability = "ex_post_label" if s.get("ex_post") else "unknown"
        frame.insert(0, "series_id", sid)
        obs_frames.append(frame)

        series_rows.append({
            "series_id": sid, "title": meta.get("title"), "group": s["group"],
            "frequency": meta.get("frequency"), "frequency_short": meta.get("frequency_short"),
            "units": meta.get("units"), "seasonal_adjustment": meta.get("seasonal_adjustment_short"),
            "fred_last_updated": meta.get("last_updated"),
            "observation_start_fred": meta.get("observation_start"),
            "observation_end_fred": meta.get("observation_end"),
            "availability_rule": availability,
            "typical_publication_lag_days": typical_lag,
            "is_ex_post": bool(s.get("ex_post", False)),
            "uses_vintage": bool(s.get("vintage", False)),
            "missing_values_reported": n_reported_missing,
            "why_included": s["why"], "notes": (meta.get("notes") or "")[:2000],
            "source_url": f"https://fred.stlouisfed.org/series/{sid}",
        })
    obs = pd.concat(obs_frames, ignore_index=True)
    obs = obs.rename(columns={"date": "observation_date", "value": "value_latest"})
    obs = obs[obs["observation_date"] <= end].reset_index(drop=True)
    obs = obs[["series_id", "observation_date", "period_end", "value_latest", "first_release_value",
               "first_release_date", "available_date", "availability_basis"]]
    return {"macro_series": pd.DataFrame(series_rows), "macro_observations": obs}


# --------------------------------------------------------------------------- dimensions
def build_dim_date(start: str, reporting_start: str, end: str) -> pd.DataFrame:
    days = pd.date_range(start, end, freq="D")
    sessions = trading_sessions(start, end)
    d = pd.DataFrame({"date": days})
    d["year"] = d["date"].dt.year
    d["quarter"] = d["date"].dt.quarter
    d["month"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["year_month"] = d["date"].dt.strftime("%Y-%m")
    d["iso_week"] = d["date"].dt.isocalendar().week.astype(int)
    d["day_of_week"] = d["date"].dt.dayofweek + 1
    d["day_name"] = d["date"].dt.strftime("%a")
    d["is_trading_day"] = d["date"].isin(sessions)
    last_session = pd.Series(sessions).groupby(sessions.to_period("M")).max()
    d["is_month_end_trading_day"] = d["date"].isin(last_session.to_numpy())
    d["is_reporting_period"] = d["date"] >= reporting_start
    d["period_label"] = np.where(d["is_reporting_period"], "Reporting", "Estimation warm-up")
    return d


def build_dim_asset(manifest: dict) -> pd.DataFrame:
    cfg = load_config()
    root = PROJECT_ROOT / manifest["raw_dir"]
    rows = []
    for i, a in enumerate(cfg.assets, start=1):
        meta = json.loads((root / "metadata" / f"{a.ticker}.json").read_text(encoding="utf-8"))
        rows.append({"asset_key": i, "ticker": a.ticker, "name": a.name,
                     "asset_class": a.asset_class, "sub_class": a.sub_class,
                     "is_benchmark": a.ticker == cfg.benchmark,
                     "exchange": meta.get("fullExchangeName"), "currency": meta.get("currency"),
                     "first_trade_date": str(meta.get("firstTradeDate", ""))[:10]})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- orchestration
CURATED_NAMES = {
    "dim_date": "dim_date", "dim_asset": "dim_asset",
    "prices_daily": "fact_price_daily", "returns_daily": "fact_return_daily",
    "returns_monthly": "fact_return_monthly", "dividends": "fact_dividend",
    "factors_daily": "fact_factor_daily", "factors_monthly": "fact_factor_monthly",
    "macro_series": "dim_macro_series", "macro_observations": "fact_macro_observation",
}


def build_all() -> dict[str, pd.DataFrame]:
    cfg = load_config()
    with open(CONFIG_DIR / "datasets.yaml", encoding="utf-8") as fh:
        catalogue = yaml.safe_load(fh)
    start, rep, end = cfg.data_start.isoformat(), cfg.reporting_start.isoformat(), cfg.end.isoformat()

    snapshots, tables = {}, {}
    m = get_manifest("yahoo")
    snapshots["yahoo"] = m["snapshot_id"]
    tables.update(build_prices(m, start, end))
    tables["dim_asset"] = build_dim_asset(m)

    m = get_manifest("ken_french")
    snapshots["ken_french"] = m["snapshot_id"]
    tables.update(build_factors(m, start))

    try:
        m = get_manifest("fred")
    except (FileNotFoundError, SnapshotUnavailable) as exc:
        print(f"  fred: macro tables skipped ({type(exc).__name__})")
    else:
        snapshots["fred"] = m["snapshot_id"]
        tables.update(build_macro(m, catalogue["fred"], end))

    tables["dim_date"] = build_dim_date(start, rep, end)

    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    CURATED_DIR.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_parquet(STAGING_DIR / f"{name}.parquet", index=False)
        out = df.copy()
        for c in out.columns:
            if pd.api.types.is_datetime64_any_dtype(out[c]):
                out[c] = out[c].dt.strftime("%Y-%m-%d")
        out.to_csv(CURATED_DIR / f"{CURATED_NAMES[name]}.csv", index=False,
                   float_format="%.10g", encoding="utf-8", lineterminator="\n")
        print(f"  {name:20s} {len(df):>7,} rows -> {CURATED_NAMES[name]}.csv")

    info = {"built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "git_commit": _git_commit(), "snapshots": snapshots,
            "date_window": {"data_start": start, "reporting_start": rep, "end": end},
            "tables": {k: len(v) for k, v in tables.items()}}
    (STAGING_DIR / "build_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    (CURATED_DIR / "build_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return tables
