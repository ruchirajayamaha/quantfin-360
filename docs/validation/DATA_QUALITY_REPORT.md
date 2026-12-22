# Data quality report (generated)

Generated 2026-12-15T10:48:42+00:00 by `scripts/run_stage02.py validate`. Do not edit by hand.

Build: commit `d090bd6`, built 2026-12-15T09:55:23+00:00. Snapshots: yahoo `20261215T064255Z`, ken_french `20261215T064325Z`, fred `20261215T094625Z`.

**Summary:** 80 checks: 69 PASS, 3 WARN, 0 FAIL, 8 INFO.

## Coverage

| Dataset | Item | Frequency | First | Last | Rows |
|---|---|---|---|---|---|
| prices_daily | EEM | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| prices_daily | EFA | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| prices_daily | GLD | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| prices_daily | IEF | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| prices_daily | IWM | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| prices_daily | QQQ | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| prices_daily | SPY | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| prices_daily | TLT | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| prices_daily | VNQ | daily | 2012-01-03 | 2026-11-30 | 3,749 |
| factors_daily | FF5 + MOM + RF | daily | 2012-01-03 | 2026-10-30 | 3,729 |
| factors_monthly | FF5 + MOM + RF | monthly | 2012-01-31 | 2026-10-31 | 178 |
| macro_observations | DGS3MO | D | 2012-01-03 | 2026-11-30 | 3,728 |
| macro_observations | DGS2 | D | 2012-01-03 | 2026-11-30 | 3,728 |
| macro_observations | DGS10 | D | 2012-01-03 | 2026-11-30 | 3,728 |
| macro_observations | DGS30 | D | 2012-01-03 | 2026-11-30 | 3,728 |
| macro_observations | DTB3 | D | 2012-01-03 | 2026-11-30 | 3,728 |
| macro_observations | DFF | D | 2012-01-01 | 2026-11-30 | 5,448 |
| macro_observations | T10Y2Y | D | 2012-01-03 | 2026-11-30 | 3,728 |
| macro_observations | T10Y3M | D | 2012-01-03 | 2026-11-30 | 3,728 |
| macro_observations | T10YIE | D | 2012-01-03 | 2026-11-30 | 3,728 |
| macro_observations | VIXCLS | D | 2012-01-03 | 2026-11-30 | 3,783 |
| macro_observations | BAA10Y | D | 2012-01-03 | 2026-11-30 | 3,723 |
| macro_observations | DTWEXBGS | D | 2012-01-03 | 2026-11-30 | 3,713 |
| macro_observations | DCOILWTICO | D | 2012-01-03 | 2026-11-30 | 3,724 |
| macro_observations | NFCI | W | 2012-01-06 | 2026-11-27 | 778 |
| macro_observations | ICSA | W | 2012-01-07 | 2026-11-28 | 778 |
| macro_observations | CPIAUCSL | M | 2012-01-01 | 2026-11-01 | 178 |
| macro_observations | CPILFESL | M | 2012-01-01 | 2026-11-01 | 178 |
| macro_observations | UNRATE | M | 2012-01-01 | 2026-11-01 | 178 |
| macro_observations | PAYEMS | M | 2012-01-01 | 2026-11-01 | 179 |
| macro_observations | INDPRO | M | 2012-01-01 | 2026-10-01 | 178 |
| macro_observations | GDPC1 | Q | 2012-01-01 | 2026-07-01 | 59 |
| macro_observations | USREC | M | 2012-01-01 | 2026-11-01 | 179 |

## Missing data

`missing_in_coverage` counts gaps inside a series' own coverage; `not_yet_published` counts periods after the source's latest release. No value is forward-filled, interpolated or back-filled.

