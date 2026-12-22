# What the dashboard shows

Findings from the actual data, 2015-01-02 to 2026-11-30 unless another period is given. Comparisons with strategies start on
2015-01-05. Past results do not predict future results, and nothing here is investment advice.

## 1. Market Intelligence

![Market Intelligence](../../assets/screenshots/01_market_intelligence.jpg)

- **US large caps dominated.** QQQ returned 596% and SPY 333% (13.12% a year). TLT, long US government bonds, **lost 10%**.
- **Bonds were a weak but useful diversifier.** The correlation of SPY with TLT was -0.17 and with IEF -0.14. Equities moved
  together: SPY with QQQ 0.93, SPY with IWM 0.87.
- **Backdrop at the end of November 2026:** the 10-year yield was 4.94%, 0.94 points higher than a year before; the VIX was 21.96.

## 2. Portfolio Analytics

- **Diversification cost return in this period.** The 60/40 reference portfolio returned 168% against 333% for SPY.
- **Equities earned almost everything.** Of 8.84% average yearly return, SPY contributed 8.33 points and IEF 0.51 points.
- **2022 was the exception to the rule:** the portfolio lost 16%, because bonds and equities fell together.

## 3. Risk Intelligence

![Risk Intelligence](../../assets/screenshots/03_risk_intelligence.jpg)

- **60/40 is not 60/40 in risk.** SPY is 60% of the money and **97% of the risk**: 97.4% of the variance of the 60/40
  reference portfolio in the reporting period, from daily returns. It was 89% in 2022 and above 100% in 2020, when IEF reduced risk.
- **Lower risk was real.** Maximum drawdown was -21.02% for 60/40 against -33.72% for SPY, and volatility 10.52% against 17.62%.
- **"Safe" bonds were not safe.** TLT alone had a maximum drawdown of -48.35%, deeper than SPY.
- **Beta changes.** The 252-day beta of 60/40 moved between about 0.50 and 0.69.

## 4. Predictive Analytics

- **EWMA was slightly better than a 63-day average**, for SPY an average error of 5.55 against 5.99 points. Over all series
  the improvement is about 6% and **not statistically significant**.
- **No crash was predicted.** Both forecasts rise after the jump in March 2020, not before it.
- **The 95% loss limit was roughly right, the 99% limit was not.** It was broken too often for 9 of 11 series.

## 5. Portfolio Optimization

- **Hindsight looks great.** The best in-sample mix reached a Sharpe ratio of 0.86 with 40% QQQ, 40% GLD and 20% SPY.
- **Reality was lower.** The walk-forward Maximum Sharpe strategy, which could not see the future, reached 0.58.
- **Optimal weights are unstable.** With the last three years only, the same method prefers 40% SPY, 40% GLD and 14% QQQ.

## 6. Strategy & Backtesting

![Strategy & Backtesting](../../assets/screenshots/06_strategy_backtesting.jpg)

- **No strategy beat SPY on return or on the Sharpe ratio.** SPY reached 0.67; the best strategy, plain 60/40, reached 0.64.
- **More complex was not better.** 60/40 ranked above the other five strategies, including Maximum Sharpe.
- **The last three years were different.** With the Period slicer on *Last 3 years*, Minimum Variance (Sharpe 1.05) and
  Maximum Sharpe (1.04) beat SPY (0.89), and Maximum Sharpe grew faster (19.9% against 18.7% a year). Three years are too
  short to call this skill.
- **Strategies did reduce losses.** In the crash of February and March 2020, SPY lost 33.7%, Maximum Sharpe 4.0% and Minimum
  Variance 7.2%.
- **Protection depends on the crisis.** From January to October 2022 every strategy lost 20% to 25%, about as
  much as SPY (24.5%). In the bond fall from
  August 2020, SPY gained 35.6% while Minimum Variance lost 14.6%.
- **Trading has a price.** Maximum Sharpe replaced 259% of the portfolio a year and lost 0.281% a year to costs; 60/40 lost 0.033%.

## 7. Limits of these findings

- One historical path, in which US equities mostly rose. That favours SPY.
- The nine ETFs were chosen today, knowing that they survived.
- Costs are a flat 10 basis points. Taxes and market impact are ignored.
- The 11 series in the forecast test are related to each other, so they are not 11 independent proofs.
- Monthly macro figures are older than the market data: unemployment is the October 2026 value.
