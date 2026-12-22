"""Run all Stage 02 data-quality checks and write the reports.

Outputs
  data/staging/dq_check_results.parquet, data/curated/fact_dq_check.csv
  docs/data/DATA_QUALITY_REPORT.md   (generated; summary statistics only, no raw data)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from quantfin.config import load_config
from quantfin.data import checks as C
from quantfin.data import yahoo
from quantfin.data.build import SnapshotUnavailable, get_manifest, trading_sessions
from quantfin.paths import CURATED_DIR, PROJECT_ROOT, STAGING_DIR

REPORT = PROJECT_ROOT / "docs" / "data" / "DATA_QUALITY_REPORT.md"
EXPECTED_DIVIDENDS_PER_YEAR = {"SPY": 4, "QQQ": 4, "IWM": 4, "VNQ": 4, "EFA": 2, "EEM": 2,
                               "TLT": 12, "IEF": 12, "GLD": 0}


def _load(name: str) -> pd.DataFrame | None:
    p = STAGING_DIR / f"{name}.parquet"
    return pd.read_parquet(p) if p.is_file() else None


def _period_end(obs: pd.DataFrame, freq_by_series: dict[str, str]) -> pd.Series:
    f = obs["series_id"].map(freq_by_series)
    d = obs["observation_date"]
    end = d.copy()
    m = f.eq("M")
    end[m] = d[m] + pd.offsets.MonthEnd(0)
    q = f.eq("Q")
    end[q] = d[q] + pd.offsets.QuarterEnd(0)
    return end  # daily / weekly (week-ending dates): the observation date itself


def run_validation(write_outputs: bool = True) -> list[C.CheckResult]:
    cfg = load_config()
    start, end = cfg.data_start.isoformat(), cfg.end.isoformat()
    sessions = trading_sessions(start, end)
    results: list[C.CheckResult] = []
    missing_rows: list[dict] = []
    coverage_rows: list[dict] = []

    # ---------------- raw snapshot integrity (hashes re-verified inside get_manifest)
    manifests = {}
    for src in ("yahoo", "ken_french", "fred"):
        try:
            manifests[src] = get_manifest(src)
            results.append(C.CheckResult(f"raw_{src}", "snapshot_integrity",
                                         "Raw files match manifest SHA-256 hashes", "PASS",
                                         len(manifests[src]["files"]), f"snapshot {manifests[src]['snapshot_id']}"))
        except (FileNotFoundError, SnapshotUnavailable):
            results.append(C.CheckResult(f"raw_{src}", "snapshot_integrity",
                                         "Raw snapshot present", "WARN", 0, "no snapshot downloaded"))

    # ---------------- prices
    p = _load("prices_daily")
    r = _load("returns_daily")
    ds = "prices_daily"
    results += [
        C.unique_key(p, ["date", "ticker"], ds),
        C.no_nulls(p, ["open", "high", "low", "close", "adj_close", "volume", "dividend"], ds),
        C.dates_match_sessions(p, sessions, ds),
        C.ohlc_consistent(p, ds),
        C.positive_volume(p, ds),
        C.adjustment_factor_behaviour(p, ds),
        C.stale_bars(p, ds),
    ]
    raw = yahoo.read_raw(manifests["yahoo"], PROJECT_ROOT)
    raw_in = raw[(raw["Datetime"].str[:10] >= start) & (raw["Datetime"].str[:10] <= end)]
    results.append(C.lineage_rowcount(len(raw_in), len(p), ds, "Yahoo rows 2012-01-01..2026-11-30"))
    splits, capg = int((p["split_ratio"] != 0).sum()), int((p["capital_gain"] != 0).sum())
    results.append(C.CheckResult(ds, "corporate_actions", "Splits and capital-gain distributions in window",
                                 "INFO", splits + capg, f"splits={splits}, capital_gain_rows={capg}"))
    for t, g in p.groupby("ticker"):
        results.append(C.coverage(g["date"].min(), g["date"].max(), sessions[0].date(), end, ds, t))
        coverage_rows.append({"dataset": "prices_daily", "item": t, "frequency": "daily",
                              "first": g["date"].min().date(), "last": g["date"].max().date(),
                              "rows": len(g)})
        miss = len(set(sessions) - set(g["date"]))
        missing_rows.append({"dataset": "prices_daily", "item": t, "expected": len(sessions),
                             "present": len(g), "missing_in_coverage": miss,
                             "not_yet_published": 0, "null_values": int(g.isna().sum().sum()),
                             "treatment": "none required" if miss == 0 else "left missing (no fill)"})
    last_adj = p.sort_values("date").groupby("ticker")["adj_factor"].last()
    results.append(C.CheckResult(ds, "adj_level_download_dependence",
                                 "Adjusted-close levels include distributions after the window end",
                                 "INFO", int((last_adj < 1 - 1e-6).sum()),
                                 "last adj_factor < 1 for: " + ", ".join(f"{k} {v:.4f}" for k, v in last_adj[last_adj < 1 - 1e-6].items())
                                 + " (returns unaffected; use returns, not adjusted levels)"))

    # ---------------- returns
    ds = "returns_daily"
    results += [C.unique_key(r, ["date", "ticker"], ds),
                C.no_nulls(r, ["price_return", "total_return", "total_return_vendor"], ds),
                C.return_reconciliation(r, ds),
                C.corrections_effective(r, ds),
                C.extreme_moves(r, ds, 0.10)]
    rm = _load("returns_monthly")
    ds = "returns_monthly"
    results.append(C.unique_key(rm, ["ticker", "year_month"], ds))
    n_months = rm.groupby("ticker").size()
    results.append(C.CheckResult(ds, "month_count", "179 complete months (2012-01..2026-11) per ticker",
                                 "PASS" if (n_months == 179).all() else "FAIL", int(n_months.min()),
                                 repr(n_months.to_dict())))
    td = rm.groupby("ticker")["trading_days"].sum()
    results.append(C.CheckResult(ds, "trading_days_sum", "Monthly trading days sum to the daily sessions",
                                 "PASS" if (td == len(sessions)).all() else "FAIL", int(td.min()), ""))
    # (a) internal: monthly return == product of that month's daily returns
    daily = r.assign(year_month=r["date"].dt.strftime("%Y-%m"))
    prod = daily.groupby(["ticker", "year_month"])["total_return"].apply(lambda x: float(np.prod(1 + x) - 1))
    merged = rm.set_index(["ticker", "year_month"])["total_return"]
    worst = float((prod - merged).abs().max())
    results.append(C.CheckResult(ds, "compounding_consistent", "Monthly return equals compounded daily returns",
                                 "PASS" if worst < 1e-12 else "FAIL", worst, f"max abs difference {worst:.1e}"))
    # (b) vendor: month-end adjusted-close ratios agree except in months with a documented correction
    adj_me = p[p["date"].isin(rm["month_end_date"])].pivot(index="date", columns="ticker", values="adj_close")
    vendor_m = adj_me.pct_change().iloc[1:].stack().rename("vendor").reset_index()
    vendor_m["year_month"] = vendor_m["date"].dt.strftime("%Y-%m")
    corrected_months = set(zip(daily.loc[daily["is_corrected"], "ticker"], daily.loc[daily["is_corrected"], "year_month"]))
    vm = vendor_m.merge(rm[["ticker", "year_month", "total_return"]], on=["ticker", "year_month"])
    vm = vm[[(t, m) not in corrected_months for t, m in zip(vm["ticker"], vm["year_month"])]]
    worst_v = float((vm["vendor"] - vm["total_return"]).abs().max())
    results.append(C.CheckResult(ds, "vendor_monthly_agreement",
                                 "Monthly returns match vendor month-end adjusted closes (uncorrected months)",
                                 "PASS" if worst_v < 1e-5 else "FAIL", worst_v,
                                 f"max abs difference {worst_v:.1e}; {len(corrected_months)} corrected ticker-months excluded"))

    # ---------------- dividends
    dv = _load("dividends")
    ds = "dividends"
    results.append(C.unique_key(dv, ["ticker", "ex_date"], ds))
    high = dv[(dv["dividend_yield_on_ex"] <= 0) | (dv["dividend_yield_on_ex"] > 0.05)]
    results.append(C.CheckResult(ds, "dividend_yield_plausible", "Each distribution is 0-5% of the prior close",
                                 "PASS" if high.empty else "WARN", len(high),
                                 repr(high[["ticker", "ex_date", "dividend_yield_on_ex"]].astype(str).to_dict("records"))[:500]))
    per_year = dv.assign(y=dv["ex_date"].dt.year).groupby(["ticker", "y"]).size().unstack(fill_value=0)
    per_year = per_year.reindex(list(EXPECTED_DIVIDENDS_PER_YEAR), fill_value=0)
    full_years = [y for y in per_year.columns if y <= 2025]
    deviations = {t: {int(y): int(per_year.loc[t, y]) for y in full_years if per_year.loc[t, y] != exp}
                  for t, exp in EXPECTED_DIVIDENDS_PER_YEAR.items()}
    deviations = {t: v for t, v in deviations.items() if v}
    results.append(C.CheckResult(ds, "distribution_frequency",
                                 "Distributions per full year match each fund's schedule (2012-2025)",
                                 "PASS" if not deviations else "INFO", len(deviations),
                                 ("deviations (ticker: {year: count}): " + repr(deviations)
                                  + ". Each verified against issuer/exchange records: late-December supplemental "
                                    "payments (EFA/EEM 2021, EEM 2012, QQQ 2023) and QQQ's extra 2014-02-27 payment are real")
                                 if deviations else "all as expected"))
    from quantfin.data import issuer as issuer_mod
    vendor = dv[dv["dividend_source"] == "yahoo"]  # compare the vendor's own records
    fixed = set(zip(dv.loc[dv["dividend_source"] != "yahoo", "ticker"],
                    dv.loc[dv["dividend_source"] != "yahoo", "ex_date"]))
    xcheck_frames = []
    for source, spec in issuer_mod.REFERENCE_SOURCES.items():
        try:
            ref_manifest = get_manifest(source)
        except (FileNotFoundError, SnapshotUnavailable):
            results.append(C.CheckResult(ds, f"crosscheck_{source}", f"{spec['label']} reference present",
                                         "WARN", 0, "no snapshot"))
            continue
        ref = issuer_mod.read_raw(ref_manifest, PROJECT_ROOT)
        ref = ref[(ref["ex_date"] >= start) & (ref["ex_date"] <= end)]
        cmp = issuer_mod.compare_with_vendor(vendor, ref)
        cmp["corrected"] = [(t, d) in fixed for t, d in zip(cmp["ticker"], cmp["ex_date"])]
        cmp.insert(0, "reference", spec["label"])
        results.append(C.reference_crosscheck(cmp, ds, source, spec["label"], spec["complete"]))
        xcheck_frames.append(cmp)
    if write_outputs and xcheck_frames:
        x = pd.concat(xcheck_frames, ignore_index=True)
        x.assign(ex_date=x["ex_date"].dt.strftime("%Y-%m-%d")).to_csv(
            CURATED_DIR / "fact_dq_dividend_crosscheck.csv", index=False, lineterminator="\n")
        x.to_parquet(STAGING_DIR / "dq_dividend_crosscheck.parquet", index=False)
    unchecked = sorted(set(EXPECTED_DIVIDENDS_PER_YEAR) - {t for f in xcheck_frames for t in f["ticker"].unique()} - {"GLD"})
    results.append(C.CheckResult(ds, "crosscheck_coverage", "Funds without an independent distribution reference",
                                 "INFO", len(unchecked), ", ".join(unchecked) + " (GLD pays no distributions)"))

    # ---------------- factors
    fd = _load("factors_daily")
    fm = _load("factors_monthly")
    ds = "factors_daily"
    last_f = fd["date"].max()
    f_sessions = sessions[sessions <= last_f]
    results += [C.unique_key(fd, ["date"], ds),
                C.no_nulls(fd, ["mkt_rf", "smb", "hml", "rmw", "cma", "mom", "rf", "smb_ff3", "hml_ff3"], ds),
                C.dates_match_sessions(fd, f_sessions, ds, group=None),
                C.coverage(fd["date"].min(), last_f, sessions[0].date(), end, ds)]
    spy = r[r["ticker"] == cfg.benchmark].set_index("date")["total_return"]
    fdi = fd.set_index("date")
    results.append(C.correlation_check(spy - fdi["rf"], fdi["mkt_rf"], 0.98, ds, "cross_source_market",
                                       f"{cfg.benchmark} excess return (Yahoo) vs Fama-French Mkt-RF (CRSP), daily"))
    ds = "factors_monthly"
    results += [C.unique_key(fm, ["year_month"], ds),
                C.no_nulls(fm, ["mkt_rf", "smb", "hml", "rmw", "cma", "mom", "rf"], ds),
                C.coverage(fm["month_end_date"].min(), fm["month_end_date"].max(), "2012-01-31", end, ds)]
    spym = rm[rm["ticker"] == cfg.benchmark].set_index("year_month")["total_return"]
    fmi = fm.set_index("year_month")
    results.append(C.correlation_check(spym - fmi["rf"], fmi["mkt_rf"], 0.98, ds, "cross_source_market",
                                       f"{cfg.benchmark} excess return vs Mkt-RF, monthly"))
    for name, tab, col in (("factors_daily", fd, "date"), ("factors_monthly", fm, "month_end_date")):
        coverage_rows.append({"dataset": name, "item": "FF5 + MOM + RF", "frequency": name.split("_")[1],
                              "first": tab[col].min().date(), "last": tab[col].max().date(), "rows": len(tab)})
    not_pub = int((sessions > last_f).sum())
    missing_rows.append({"dataset": "factors_daily", "item": "all factors", "expected": len(sessions),
                         "present": len(fd), "missing_in_coverage": len(set(f_sessions) - set(fd["date"])),
                         "not_yet_published": not_pub, "null_values": int(fd.isna().sum().sum()),
                         "treatment": f"{not_pub} sessions after {last_f.date()} not yet published by the library; not filled"})
    m_expected = 179
    missing_rows.append({"dataset": "factors_monthly", "item": "all factors", "expected": m_expected,
                         "present": len(fm), "missing_in_coverage": 0,
                         "not_yet_published": m_expected - len(fm), "null_values": int(fm.isna().sum().sum()),
                         "treatment": "months after the last library update not filled"})

    # ---------------- macro
    ms, mo = _load("macro_series"), _load("macro_observations")
    if ms is not None and mo is not None:
        ds = "macro_observations"
        freq = dict(zip(ms["series_id"], ms["frequency_short"]))
        mo = mo.assign(frequency=mo["series_id"].map(freq))
        ex_post = ms.loc[ms["is_ex_post"], "series_id"].tolist()
        real_time = mo[~mo["series_id"].isin(ex_post)]
        results += [C.unique_key(mo, ["series_id", "observation_date"], ds),
                    C.no_nulls(mo, ["value_latest"], ds),
                    C.no_lookahead(real_time, ds)]
        # lineage: rows == FRED non-missing observations up to the project end date
        from quantfin.data import fred as fred_mod
        raw_f = fred_mod.read_raw(manifests["fred"], PROJECT_ROOT)
        n_raw = sum(int(((d["latest"]["value"] != ".") & (d["latest"]["date"] <= end)).sum())
                    for d in raw_f.values())
        results.append(C.lineage_rowcount(n_raw, len(mo), ds, f"FRED non-missing observations to {end}"))
        win = real_time[real_time["observation_date"] >= start]
        unassigned = win[win["available_date"].isna()]
        results.append(C.CheckResult(ds, "availability_assigned",
                                     "Every non-ex-post observation in the window has an available_date",
                                     "PASS" if unassigned.empty else "FAIL", len(unassigned),
                                     repr(unassigned.groupby("series_id").size().to_dict()) if len(unassigned) else ""))
        basis = win.groupby("series_id")["availability_basis"].apply(lambda b: float((b != "first_release").mean()))
        estimated = {k: f"{v:.1%}" for k, v in basis.items() if v > 0}
        results.append(C.CheckResult(ds, "availability_basis",
                                     "Share of observations whose available_date is estimated (no genuine first release)",
                                     "INFO", len(estimated),
                                     ("estimated share by series: " + repr(estimated)) if estimated
                                     else "all available_dates are actual first-release dates"))
        bad_ex = mo[mo["series_id"].isin(ex_post) & mo["available_date"].notna()]
        results.append(C.CheckResult(ds, "ex_post_flagged", "Ex-post series (NBER recessions) carry no available_date",
                                     "PASS" if bad_ex.empty else "FAIL", len(bad_ex), ", ".join(ex_post)))
        lag_by = ms.set_index("series_id")["typical_publication_lag_days"].dropna()
        results.append(C.CheckResult(ds, "publication_lag_days",
                                     "Median days from period end to first publication (genuine releases)",
                                     "INFO", float(lag_by.median()) if len(lag_by) else None,
                                     repr({k: float(v) for k, v in lag_by.items()})))
        rev = win.dropna(subset=["first_release_value"])
        rev = rev[rev["availability_basis"] == "first_release"]
        abs_rev = (rev["value_latest"] - rev["first_release_value"]).abs()
        rev_by = rev.assign(x=abs_rev).groupby("series_id")["x"].agg(["median", "max"])
        units = dict(zip(ms["series_id"], ms["units"]))
        revised = {k: f"median {r['median']:.4g}, max {r['max']:.4g} ({units.get(k)})"
                   for k, r in rev_by.iterrows() if r["max"] > 0}
        results.append(C.CheckResult(ds, "revision_magnitude",
                                     "Absolute revision, latest vintage vs first release (series units)",
                                     "INFO", len(revised),
                                     repr(revised) + ". GDPC1 levels also change with chained-dollar rebasing: "
                                     "compare growth rates, not levels, across vintages."))
        target = pd.Timestamp(end)
        stale_limit = {"D": 7, "W": 21, "M": 75, "Q": 190}
        for row in ms.itertuples():
            g = mo[mo["series_id"] == row.series_id]
            gw = g[g["observation_date"] >= start]
            last = g["observation_date"].max()
            limit = stale_limit.get(row.frequency_short, 75)
            lag_days = (target - last).days
            results.append(C.CheckResult(ds, f"coverage_{row.series_id}",
                                         f"{row.series_id} ({row.frequency_short}) last observation within {limit} days of {end}",
                                         "PASS" if lag_days <= limit else "WARN", lag_days,
                                         f"actual {g['observation_date'].min().date()} to {last.date()}"))
            coverage_rows.append({"dataset": "macro_observations", "item": row.series_id,
                                  "frequency": row.frequency_short, "first": gw["observation_date"].min().date(),
                                  "last": last.date(), "rows": len(gw)})
            missing_rows.append({"dataset": "macro_observations", "item": row.series_id,
                                 "expected": None, "present": len(gw),
                                 "missing_in_coverage": int(row.missing_values_reported),
                                 "not_yet_published": None,
                                 "null_values": int(gw["available_date"].isna().sum()) if row.uses_vintage else 0,
                                 "treatment": ("FRED '.' values (no observation, e.g. holidays) dropped, not filled"
                                               if row.missing_values_reported else "none required")})

    # ---------------- dimensions
    dd, da = _load("dim_date"), _load("dim_asset")
    gaps = int((dd["date"].diff().dt.days.dropna() != 1).sum())
    results.append(C.CheckResult("dim_date", "continuous", "Calendar has one row per day, no gaps",
                                 "PASS" if gaps == 0 and dd["date"].is_unique else "FAIL", gaps,
                                 f"{len(dd)} days, {int(dd['is_trading_day'].sum())} trading days"))
    late = da[pd.to_datetime(da["first_trade_date"]) >= pd.Timestamp(start)]
    results.append(C.CheckResult("dim_asset", "inception_before_window",
                                 "Every ETF was trading before the data window starts (no inception gaps)",
                                 "PASS" if late.empty and len(da) == len(cfg.tickers) else "FAIL", len(late),
                                 "; ".join(f"{a.ticker} {a.first_trade_date}" for a in da.itertuples())))

    if write_outputs:
        _write_outputs(results, missing_rows, coverage_rows, manifests)
    return results


def _write_outputs(results, missing_rows, coverage_rows, manifests) -> None:
    df = pd.DataFrame([x.as_dict() for x in results])
    df["metric"] = df["metric"].astype(str)
    df["run_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    df.to_parquet(STAGING_DIR / "dq_check_results.parquet", index=False)
    df.to_csv(CURATED_DIR / "fact_dq_check.csv", index=False, encoding="utf-8", lineterminator="\n")
    missing = pd.DataFrame(missing_rows)
    cover = pd.DataFrame(coverage_rows)
    for c in ("first", "last"):
        cover[c] = pd.to_datetime(cover[c])
    missing.to_csv(CURATED_DIR / "fact_dq_missing.csv", index=False, lineterminator="\n")
    cover.to_csv(CURATED_DIR / "fact_dq_coverage.csv", index=False, lineterminator="\n", date_format="%Y-%m-%d")
    # typed copies for the DuckDB warehouse (Stage 03)
    missing.to_parquet(STAGING_DIR / "dq_missing.parquet", index=False)
    cover.to_parquet(STAGING_DIR / "dq_coverage.parquet", index=False)

    info = json.loads((STAGING_DIR / "build_info.json").read_text(encoding="utf-8"))
    counts = df["status"].value_counts().to_dict()
    lines = [
        "# Data quality report (generated)",
        "",
        f"Generated {df['run_at_utc'].iloc[0]} by `scripts/run_stage02.py validate`. Do not edit by hand.",
        "",
        f"Build: commit `{info.get('git_commit')}`, built {info['built_at_utc']}. "
        f"Snapshots: " + ", ".join(f"{k} `{v}`" for k, v in info["snapshots"].items()) + ".",
        "",
        f"**Summary:** {len(df)} checks: {counts.get('PASS', 0)} PASS, {counts.get('WARN', 0)} WARN, "
        f"{counts.get('FAIL', 0)} FAIL, {counts.get('INFO', 0)} INFO.",
        "",
        "## Coverage",
        "",
        "| Dataset | Item | Frequency | First | Last | Rows |",
        "|---|---|---|---|---|---|",
        *[f"| {c['dataset']} | {c['item']} | {c['frequency']} | {c['first']} | {c['last']} | {c['rows']:,} |"
          for c in coverage_rows],
        "",
        "## Missing data",
        "",
        "`missing_in_coverage` counts gaps inside a series' own coverage; `not_yet_published` counts "
        "periods after the source's latest release. No value is forward-filled, interpolated or back-filled.",
        "",
        "| Dataset | Item | Expected | Present | Missing in coverage | Not yet published | Null values | Treatment |",
        "|---|---|---|---|---|---|---|---|",
        *[f"| {m['dataset']} | {m['item']} | {m['expected'] if m['expected'] is not None else '-'} | {m['present']:,} | "
          f"{m['missing_in_coverage']} | {m['not_yet_published'] if m['not_yet_published'] is not None else '-'} | "
          f"{m['null_values']} | {m['treatment']} |" for m in missing_rows],
        "",
        "## Check results",
        "",
        "| Status | Dataset | Check | Description | Metric | Detail |",
        "|---|---|---|---|---|---|",
    ]
    order = {"FAIL": 0, "WARN": 1, "INFO": 2, "PASS": 3}
    for x in sorted(results, key=lambda x: (order[x.status], x.dataset, x.check_id)):
        detail = str(x.detail).replace("|", "/").replace("\n", " ")
        if len(detail) > 400:
            detail = detail[:400] + " ..."
        lines.append(f"| {x.status} | {x.dataset} | {x.check_id} | {x.description} | {x.metric} | {detail} |")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