| Dataset | Item | Expected | Present | Missing in coverage | Not yet published | Null values | Treatment |
|---|---|---|---|---|---|---|---|
| prices_daily | EEM | 3749 | 3,749 | 0 | 0 | 0 | none required |
| prices_daily | EFA | 3749 | 3,749 | 0 | 0 | 0 | none required |
| prices_daily | GLD | 3749 | 3,749 | 0 | 0 | 0 | none required |
| prices_daily | IEF | 3749 | 3,749 | 0 | 0 | 0 | none required |
| prices_daily | IWM | 3749 | 3,749 | 0 | 0 | 0 | none required |
| prices_daily | QQQ | 3749 | 3,749 | 0 | 0 | 0 | none required |
| prices_daily | SPY | 3749 | 3,749 | 0 | 0 | 0 | none required |
| prices_daily | TLT | 3749 | 3,749 | 0 | 0 | 0 | none required |
| prices_daily | VNQ | 3749 | 3,749 | 0 | 0 | 0 | none required |
| factors_daily | all factors | 3749 | 3,729 | 0 | 20 | 0 | 20 sessions after 2026-10-30 not yet published by the library; not filled |
| factors_monthly | all factors | 179 | 178 | 0 | 1 | 0 | months after the last library update not filled |
| macro_observations | DGS3MO | - | 3,728 | 183 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | DGS2 | - | 3,728 | 183 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | DGS10 | - | 3,728 | 183 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | DGS30 | - | 3,728 | 183 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | DTB3 | - | 3,728 | 183 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | DFF | - | 5,448 | 0 | - | 0 | none required |
| macro_observations | T10Y2Y | - | 3,728 | 183 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | T10Y3M | - | 3,728 | 183 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | T10YIE | - | 3,728 | 183 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | VIXCLS | - | 3,783 | 125 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | BAA10Y | - | 3,723 | 188 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | DTWEXBGS | - | 3,713 | 202 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | DCOILWTICO | - | 3,724 | 224 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | NFCI | - | 778 | 0 | - | 0 | none required |
| macro_observations | ICSA | - | 778 | 0 | - | 0 | none required |
| macro_observations | CPIAUCSL | - | 178 | 1 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | CPILFESL | - | 178 | 1 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | UNRATE | - | 178 | 1 | - | 0 | FRED '.' values (no observation, e.g. holidays) dropped, not filled |
| macro_observations | PAYEMS | - | 179 | 0 | - | 0 | none required |
| macro_observations | INDPRO | - | 178 | 0 | - | 0 | none required |
| macro_observations | GDPC1 | - | 59 | 0 | - | 0 | none required |
| macro_observations | USREC | - | 179 | 0 | - | 0 | none required |

## Check results

