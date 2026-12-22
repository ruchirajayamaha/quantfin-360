# Walk-forward backtest results (Stage 05)

**Common inception at the close of 2015-01-02; performance measured from 2015-01-05 to 2026-11-30**
(2,994 sessions) for every series. Monthly rebalancing on 36-month estimation windows, trades one
session after each signal, 10 bp one-way costs (the initial 10 bp formation cost is charged in each
strategy's first return), long-only (spec: [BACKTEST_SPEC.md](BACKTEST_SPEC.md)).

**Cost disclosure:** strategy returns are **net of costs**; **SPY is a cost-free market-index
benchmark** (buy-and-hold total return, no transaction costs), so comparisons slightly favour SPY by
each strategy's cost drag (last column of the performance table). Metrics follow
[METRIC_DEFINITIONS.md](METRIC_DEFINITIONS.md).
Figures come from `backtest.strategy_metric` / `backtest.strategy_stress_result`. They are
historical simulations, not forecasts or investment advice.

**Overfitting control:** the strategy set, estimation window, rebalancing, costs and caps were fixed
in the roadmap and `config/project.yaml` before the backtest was run; no parameter was tuned on these
results.

## Performance

| Strategy | CAGR | Volatility | Sharpe | Sortino | Max drawdown | Beta | VaR 95% | ES 95% | Turnover / yr | Cost drag / yr |
|---|---|---|---|---|---|---|---|---|---|---|
| S6040 60/40 | 8.49% | 10.35% | 0.64 | 0.90 | −21.2% | 0.57 | −0.99% | −1.56% | 0.30 | 0.03% |
| SEW Equal weight | 8.11% | 12.15% | 0.53 | 0.74 | −26.1% | 0.62 | −1.15% | −1.80% | 0.40 | 0.04% |
| SIV Inverse volatility | 6.99% | 9.90% | 0.52 | 0.73 | −24.0% | 0.47 | −0.96% | −1.46% | 0.39 | 0.04% |
| SMV Minimum variance | 5.88% | 7.53% | 0.52 | 0.73 | −22.4% | 0.23 | −0.75% | −1.10% | 0.56 | 0.06% |
| SMS Maximum Sharpe (shrinkage) | 8.33% | 11.22% | 0.58 | 0.83 | −24.2% | 0.43 | −1.12% | −1.68% | 2.59 | 0.28% |
| SRP Risk parity | 5.94% | 8.74% | 0.47 | 0.65 | −23.9% | 0.35 | −0.86% | −1.29% | 0.39 | 0.04% |
| SPY (cost-free benchmark) | 13.13% | 17.62% | 0.67 | 0.94 | −33.7% | 1.00 | −1.66% | −2.68% | — | — |

## Stress episodes (found from the data)

Total return from the close of the peak to the close of the trough.

| Episode | Peak → trough | SPY | S6040 | SEW | SIV | SMV | SMS | SRP |
|---|---|---|---|---|---|---|---|---|
| EQ1 | 2015-07-20 → 2016-02-11 | −13.0% | −5.0% | −8.1% | −5.9% | +1.2% | −2.6% | −2.6% |
| EQ2 | 2018-01-26 → 2018-02-08 | −10.1% | −6.6% | −7.5% | −6.4% | −4.8% | −5.8% | −5.5% |
| EQ3 | 2018-09-20 → 2018-12-24 | −19.3% | −10.5% | −10.5% | −7.5% | −3.8% | −8.4% | −5.2% |
| EQ4 | 2020-02-19 → 2020-03-23 | −33.7% | −18.7% | −22.0% | −15.9% | −7.2% | −4.0% | −11.1% |
| EQ5 | 2022-01-03 → 2022-10-12 | −24.5% | −20.7% | −25.0% | −22.6% | −19.8% | −22.8% | −21.7% |
| EQ6 | 2025-02-19 → 2025-04-08 | −18.8% | −10.6% | −10.9% | −8.8% | −3.6% | −11.8% | −7.5% |
| EQ7 | 2026-10-06 → 2026-11-20 (not recovered) | −11.5% | −5.8% | −8.4% | −5.8% | −2.2% | −9.7% | −5.1% |
| RT1 (IEF) | 2020-08-04 → 2023-10-19 (not recovered) | +35.6% | +8.7% | +0.2% | −7.1% | −14.6% | −6.1% | −13.6% |

## Observations (descriptive)

1. **No diversified strategy beat SPY on a risk-adjusted basis** over this period (Sharpe 0.47-0.64 vs
   0.67), a period dominated by strong US large-cap equity returns. 60/40 came closest.
2. **Diversification cut equity drawdowns sharply** in most equity stress episodes (e.g. COVID: SPY
   −33.7% vs −4.0% for maximum Sharpe and −7.2% for minimum variance).
3. **2022 was the exception:** stocks and bonds fell together, so every strategy lost 20-25%,
   close to SPY. Strategies that rely on bonds as a hedge offered little protection.
4. **The long rate shock (2020-2023) hurt the bond-heavy strategies most** (minimum variance −14.6%,
   risk parity −13.6%) while SPY rose.
5. **Costs matter for the active optimiser:** maximum Sharpe turns over ~2.6× a year (0.28% a year
   drag at 10 bp) versus 0.3-0.6× for the others.
6. **The 40% cap shapes the optimised portfolios:** it binds at every rebalance for minimum variance
   (IEF) and at 134 of 143 for maximum Sharpe; risk parity never reaches it.

Average target weights over the 143 rebalances (IEF / SPY / QQQ / GLD / TLT): minimum variance
40% / 22% / 0% / 16% / 14%; maximum Sharpe 26% / 23% / 23% / 16% / 10%; risk parity 30% / 8% / 7% /
13% / 15%; inverse volatility 24% / 10% / 8% / 11% / 11%.

7. **Daily-data caveat (I-4):** the estimators use daily returns, which can understate the correlation of
   EFA and EEM with US assets (non-synchronous market closes); the optimised strategies may therefore
   rate them as slightly better diversifiers than they are at monthly horizons.

## Common-inception convention

All strategy comparisons and the SPY benchmark share the common inception close of 2015-01-02,
so performance is measured identically from 2015-01-05 to 2026-11-30 (2,994 trading sessions)
with each strategy's initial 10 bp formation cost recorded in its first return.

## Diagnostics

- 858 optimisations (6 strategies × 143 signals): all succeeded, no fallbacks; all 143 minimum-variance
  solutions are exact active-set optima (KKT conditions to 1e-9).
- Ledoit-Wolf shrinkage intensity 0.009-0.056; Bayes-Stein φ 0.39-0.81 (means shrunk 39-81% toward
  the minimum-variance mean).
- Risk parity: risk contributions equal to within 1e-6 at every rebalance.
