# Data sources and licensing

Every external source, how it was accessed, what it covers, and its usage limitations.

> Not legal advice. Review each provider's current terms before any public or commercial use.

## Sources used

| Source | Data | Access | Snapshot (UTC) | Coverage obtained | Terms / limitations |
|---|---|---|---|---|---|
| **Yahoo Finance** | Daily OHLCV, adjusted close, dividends, splits for 9 ETFs | `yfinance` 1.8.0 (unofficial; not affiliated with Yahoo) | `yahoo/20261215T064255Z` | 2011-12-01 to 2026-11-30, 3,770 sessions per ticker | Yahoo terms: **personal use only**; raw and derived price data are **not redistributed** (`data/` is git-ignored). Adjusted prices are revised retroactively, so every download is a timestamped, hashed snapshot. The endpoint is unofficial and can break or rate-limit. |
| **Kenneth R. French Data Library** (Tuck, Dartmouth) | Fama-French 3 and 5 factors, momentum, risk-free rate; daily and monthly | Direct ZIP download | `ken_french/20261215T064325Z` | Daily to 2026-10-30, monthly to 2026-10 (built on the 202610 CRSP database; files dated 2026-12-08) | Free for research and education; cite the library. Values derive from CRSP. The 1-month T-bill series changed provider in 2024-06 (noted in the file headers). |
| **iShares (BlackRock) product pages** | Distribution histories: TLT, IEF, IWM, EFA, EEM | Read from the public product pages in a browser (embedded table data); no crawler | `issuer_ishares/20261215T065519Z` | Ex-dates 2011-12 to 2026-11 (475 records in window) | Website terms apply; used only as validation reference; not redistributed. |
| **Nasdaq.com** dividend history | QQQ distributions (Nasdaq is QQQ's listing exchange) | Read from the public page in a browser | `reference_nasdaq/20261215T065908Z` | 2012-06 to 2026-09 (incomplete before 2013) | Website terms apply; validation reference only; not redistributed. |
| **FRED / ALFRED** (Federal Reserve Bank of St. Louis) | 22 macro and market series (rates, curve, inflation, labour, growth, credit, FX, oil, VIX, NBER recessions), latest values plus first-release values and publication dates | Official API, free key (from untracked `.env`) | `fred/20261215T094625Z` | Observations 2010-01 to 2026-11-30 (2010-2011 only as base for year-over-year changes); latest: daily series to 2026-11-30, NFCI/ICSA to 2026-11-27/28, CPI/payrolls/unemployment to 2026-11, INDPRO to 2026-10, GDP to 2026 Q3 | Federal sources are public domain; FRED notes record third-party copyright where it applies (VIXCLS: CBOE). Used for analysis and display with attribution; raw data not redistributed. `fredgraph.csv` is unreachable from this network, so the API is used. |

## Sources considered and not used

| Source | Reason |
|---|---|
| Stooq | Now serves a JavaScript bot challenge; bypassing it would be inappropriate |
| Nasdaq historical quotes API | Website terms restrict automated download |
| Invesco QQQ site | Did not expose a distribution history; Nasdaq (listing exchange) used instead |
| SSGA (SPY), Vanguard (VNQ) | Not captured in Stage 02; Nasdaq pages for SPY/VNQ did not load. Candidates for a later cross-check |

## Known biases and caveats

- **Survivorship bias:** the 9-ETF universe was chosen in hindsight and all funds survived.
  All were trading years before 2012 (first trade dates 1993 to 2004), so there are no inception gaps.
- **Vendor dividend gaps:** Yahoo omitted two distributions (TLT 2012-11-01, QQQ 2020-09-21),
  both from its dividend list and its adjusted close. They were confirmed by the issuer /
  listing exchange and corrected in the clean layer (see `config/data_corrections.yaml`).
- **Adjusted-close levels depend on the download date:** Yahoo back-adjusts for every later
  distribution (e.g. TLT/IEF's 2026-12-01 payment is already in their adjusted closes).
  Returns are unaffected; the project uses returns, not adjusted levels.
- **Total-return proxy:** returns include cash distributions reinvested at the ex-date close;
  they are not the fund's official NAV total return and exclude taxes.
- **Factor publication lag:** the French library publishes monthly with a lag; November 2026
  factors were not yet available on 2026-12-15.
- **Macro vintages:** every real-time series is stored with its first-release value and
  publication date (ALFRED). ALFRED's archive starts after 2012 for some series and DTWEXBGS
  history before 2019 was back-filled when the series was introduced; those observations use an
  estimated availability date (period end + measured typical lag) and are flagged.
- **October 2025 macro gap:** CPI, core CPI and the unemployment rate have no October 2025
  value (FRED reports `.`), consistent with data not collected during the Oct-Nov 2025 federal
  government shutdown. Left missing; not interpolated.

## Secrets

API keys are read from environment variables (`FRED_API_KEY`) or an untracked `.env` file
(`.env` is git-ignored). Keys are never written to code, notebooks, manifests or logs.
