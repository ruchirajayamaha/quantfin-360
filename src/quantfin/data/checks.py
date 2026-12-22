"""Reusable data-quality check functions.

Each function takes plain DataFrames and returns a CheckResult, so the same logic is
unit-tested on small synthetic frames and run on the real datasets.

Status levels: PASS | WARN (needs review, not an error) | FAIL (blocks the stage) | INFO.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd


@dataclass
class CheckResult:
    dataset: str
    check_id: str
    description: str
    status: str
    metric: float | int | None = None
    detail: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def _result(dataset, check_id, description, ok, metric=None, detail="", fail_status="FAIL"):
    return CheckResult(dataset, check_id, description, "PASS" if ok else fail_status, metric, detail)


def unique_key(df: pd.DataFrame, keys: list[str], dataset: str) -> CheckResult:
    dups = int(df.duplicated(keys).sum())
    return _result(dataset, "unique_key", f"No duplicate rows on {keys}", dups == 0, dups,
                   "" if dups == 0 else f"{dups} duplicate key rows")


def no_nulls(df: pd.DataFrame, cols: list[str], dataset: str) -> CheckResult:
    n = df[cols].isna().sum()
    bad = n[n > 0]
    return _result(dataset, "no_nulls", f"No missing values in {cols}", bad.empty, int(bad.sum()),
                   "" if bad.empty else bad.to_dict().__repr__())


def dates_match_sessions(df: pd.DataFrame, sessions: pd.DatetimeIndex, dataset: str,
                         group: str | None = "ticker", date_col: str = "date") -> CheckResult:
    """Every group must have exactly the expected trading sessions: none missing, none extra."""
    expected = set(pd.DatetimeIndex(sessions))
    problems = {}
    groups = df.groupby(group) if group else [("all", df)]
    for key, g in groups:
        have = set(pd.DatetimeIndex(g[date_col]))
        missing, extra = expected - have, have - expected
        if missing or extra:
            problems[key] = {"missing": len(missing), "extra": len(extra),
                             "first_missing": str(min(missing).date()) if missing else None,
                             "first_extra": str(min(extra).date()) if extra else None}
    return _result(dataset, "calendar_complete",
                   f"Dates equal the {len(expected)} expected exchange sessions (no gaps, no extras)",
                   not problems, sum(p["missing"] + p["extra"] for p in problems.values()),
                   "" if not problems else repr(problems))


def ohlc_consistent(df: pd.DataFrame, dataset: str, tol: float = 1e-6) -> CheckResult:
    bad = ((df[["open", "high", "low", "close"]] <= 0).any(axis=1)
           | (df["high"] < df[["open", "close"]].max(axis=1) * (1 - tol))
           | (df["low"] > df[["open", "close"]].min(axis=1) * (1 + tol)))
    n = int(bad.sum())
    detail = "" if n == 0 else df.loc[bad, ["date", "ticker"]].head(10).astype(str).to_dict("records").__repr__()
    return _result(dataset, "ohlc_consistent", "Prices positive and low <= open/close <= high", n == 0, n, detail)


def positive_volume(df: pd.DataFrame, dataset: str) -> CheckResult:
    n = int((df["volume"] <= 0).sum())
    return _result(dataset, "positive_volume", "Volume > 0 on every session", n == 0, n,
                   fail_status="WARN")


def adjustment_factor_behaviour(df: pd.DataFrame, dataset: str, rel_tol: float = 1e-5) -> CheckResult:
    """adj_close/close must be <= 1, constant between ex-dates and step UP only on ex-dates.

    rel_tol = 1e-5: vendor rounding moves the ratio by < 2e-6, while the smallest real
    distribution in the data moves it by 3.2e-4, so the threshold separates both by > 30x.
    """
    d = df.sort_values(["ticker", "date"])
    f = d["adj_factor"]
    nxt = d.groupby("ticker")["adj_factor"].shift(-1)
    nxt_div = d.groupby("ticker")["dividend"].shift(-1).fillna(0)
    nxt_split = d.groupby("ticker")["split_ratio"].shift(-1).fillna(0)
    rel = (nxt / f - 1).abs()
    changes = rel > rel_tol
    unexplained = changes & (nxt_div == 0) & (nxt_split == 0)
    above_one = f > 1 + rel_tol
    n = int(unexplained.sum() + above_one.sum())
    detail = ""
    if n:
        rows = d.loc[unexplained | above_one, ["ticker", "date"]].head(10).astype(str).to_dict("records")
        detail = repr(rows)
    return _result(dataset, "adj_factor_steps_only_on_events",
                   "Adjustment factor <= 1 and changes only on dividend/split dates", n == 0, n, detail)


def return_reconciliation(returns: pd.DataFrame, dataset: str, tol: float = 1e-5) -> CheckResult:
    """Close+dividend total return must equal the vendor adjusted-close return on every
    row that carries no documented correction."""
    plain = returns[~returns["is_corrected"]]
    diff = (plain["total_return"] - plain["total_return_vendor"]).abs()
    worst = float(diff.max())
    n = int((diff > tol).sum())
    detail = f"max abs difference {worst:.2e} over {len(plain):,} uncorrected rows"
    if n:
        detail += "; " + repr(plain.loc[diff > tol, ["ticker", "date"]].head(10).astype(str).to_dict("records"))
    return _result(dataset, "total_return_reconciles",
                   f"Close+dividend return equals vendor adjusted-close return (tol {tol:g})",
                   n == 0, worst, detail)


def corrections_effective(returns: pd.DataFrame, dataset: str) -> CheckResult:
    fixed = returns[returns["is_corrected"]]
    diffs = (fixed["total_return"] - fixed["total_return_vendor"])
    detail = "; ".join(f"{r.ticker} {r.date.date()}: {d:+.4%} vs vendor" for r, d in zip(fixed.itertuples(), diffs))
    ok = bool((diffs.abs() > 1e-5).all())
    return CheckResult(dataset, "documented_corrections", "Documented corrections applied and effective",
                       "INFO" if ok else "FAIL", len(fixed), detail or "none")


def stale_bars(df: pd.DataFrame, dataset: str) -> CheckResult:
    """A stale feed repeats the whole bar. Identical closes alone happen in real trading."""
    d = df.sort_values(["ticker", "date"])
    cols = ["open", "high", "low", "close", "volume"]
    same = (d[cols] == d.groupby("ticker")[cols].shift(1)).all(axis=1)
    n = int(same.sum())
    repeated_close = int(d.groupby("ticker")["close"].diff().eq(0).sum())
    return _result(dataset, "no_stale_bars",
                   "No session repeats the previous session's full bar (OHLC and volume)", n == 0, n,
                   f"{repeated_close} sessions repeat only the close (genuine: highs, lows and volumes differ)",
                   fail_status="WARN")


def reference_crosscheck(comparison: pd.DataFrame, dataset: str, source: str, label: str,
                         reference_complete: bool) -> CheckResult:
    """Compare vendor distributions with an independent reference.

    A record missing from an incomplete reference is not evidence of a vendor error, so
    it is tolerated (and counted) when reference_complete is False.
    """
    counts = comparison["status"].value_counts().to_dict()
    corrected = comparison["status"].eq("missing_in_vendor") & comparison["corrected"]
    tolerated = comparison["status"].eq("missing_in_issuer") & (not reference_complete)
    unresolved = comparison[(comparison["status"] != "match") & ~corrected & ~tolerated]
    tickers = ", ".join(sorted(comparison["ticker"].unique()))
    detail = (f"{counts.get('match', 0)} match, {counts.get('missing_in_vendor', 0)} missing in Yahoo "
              f"({int(corrected.sum())} corrected), {counts.get('amount_mismatch', 0)} amount mismatches, "
              f"{counts.get('missing_in_issuer', 0)} absent from reference"
              f"{' (reference incomplete; tolerated)' if not reference_complete and counts.get('missing_in_issuer') else ''}; "
              f"max amount difference {comparison.loc[comparison['status'] == 'match', 'abs_difference'].max():.4f}")
    if len(unresolved):
        detail += "; unresolved: " + repr(unresolved[["ticker", "ex_date", "status"]].astype(str).to_dict("records"))
    return _result(dataset, f"crosscheck_{source}",
                   f"Yahoo distributions agree with {label} records ({tickers})",
                   unresolved.empty, len(unresolved), detail)


def extreme_moves(returns: pd.DataFrame, dataset: str, threshold: float = 0.10) -> CheckResult:
    big = returns.loc[returns["total_return"].abs() > threshold, ["date", "ticker", "total_return"]]
    detail = "; ".join(f"{r.ticker} {r.date.date()} {r.total_return:+.1%}" for r in big.itertuples())
    return CheckResult(dataset, "extreme_moves_reviewed",
                       f"Daily moves beyond +/-{threshold:.0%} listed for review",
                       "INFO" if big.empty else "WARN", len(big), detail)


def lineage_rowcount(n_raw: int, n_clean: int, dataset: str, what: str) -> CheckResult:
    return _result(dataset, "lineage_rowcount",
                   f"Clean rows equal raw rows in window ({what}); nothing added or dropped",
                   n_raw == n_clean, n_clean - n_raw, f"raw={n_raw}, clean={n_clean}")


def coverage(first, last, exp_first, exp_last, dataset: str, label: str = "") -> CheckResult:
    first, last = pd.Timestamp(first), pd.Timestamp(last)
    ok = first <= pd.Timestamp(exp_first) and last >= pd.Timestamp(exp_last)
    gap_days = max(0, (pd.Timestamp(exp_last) - last).days)
    return CheckResult(dataset, f"coverage{('_' + label) if label else ''}",
                       f"Covers {exp_first} to {exp_last}",
                       "PASS" if ok else "WARN", gap_days,
                       f"actual {first.date()} to {last.date()}")


def no_lookahead(obs: pd.DataFrame, dataset: str) -> CheckResult:
    """A value may not be available before the period it describes has ended.

    Monthly/quarterly/weekly: available strictly after the period end.
    Daily (frequency 'D'): available on or after the observation date (same-day publication
    of a closing value is possible; backtests trade on the next session anyway).
    """
    v = obs.dropna(subset=["available_date"])
    daily = v.get("frequency", pd.Series("M", index=v.index)).eq("D")
    bad = (v["available_date"] < v["period_end"]) | ((v["available_date"] == v["period_end"]) & ~daily)
    n = int(bad.sum())
    detail = "" if n == 0 else repr(v.loc[bad, ["series_id", "observation_date"]].head(10).astype(str).to_dict("records"))
    return _result(dataset, "no_lookahead_available_date",
                   "available_date is after the observed period ends (daily: on/after the date)",
                   n == 0, n, detail)


def correlation_check(a: pd.Series, b: pd.Series, minimum: float, dataset: str,
                      check_id: str, description: str) -> CheckResult:
    joined = pd.concat([a, b], axis=1, join="inner").dropna()
    rho = float(joined.corr().iloc[0, 1]) if len(joined) > 2 else np.nan
    return _result(dataset, check_id, description, bool(rho >= minimum), round(rho, 6),
                   f"n={len(joined)}, correlation={rho:.4f}, minimum={minimum}")
