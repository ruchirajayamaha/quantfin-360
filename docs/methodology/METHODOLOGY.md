# Methodology

Skeleton — sections are filled in as each stage is implemented and tested.
No results are reported here until they have been produced from real data.

## 0. Data preparation (Stage 02, implemented)

- **Calendar.** Prices must cover exactly the NYSE sessions (3,749 from 2012-01-03 to
  2026-11-30); a missing or extra session fails validation. No session is filled.
- **Daily total return.** `r_t = close_t / (close_{t-1} - D_t) - 1`, where `close` is Yahoo's
  split-adjusted close and `D_t` the cash distribution with ex-date `t`. This is the CRSP-style
  multiplicative convention that Yahoo's adjusted close uses; it differs from
  `(close_t + D_t) / close_{t-1} - 1` by up to 6 bp on large ex-dates. The formula reproduces
  Yahoo's adjusted-close return to within 1.9e-6 on all 33,739 uncorrected rows.
- **Why not use adjusted close directly?** Its level depends on the download date, and the vendor
  omitted two distributions. Computing from close + verified dividends keeps both under control,
  while `total_return_vendor` remains as an audit column.
- **Dividend verification.** Yahoo distributions are compared with issuer (iShares) and
  listing-exchange (Nasdaq, for QQQ) records. Confirmed vendor omissions are corrected through
  `config/data_corrections.yaml`; raw snapshots are never edited.
- **Monthly return.** Compounded daily total returns within each calendar month; month-end is the
  last NYSE session.
- **Factors.** French library values converted from percent to decimal; missing codes
  (-99.99, -999) would become missing (none occur in the window).
- **Macro availability (no look-ahead).** Every FRED observation carries `available_date`, the
  first date it could have been known. It is the ALFRED first-release date for all 21 real-time
  series, daily market series included, because even those are published with a lag (H.15 rates
  next business day; the H.10 dollar index and EIA oil prices about a week later). Where ALFRED
  has no vintage for an observation (its archive starts later) or the first "release" is a
  back-fill long after the period (e.g. a series introduced in 2019 with history), the date is
  `period_end` + the series' median genuine lag, flagged `typical_lag_estimate`. The NBER
  recession indicator (USREC) is ex post and has no `available_date`; it labels history only.
  Later stages must join macro data on `available_date <= decision date`.
- **Revisions.** Both the first-release and the latest value are kept. Real-time signals should
  use first-release values; GDP levels are rebased across vintages, so compare growth rates.

## 1. Returns
Daily simple returns as defined above; log returns where additivity is required.
Monthly returns compounded from daily. (Stage 04)

## 2. Performance metrics
CAGR, annualised volatility, Sharpe, Sortino, Calmar, maximum drawdown, beta/alpha vs SPY,
tracking error, information ratio. Annualisation conventions documented here. (Stage 04)

## 3. Risk metrics
Historical, parametric and Cornish-Fisher VaR/CVaR; EWMA volatility; rolling correlations;
marginal and component risk contributions. (Stage 04)

## 4. Factor analysis
Fama-French regressions with Newey-West standard errors (statsmodels). (Stage 04)

## 5. Portfolio construction and backtesting
Walk-forward: estimate on data up to month-end *t*, trade at *t+1*; transaction costs;
long-only with weight caps; covariance shrinkage. In-sample efficient frontiers are
labelled illustrative and kept separate from out-of-sample results. (Stage 05)

## 6. Stress testing and macro regimes
Historical episodes and labelled hypothetical shocks; macro regimes built from
release-lagged data. (Stage 06)

## 7. Bias controls
Look-ahead, survivorship, data-snooping and overfitting controls, and how each is tested.
