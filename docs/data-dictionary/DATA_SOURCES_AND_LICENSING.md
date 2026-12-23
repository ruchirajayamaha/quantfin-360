# Data sources and licensing

Every external source, how it was accessed, what it covers, and its usage limitations.

> Not legal advice. Review each provider's current terms before any public or commercial use.

**Contents:** [Sources used](#sources-used) · [Provider terms](#provider-terms-reviewed-on-2026-12-23) · [Publication rule](#publication-rule) ·
[Decision by data category](#decision-by-data-category) · [Reconstruction tests](#reconstruction-tests) · [Open points](#open-points) ·
[Known biases](#known-biases-and-caveats)

The result for every single file is in [DATA_CATALOGUE.md](DATA_CATALOGUE.md).

## Sources used

| Source | Data | Access | Snapshot (UTC) | Coverage obtained | Terms / limitations |
|---|---|---|---|---|---|
| **Yahoo Finance** | Daily OHLCV, adjusted close, dividends, splits for 9 ETFs | `yfinance` 1.8.0 (unofficial; not affiliated with Yahoo) | `yahoo/20261215T064255Z` | 2011-12-01 to 2026-11-30, 3,770 sessions per ticker | **Not redistributed:** prices, dividends, returns and every file they can be rebuilt from. Adjusted prices are revised retroactively, so every download is a timestamped, hashed snapshot. The endpoint is unofficial and can break or rate-limit. |
| **Kenneth R. French Data Library** (Tuck, Dartmouth) | Fama-French 3 and 5 factors, momentum, risk-free rate; daily and monthly | Direct ZIP download | `ken_french/20261215T064325Z` | Daily to 2026-10-30, monthly to 2026-10 (built on the 202610 CRSP database; files dated 2026-12-08) | **Not redistributed.** Academic-style use for summary statistics, charts and figures is allowed. Values derive from CRSP. The 1-month T-bill series changed provider in 2024-06 (noted in the file headers). |
| **iShares (BlackRock) product pages** | Distribution histories: TLT, IEF, IWM, EFA, EEM | Read from the public product pages in a browser (embedded table data); no crawler | `issuer_ishares/20261215T065519Z` | Ex-dates 2011-12 to 2026-11 (475 records in window) | Website terms apply; used only as validation reference; not redistributed. |
| **Nasdaq.com** dividend history | QQQ distributions (Nasdaq is QQQ's listing exchange) | Read from the public page in a browser | `reference_nasdaq/20261215T065908Z` | 2012-06 to 2026-09 (incomplete before 2013) | Website terms apply; validation reference only; not redistributed. |
| **FRED / ALFRED** (Federal Reserve Bank of St. Louis) | 22 macro and market series (rates, curve, inflation, labour, growth, credit, FX, oil, VIX, NBER recessions), latest values plus first-release values and publication dates | Official API, free key (from untracked `.env`) | `fred/20261215T094625Z` | Observations 2010-01 to 2026-11-30 (2010-2011 only as base for year-over-year changes); latest: daily series to 2026-11-30, NFCI/ICSA to 2026-11-27/28, CPI/payrolls/unemployment to 2026-11, INDPRO to 2026-10, GDP to 2026 Q3 | **Not redistributed.** Many series are public domain at their original agency, but FRED's terms limit passing on stored copies. VIXCLS (Cboe) and BAA10Y (Moody's-based) carry a third-party copyright notice. `fredgraph.csv` is unreachable from this network, so the API is used. |

## Provider terms, reviewed on 2026-12-23

Read on each provider's own website, except where the table says otherwise. The findings are summarised in our words.

| Provider | Official page | What it says about sharing data | Effect here |
|---|---|---|---|
| **Yahoo Finance** | [Exchanges and data providers](https://help.yahoo.com/kb/SLN2310.html); [Terms of Service](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) (updated 2026-12-11) | Information provided by Yahoo Finance must not be redistributed. Copying, distributing or making derivative works of the service content needs written permission. | No Yahoo values are published. |
| **FRED / ALFRED** | [Legal notices and terms of use](https://fred.stlouisfed.org/legal/) | Personal, non-commercial and educational use is allowed with citation. Storing FRED content and giving stored copies to third parties is not allowed without consent. Series with a copyright notice also need the owner's permission. | No FRED values or series notes are published. |
| **Cboe** (VIXCLS) | [Global disclaimers](https://www.cboe.com/global-disclaimers/) | Index values may not be reproduced, distributed or stored without written permission. | Every macro table contains VIXCLS, so these tables stay local. |
| **Moody's** (BAA10Y) | [Series page on FRED](https://fred.stlouisfed.org/series/BAA10Y) | The series notes delivered by FRED carry a third-party copyright notice. Moody's own terms were not reviewed. | Same as VIXCLS. |
| **Kenneth R. French Data Library** | [Data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) | "We do not allow redistribution of the data in any form". Use for summary statistics, charts and figures is allowed. | No factor values are published. Regression results are. |
| **Nasdaq** | [Legal](https://www.nasdaq.com/legal) | Personal, non-commercial use only; no copying, publishing or derivative works without approval. | The QQQ distribution history stays local. |
| **iShares (BlackRock)** | [Terms and conditions](https://www.blackrock.com/corporate/compliance/terms-and-conditions) | The page could not be opened for this review, so permission is **not confirmed**. | The distribution histories stay local. |

This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis.

## Publication rule

A file is published only if all three answers are yes:

1. **No provider data.** Does it hold no extract of prices, dividends, returns, factor values or macro values?
2. **Not reversible.** Is it impossible to calculate those values back from the published files together?
3. **Complete.** Can the whole original file be published without removing or changing anything?

If one answer is no or uncertain, the file stays local. Files are never shortened or edited to make them publishable.

## Decision by data category

| # | Category | Decision | Reason |
|--:|---|---|---|
| 1 | Original third-party raw data | Local | All providers restrict redistribution |
| 2 | Cleaned third-party data | Local | Cleaning does not change who owns the values |
| 3 | Calculated financial returns | Local | Returns can be turned back into the price path |
| 4 | Derived statistical indicators | **Published** | Regression coefficients and fit; one result per fund and period |
| 5 | Portfolio optimization outputs | **Published** | Weights and period averages, no return series |
| 6 | Trading strategy backtest results | **Partly** | Rebalances, target weights, metrics and stress results are published. Daily returns and month-end weights are reversible |
| 7 | Forecasting outputs | **Published** | Volatility forecasts and errors, one value per 21-day block |
| 8 | Risk analytics | **Partly** | Correlations, risk contributions, drawdowns and VaR test results are published. Daily rolling values and daily VaR limits are not |
| 9 | Independently created dimension tables | **Published** | Written or generated by this project. The macro series table is an exception: it contains FRED's notes |
| 10 | Data quality and validation results | **Published** | This project's own checks. The dividend cross-check is an exception: it contains provider values |

## Reconstruction tests

"Calculated by us" does not always mean "safe to share". These tests used only the files named, without prices:

| Files combined | What can be rebuilt | Largest or typical error | Decision |
|---|---|---|---|
| Daily returns of the reference 60/40 portfolio and of the 60/40 strategy | SPY and IEF daily returns on 2,846 of 2,994 days | Median 2 × 10⁻¹⁶ | Both daily return files stay local |
| Strategy daily returns and rebalance turnover | SPY return for each holding period | Below 2 × 10⁻¹⁵ | Turnover is published, daily returns are not |
| Reference daily returns and rebalance turnover | SPY return for each holding period | Median 0.01% | Reference daily returns stay local |
| Month-end weights of the equal-weight strategy | Relative returns of all nine ETFs, 143 months | Below 2 × 10⁻¹⁵ | Month-end weights stay local |
| Daily VaR limits | Each limit lies between two actual daily returns | Typical distance 0.001% to 0.005% | Daily VaR file stays local; the test summary is published |

The published files were also compared value by value with all provider and return tables. Two overlaps remain, both intended:
the two documented dividend corrections in `audit_data_correction`, and 11 expected-shortfall values in `metric_reference` that equal
the worst day of the 23-day COVID period.

## Open points

- **Derived results:** no provider has confirmed in writing that these results may be published. Yahoo's terms also mention derivative
  works. The published results contain no Yahoo price data and cannot replace its service. A file will be removed if a provider objects.
- **Fund facts:** `dim_asset` contains the exchange, currency and first trade date of each fund, read from Yahoo metadata. These are public facts about the funds.
- **Other FRED series:** 20 of the 22 series carry no copyright text in their notes. Some may be publishable
  if downloaded again from the original agencies, but this was not checked, and the files used here came through FRED.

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
