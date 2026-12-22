# Predictive analytics and efficient frontier (compact Stage 06)

Three questions, three simple models. All choices were written into `config/predictive.yaml` **before** any result
was calculated.

| Question | Model | Short answer |
|---|---|---|
| How volatile will the next month be? | EWMA, compared with 63-day historical volatility | EWMA misses by 4.39 points on average, the baseline by 4.69. Better, but not by a statistically certain margin |
| Can the daily loss limit (VaR) be trusted? | 252-day historical VaR, tested on 2,994 days | The 95% limit roughly holds. The 99% limit is broken about 1.5 times as often as it should be |
| Which mixes had the best return for their risk? | Mean-variance frontier | A hindsight picture, useful for teaching and comparison, not a forecast |

**Data:** daily total returns of the nine ETFs and the two reference portfolios EW9 and 60/40. The six strategies have
no forecasts, because their history starts in 2015 and leaves no data to warm up the models.

## 1. Volatility forecasts

### What each model does

**Historical volatility (baseline).** Standard deviation of the last 63 daily returns, × √252. Every day counts the
same, and a shock disappears suddenly after 63 days. It equals the existing `Rolling Volatility (63D)` measure.

**EWMA, lambda 0.94.** An *exponentially weighted moving average* of squared returns:

> new variance = 0.94 × old variance + 0.06 × (today's return)²

Recent days count most, and old shocks fade gradually. After 11 days a shock has lost about half of its weight. 0.94 is the
published RiskMetrics value for daily data. It was not tuned here, so it cannot be overfitted to this data.

**Why these two?** Both are widely used, can be explained in a minute, and need no extra software.

### How they were tested

1. Stand at the close of 2015-01-02 and use only returns up to that day.
2. Predict the annualised volatility of the **next 21 sessions** (about a month).
3. Wait 21 sessions and measure what happened: √(252 × average squared return).
4. Move forward 21 sessions and repeat: **142 forecasts per series**, 2015-01-05 to 2026-11-11.

The test periods do not overlap. With overlapping periods, one shock would be counted up to 21 times and the results
would look more certain than they are. The last 12 sessions are not used because a full 21-day period is missing.

### Results (volatility points, lower is better)

| Series | MAE EWMA | MAE baseline | RMSE EWMA | RMSE baseline |
|---|---|---|---|---|
| SPY | 5.55 | 5.99 | 9.44 | 10.29 |
| QQQ | 6.52 | 7.18 | 10.15 | 11.18 |
| IWM | 5.77 | 6.00 | 9.61 | 10.27 |
| EFA | 4.87 | 5.20 | 8.71 | 9.16 |
| EEM | 5.75 | 6.08 | 9.37 | 9.79 |
| TLT | 2.94 | 3.12 | 4.75 | 5.45 |
| IEF | 1.37 | 1.40 | 2.04 | 2.15 |
| GLD | 3.92 | 3.94 | 5.72 | 5.90 |
| VNQ | 5.11 | 5.57 | 9.60 | 10.66 |
| EW9 | 3.33 | 3.63 | 6.08 | 6.47 |
| 60/40 | 3.16 | 3.42 | 5.36 | 5.79 |
| **All, pooled** | **4.39** | **4.69** | **7.78** | **8.39** |

**MAE** is the typical miss. **RMSE** punishes large misses more.

**How sure can we be?**
- EWMA has the lower MAE and RMSE for all 11 series. The pooled MAE is also lower for each of the 21 possible start days, and
  without February to May 2020.
- The gain is small (6% lower MAE, 7% lower RMSE). EWMA was closer in only about half of the single SPY forecasts (53.5%).
- A paired test gives t = -1.3 across all series and no value beyond ±2 for any single one. **The advantage is consistent
  but not statistically proven.** The 11 series move together, so they are not 11 independent confirmations.
- Both models react to a crash, they do not foresee it. For the 21 sessions from 2020-03-09 EWMA predicted 35% for SPY and
  91% happened. In the next period it predicted far too much.

## 2. VaR coverage

**What it does.** For each day, take the 252 returns *before* it and find the 5th (or 1st) percentile. That is the loss
limit for the day. A **breach** is a return below the limit. A good 95% VaR is broken on 5% of days, a 99% VaR on 1%.

**Kupiec test.** Is the breach count plausible if the true rate were 5% (or 1%)? A p-value below 0.05 says: probably not.

| Series | 95%: breaches (rate) | p-value | 99%: breaches (rate) | p-value |
|---|---|---|---|---|
| SPY | 159 (5.31%) | 0.440 | 52 (1.74%) | **0.000** |
| QQQ | 166 (5.54%) | 0.179 | 54 (1.80%) | **0.000** |
| IWM | 166 (5.54%) | 0.179 | 43 (1.44%) | **0.024** |
| EFA | 168 (5.61%) | 0.132 | 50 (1.67%) | **0.001** |
| EEM | 175 (5.85%) | **0.039** | 47 (1.57%) | **0.004** |
| TLT | 176 (5.88%) | **0.032** | 41 (1.37%) | 0.054 |
| IEF | 168 (5.61%) | 0.132 | 46 (1.54%) | **0.006** |
| GLD | 164 (5.48%) | 0.237 | 42 (1.40%) | **0.037** |
| VNQ | 164 (5.48%) | 0.237 | 42 (1.40%) | **0.037** |
| EW9 | 179 (5.98%) | **0.017** | 41 (1.37%) | 0.054 |
| 60/40 | 183 (6.11%) | **0.007** | 42 (1.40%) | **0.037** |

**Reading the table.** The 95% limit passes for 7 of 11 series. The 99% limit fails for 9 of 11, always because losses were
*more* frequent than promised. Two reasons:
- The 1st percentile of 252 days rests on two or three observations.
- The limit adapts slowly. For SPY a breach followed a breach 16% of the time, against 5% on other days. There were 29
  breaches in 2018 and 2 in 2023. Kupiec counts breaches but does not see this clustering.

## 3. Efficient frontier

**What it does.** For 25 levels of average return, find the mix of ETFs with the lowest volatility. The curve of these mixes
is the efficient frontier.

| Setting | Value |
|---|---|
| Rules | No short positions, fully invested, at most 40% per ETF (as in the backtest) |
| Average return | Mean daily return in the window × 252 |
| Covariance | Ledoit-Wolf shrinkage, which pulls extreme estimates towards a simpler, steadier structure |
| Windows | Reporting period (2015-01-02 to 2026-11-30) and last three years (2023-12-01 to 2026-11-30) |

| Window | Portfolio | Average return | Volatility | Sharpe | Main weights |
|---|---|---|---|---|---|
| Reporting | Minimum variance | 5.48% | 7.54% | 0.45 | IEF 40%, SPY 21%, TLT 18%, GLD 14%, EFA 7% |
| Reporting | Maximum Sharpe | 14.45% | 14.42% | 0.86 | QQQ 40%, GLD 40%, SPY 20% |
| Last 3 years | Minimum variance | 7.96% | 7.86% | 0.48 | IEF 40%, TLT 26%, SPY 24%, GLD 8%, VNQ 3% |
| Last 3 years | Maximum Sharpe | 19.59% | 14.78% | 1.04 | SPY 40%, GLD 40%, QQQ 14%, EFA 3%, VNQ 3% |

### In-sample is not out-of-sample

The frontier is **in-sample**: it uses the returns of the same years it describes, so it knows the winners. Nobody could have
held the maximum-Sharpe mix on purpose in 2015. The Stage 05 strategies are **out-of-sample**: each month they used only past
data and paid trading costs.

| Reporting period | Sharpe |
|---|---|
| Maximum Sharpe, in-sample (hindsight) | 0.86 |
| Maximum Sharpe strategy, out-of-sample after costs | 0.58 |

The difference is the price of not knowing the future. In Power BI the `Basis` column keeps the two apart and must be visible
in every frontier chart.

**A point that looks impossible.** In the last three years the Minimum Variance *strategy* lies above the frontier (13.0%
return at 8.4% volatility). That is not an error. The frontier shows mixes with *fixed* weights, while the strategy changed its
weights every month.

## 4. Protection against look-ahead

- Forecasts and limits use returns up to the previous close. A test multiplies all later returns by ten and confirms that
  earlier forecasts do not change.
- SQL tests 300 and 301 recalculate the baseline, the realised volatility and every VaR value independently.
- Lambda, windows and horizon are published standards or were already used in this project. Nothing was tuned on the results.
- One limitation remains: the nine ETFs themselves were chosen with today's knowledge.

## 5. Limitations

1. One history, 142 forecasts per series. Small differences cannot be proven.
2. Squared daily returns are a rough measure of true volatility.
3. The baseline uses the sample standard deviation, EWMA and the target use squared returns. For daily data the difference is
   negligible.
4. The evaluation starts on 2015-01-05, but forecasts are labelled with the first day of the period they describe.
5. No forecasts for strategies, and no forecast of returns. Returns are much harder to predict than volatility.
6. Average returns in the frontier are very uncertain. Small changes move the weights a lot; compare the two windows.

## 6. Repeat it

```powershell
.\.venv\Scripts\python.exe scripts\run_stage06.py all
```

The frontier compares with the strategies of Stage 05, so run Stages 04 and 05 first.