| Status | Dataset | Check | Description | Metric | Detail |
|---|---|---|---|---|---|
| WARN | factors_daily | coverage | Covers 2012-01-03 to 2026-11-30 | 31 | actual 2012-01-03 to 2026-10-30 |
| WARN | factors_monthly | coverage | Covers 2012-01-31 to 2026-11-30 | 30 | actual 2012-01-31 to 2026-10-31 |
| WARN | returns_daily | extreme_moves_reviewed | Daily moves beyond +/-10% listed for review | 13 | EEM 2020-03-12 -10.0%; EEM 2020-03-16 -12.5%; EFA 2020-03-12 -11.0%; EFA 2020-03-16 -10.3%; GLD 2026-01-30 -10.3%; IWM 2020-03-12 -11.1%; IWM 2020-03-16 -13.3%; QQQ 2020-03-16 -12.0%; QQQ 2025-04-09 +12.0%; SPY 2020-03-16 -10.9%; SPY 2025-04-09 +10.5%; VNQ 2020-03-12 -10.1%; VNQ 2020-03-16 -17.7% |
| INFO | dividends | crosscheck_coverage | Funds without an independent distribution reference | 2 | SPY, VNQ (GLD pays no distributions) |
| INFO | dividends | distribution_frequency | Distributions per full year match each fund's schedule (2012-2025) | 3 | deviations (ticker: {year: count}): {'QQQ': {2014: 5, 2023: 5}, 'EFA': {2021: 3}, 'EEM': {2012: 3, 2021: 3}}. Each verified against issuer/exchange records: late-December supplemental payments (EFA/EEM 2021, EEM 2012, QQQ 2023) and QQQ's extra 2014-02-27 payment are real |
| INFO | macro_observations | availability_basis | Share of observations whose available_date is estimated (no genuine first release) | 13 | estimated share by series: {'BAA10Y': '16.3%', 'DCOILWTICO': '0.6%', 'DGS10': '0.0%', 'DGS2': '0.1%', 'DGS30': '0.1%', 'DGS3MO': '0.1%', 'DTB3': '0.1%', 'DTWEXBGS': '47.4%', 'ICSA': '0.3%', 'T10Y2Y': '13.8%', 'T10Y3M': '13.8%', 'T10YIE': '13.8%', 'VIXCLS': '0.9%'} |
| INFO | macro_observations | publication_lag_days | Median days from period end to first publication (genuine releases) | 2.0 | {'DGS3MO': 1.0, 'DGS2': 1.0, 'DGS10': 1.0, 'DGS30': 1.0, 'DTB3': 1.0, 'DFF': 2.0, 'T10Y2Y': 0.0, 'T10Y3M': 0.0, 'T10YIE': 0.0, 'VIXCLS': 0.0, 'BAA10Y': 1.0, 'DTWEXBGS': 5.0, 'DCOILWTICO': 6.0, 'NFCI': 5.0, 'ICSA': 5.0, 'CPIAUCSL': 14.0, 'CPILFESL': 14.0, 'UNRATE': 5.0, 'PAYEMS': 5.0, 'INDPRO': 16.0, 'GDPC1': 29.0} |
| INFO | macro_observations | revision_magnitude | Absolute revision, latest vintage vs first release (series units) | 18 | {'BAA10Y': 'median 0, max 0.21 (Percent)', 'CPIAUCSL': 'median 0.156, max 0.72 (Index 1982-1984=100)', 'CPILFESL': 'median 0.0935, max 0.494 (Index 1982-1984=100)', 'DCOILWTICO': 'median 0, max 6.48 (Dollars per Barrel)', 'DFF': 'median 0, max 0.08 (Percent)', 'DGS10': 'median 0, max 0.11 (Percent)', 'DGS30': 'median 0, max 0.01 (Percent)', 'DTWEXBGS': 'median 0.2771, max 2.176 (Index Jan 2006=100 ... |
| INFO | prices_daily | adj_level_download_dependence | Adjusted-close levels include distributions after the window end | 2 | last adj_factor < 1 for: IEF 0.9967, TLT 0.9960 (returns unaffected; use returns, not adjusted levels) |
| INFO | prices_daily | corporate_actions | Splits and capital-gain distributions in window | 0 | splits=0, capital_gain_rows=0 |
| INFO | returns_daily | documented_corrections | Documented corrections applied and effective | 2 | QQQ 2020-09-21: +0.1460% vs vendor; TLT 2012-11-01: +0.2172% vs vendor |
| PASS | dim_asset | inception_before_window | Every ETF was trading before the data window starts (no inception gaps) | 0 | SPY 1993-01-29; QQQ 1999-03-10; IWM 2000-05-26; EFA 2001-08-27; EEM 2003-04-14; TLT 2002-07-30; IEF 2002-07-30; GLD 2004-11-18; VNQ 2004-09-29 |
| PASS | dim_date | continuous | Calendar has one row per day, no gaps | 0 | 5448 days, 3749 trading days |
| PASS | dividends | crosscheck_issuer_ishares | Yahoo distributions agree with iShares (issuer) records (EEM, EFA, IEF, IWM, TLT) | 0 | 475 match, 1 missing in Yahoo (1 corrected), 0 amount mismatches, 0 absent from reference; max amount difference 0.0005 |
| PASS | dividends | crosscheck_reference_nasdaq | Yahoo distributions agree with Nasdaq (listing exchange) records (QQQ) | 0 | 57 match, 1 missing in Yahoo (1 corrected), 0 amount mismatches, 3 absent from reference (reference incomplete; tolerated); max amount difference 0.0005 |
| PASS | dividends | dividend_yield_plausible | Each distribution is 0-5% of the prior close | 0 | [] |
| PASS | dividends | unique_key | No duplicate rows on ['ticker', 'ex_date'] | 0 |  |
| PASS | factors_daily | calendar_complete | Dates equal the 3729 expected exchange sessions (no gaps, no extras) | 0 |  |
| PASS | factors_daily | cross_source_market | SPY excess return (Yahoo) vs Fama-French Mkt-RF (CRSP), daily | 0.994531 | n=3729, correlation=0.9945, minimum=0.98 |
| PASS | factors_daily | no_nulls | No missing values in ['mkt_rf', 'smb', 'hml', 'rmw', 'cma', 'mom', 'rf', 'smb_ff3', 'hml_ff3'] | 0 |  |
| PASS | factors_daily | unique_key | No duplicate rows on ['date'] | 0 |  |
| PASS | factors_monthly | cross_source_market | SPY excess return vs Mkt-RF, monthly | 0.994208 | n=178, correlation=0.9942, minimum=0.98 |
| PASS | factors_monthly | no_nulls | No missing values in ['mkt_rf', 'smb', 'hml', 'rmw', 'cma', 'mom', 'rf'] | 0 |  |
| PASS | factors_monthly | unique_key | No duplicate rows on ['year_month'] | 0 |  |
| PASS | macro_observations | availability_assigned | Every non-ex-post observation in the window has an available_date | 0 |  |
| PASS | macro_observations | coverage_BAA10Y | BAA10Y (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_CPIAUCSL | CPIAUCSL (M) last observation within 75 days of 2026-11-30 | 29 | actual 2010-01-01 to 2026-11-01 |
| PASS | macro_observations | coverage_CPILFESL | CPILFESL (M) last observation within 75 days of 2026-11-30 | 29 | actual 2010-01-01 to 2026-11-01 |
| PASS | macro_observations | coverage_DCOILWTICO | DCOILWTICO (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_DFF | DFF (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-01 to 2026-11-30 |
| PASS | macro_observations | coverage_DGS10 | DGS10 (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_DGS2 | DGS2 (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_DGS30 | DGS30 (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_DGS3MO | DGS3MO (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_DTB3 | DTB3 (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_DTWEXBGS | DTWEXBGS (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_GDPC1 | GDPC1 (Q) last observation within 190 days of 2026-11-30 | 152 | actual 2010-01-01 to 2026-07-01 |
| PASS | macro_observations | coverage_ICSA | ICSA (W) last observation within 21 days of 2026-11-30 | 2 | actual 2010-01-02 to 2026-11-28 |
| PASS | macro_observations | coverage_INDPRO | INDPRO (M) last observation within 75 days of 2026-11-30 | 60 | actual 2010-01-01 to 2026-10-01 |
| PASS | macro_observations | coverage_NFCI | NFCI (W) last observation within 21 days of 2026-11-30 | 3 | actual 2010-01-01 to 2026-11-27 |
| PASS | macro_observations | coverage_PAYEMS | PAYEMS (M) last observation within 75 days of 2026-11-30 | 29 | actual 2010-01-01 to 2026-11-01 |
| PASS | macro_observations | coverage_T10Y2Y | T10Y2Y (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_T10Y3M | T10Y3M (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_T10YIE | T10YIE (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | coverage_UNRATE | UNRATE (M) last observation within 75 days of 2026-11-30 | 29 | actual 2010-01-01 to 2026-11-01 |
| PASS | macro_observations | coverage_USREC | USREC (M) last observation within 75 days of 2026-11-30 | 29 | actual 2010-01-01 to 2026-11-01 |
| PASS | macro_observations | coverage_VIXCLS | VIXCLS (D) last observation within 7 days of 2026-11-30 | 0 | actual 2010-01-04 to 2026-11-30 |
| PASS | macro_observations | ex_post_flagged | Ex-post series (NBER recessions) carry no available_date | 0 | USREC |
| PASS | macro_observations | lineage_rowcount | Clean rows equal raw rows in window (FRED non-missing observations to 2026-11-30); nothing added or dropped | 0 | raw=59966, clean=59966 |
| PASS | macro_observations | no_lookahead_available_date | available_date is after the observed period ends (daily: on/after the date) | 0 |  |
| PASS | macro_observations | no_nulls | No missing values in ['value_latest'] | 0 |  |
| PASS | macro_observations | unique_key | No duplicate rows on ['series_id', 'observation_date'] | 0 |  |
| PASS | prices_daily | adj_factor_steps_only_on_events | Adjustment factor <= 1 and changes only on dividend/split dates | 0 |  |
| PASS | prices_daily | calendar_complete | Dates equal the 3749 expected exchange sessions (no gaps, no extras) | 0 |  |
| PASS | prices_daily | coverage_EEM | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | coverage_EFA | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | coverage_GLD | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | coverage_IEF | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | coverage_IWM | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | coverage_QQQ | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | coverage_SPY | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | coverage_TLT | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | coverage_VNQ | Covers 2012-01-03 to 2026-11-30 | 0 | actual 2012-01-03 to 2026-11-30 |
| PASS | prices_daily | lineage_rowcount | Clean rows equal raw rows in window (Yahoo rows 2012-01-01..2026-11-30); nothing added or dropped | 0 | raw=33741, clean=33741 |
| PASS | prices_daily | no_nulls | No missing values in ['open', 'high', 'low', 'close', 'adj_close', 'volume', 'dividend'] | 0 |  |
| PASS | prices_daily | no_stale_bars | No session repeats the previous session's full bar (OHLC and volume) | 0 | 160 sessions repeat only the close (genuine: highs, lows and volumes differ) |
| PASS | prices_daily | ohlc_consistent | Prices positive and low <= open/close <= high | 0 |  |
| PASS | prices_daily | positive_volume | Volume > 0 on every session | 0 |  |
| PASS | prices_daily | unique_key | No duplicate rows on ['date', 'ticker'] | 0 |  |
| PASS | raw_fred | snapshot_integrity | Raw files match manifest SHA-256 hashes | 241 | snapshot 20261215T094625Z |
| PASS | raw_ken_french | snapshot_integrity | Raw files match manifest SHA-256 hashes | 6 | snapshot 20261215T064325Z |
| PASS | raw_yahoo | snapshot_integrity | Raw files match manifest SHA-256 hashes | 18 | snapshot 20261215T064255Z |
| PASS | returns_daily | no_nulls | No missing values in ['price_return', 'total_return', 'total_return_vendor'] | 0 |  |
| PASS | returns_daily | total_return_reconciles | Close+dividend return equals vendor adjusted-close return (tol 1e-05) | 1.9035388788557484e-06 | max abs difference 1.90e-06 over 33,739 uncorrected rows |
| PASS | returns_daily | unique_key | No duplicate rows on ['date', 'ticker'] | 0 |  |
| PASS | returns_monthly | compounding_consistent | Monthly return equals compounded daily returns | 0.0 | max abs difference 0.0e+00 |
| PASS | returns_monthly | month_count | 179 complete months (2012-01..2026-11) per ticker | 179 | {'EEM': 179, 'EFA': 179, 'GLD': 179, 'IEF': 179, 'IWM': 179, 'QQQ': 179, 'SPY': 179, 'TLT': 179, 'VNQ': 179} |
| PASS | returns_monthly | trading_days_sum | Monthly trading days sum to the daily sessions | 3749 |  |
| PASS | returns_monthly | unique_key | No duplicate rows on ['ticker', 'year_month'] | 0 |  |
| PASS | returns_monthly | vendor_monthly_agreement | Monthly returns match vendor month-end adjusted closes (uncorrected months) | 1.243431695718833e-06 | max abs difference 1.2e-06; 2 corrected ticker-months excluded |
