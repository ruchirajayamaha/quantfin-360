# DAX measures (Stages 09, 06, 10 and final refinement)

**Model:** `powerbi/QUANTFIN360.pbip` · **Home table:** Returns · **106 measures:** 94 visible in 10 display
folders, 12 hidden helpers · **Definitions:** [METRIC_DEFINITIONS.md](../methodology/METRIC_DEFINITIONS.md) ·
**Proof:** [DAX_VALIDATION.md](DAX_VALIDATION.md)

Folders 8 and 9 were added by the compact Stage 06; the models behind them are explained in
[PREDICTIVE_METHODS.md](../methodology/PREDICTIVE_METHODS.md). Folder 10 was added in Stage 10 and serves the report pages
([VISUAL_DATA_MAPPING.md](VISUAL_DATA_MAPPING.md)).

The DAX printed here is copied from the saved model by script, and a test fails if the two ever differ.
All example numbers come from the running model.

![Asset Risk Contribution DAX measure](../../assets/screenshots/11_dax_risk_contribution.jpg)

## 1. Read this first

### What a measure is

A **measure** is a formula that Power BI recalculates for every cell of a visual. Nothing is stored. The
answer depends on the **filter context**: the filters that apply to that one cell.

> Example: a table with Series Name on rows and a Year slicer set to 2022. The cell in the SPY row has
> the filter context *"Series = SPY, Year = 2022"*. `Total Return` then sees only 251 rows of the Returns
> table and gives **-18.18%**. The TLT row sees 251 other rows and gives **-31.23%**. Same formula,
> different context.

### Six functions that do most of the work

| Function | In plain English |
|---|---|
| `CALCULATE ( x, filter )` | "Work out x, but change the filters first" |
| `VAR … RETURN` | Store a step under a name, then use it. A `VAR` is calculated once, where it is written |
| `PRODUCTX ( table, expression )` | Go row by row and multiply. Needed because returns compound |
| `ADDCOLUMNS ( SUMMARIZE ( Returns, 'Date'[Date] ), … )` | Build a temporary table with one row per day |
| `KEEPFILTERS ( … )` | Add a filter *on top of* the user's slicers instead of replacing them |
| `DIVIDE ( a, b )` | Like a / b, but returns blank when b is zero |

### The slicer rules, in one place

| Situation | What the measures do |
|---|---|
| One series | Calculate |
| No series, or several in one cell (for example a total row) | **Blank.** Returns of different investments must not be multiplied together |
| Date slicer | Only days inside the selection count |
| Analysis Window or Stress Period slicer | Its dates are added as a filter, combined (AND) with the date slicer |
| Two windows or two stress periods together | **Blank**, because they overlap or have gaps |
| Any strategy in the comparison | **Every** series starts on 2015-01-05, the common inception |
| Asset slicer | Splits weights and contributions; does not change series performance |
| Forecast measures for a strategy | Blank; `Forecast Status` says that only ETFs and reference portfolios have forecasts |
| Nothing left after filtering | Blank, and `Selection Status` says why |

**Common inception example.** SPY alone: `Total Return` = 653.55% (from 2012). SPY next to the strategies:
333.00% (from 2015-01-05). Both are right; only the second is a fair comparison with a strategy that
started in 2015. Put `Period Shown` on every page so the reader sees which one it is.

### How to create any measure by hand

1. Table view or Report view → select the **Returns** table → **New measure**.
2. Type the formula in the formula bar. `Shift+Enter` starts a new line. Press `Enter` or ✓.
3. **Measure tools** → set the format (for example Percentage, 2 decimals).
4. **Model view** → select the measure → Properties → fill in **Description** and **Display folder**.
5. Test it in **DAX query view** against a number you can check another way.

## 2. Inventory

| Folder | Measure | What it tells you |
|---|---|---|
| 1 Performance | **Daily Return** | Return of one series on one day. Blank when several days are in context. |
| 1 Performance | **Total Return** | Compounded return over the selected period. Strategies are net of trading costs. |
| 1 Performance | **Cumulative Return** | Running compounded return from the first selected day up to the date on the axis. Counts every session in between, even if the axis shows only some days. |
| 1 Performance | **CAGR** | Compound annual growth rate on a 252-session year. Read with care for periods shorter than one year. |
| 1 Performance | **Average Annual Return** | Arithmetic mean daily return x 252. Asset return contributions add up to this figure. |
| 1 Performance | **Growth of $10,000** | Value of 10,000 USD invested at the start of the selected period, up to the date on the axis. |
| 2 Risk | **Annualized Volatility** | Sample standard deviation of daily returns x square root of 252. |
| 2 Risk | **Sharpe Ratio** | Average daily return above the T-bill rate divided by its standard deviation, annualised. |
| 2 Risk | **Sortino Ratio** | Like Sharpe, but divides by downside deviation, so only days below the T-bill rate count as risk. |
| 2 Risk | **Maximum Drawdown** | Largest fall from a previous high within the selected period (zero or negative). Works month by month so it stays fast on daily data. |
| 2 Risk | **Historical VaR 95%** | Daily return that was undercut on only 5% of days (a negative number). Based on history, not a forecast. |
| 2 Risk | **Historical VaR 99%** | Daily return that was undercut on only 1% of days (a negative number). Based on history, not a forecast. |
| 2 Risk | **Expected Shortfall 95%** | Average daily return on the days at or below the 95% VaR: how bad the bad days were. |
| 2 Risk | **Expected Shortfall 99%** | Average daily return on the days at or below the 99% VaR: how bad the bad days were. |
| 3 Benchmark Comparison | **Benchmark Return** | SPY total return on exactly the same dates as the selected series. SPY carries no trading costs. |
| 3 Benchmark Comparison | **Excess Return vs Benchmark** | Total return minus SPY total return over the same dates (active return). |
| 3 Benchmark Comparison | **Excess CAGR vs Benchmark** | CAGR minus SPY CAGR over the same dates. |
| 3 Benchmark Comparison | **Beta vs Benchmark** | Sensitivity to SPY: 1 moves with the market, 0.5 half as much, below 0 opposite. |
| 3 Benchmark Comparison | **Correlation with Benchmark** | How consistently the series moves with SPY, from -1 to 1. |
| 3 Benchmark Comparison | **Tracking Error** | Annualised standard deviation of the daily difference from SPY. |
| 3 Benchmark Comparison | **Information Ratio** | Average annual return difference from SPY divided by tracking error. Blank for SPY itself. |
| 4 Rolling and Time Intelligence | **MTD Return** | Compounded return from the start of the calendar month to the as-of date (never before the common inception). |
| 4 Rolling and Time Intelligence | **QTD Return** | Compounded return from the start of the calendar quarter to the as-of date (never before the common inception). |
| 4 Rolling and Time Intelligence | **YTD Return** | Compounded return from the start of the calendar year to the as-of date (never before the common inception). |
| 4 Rolling and Time Intelligence | **Rolling Return (252D)** | Compounded return of the last 252 sessions (about one year). Blank until 252 returns exist. |
| 4 Rolling and Time Intelligence | **Rolling Volatility (63D)** | Annualised volatility of the last 63 sessions (about one quarter). Blank until 63 returns exist. |
| 4 Rolling and Time Intelligence | **Rolling Volatility (252D)** | Annualised volatility of the last 252 sessions (about one year). Blank until 252 returns exist. |
| 4 Rolling and Time Intelligence | **Rolling Beta (63D)** | Beta to SPY over the last 63 sessions (about one quarter). Blank until 63 returns exist. |
| 4 Rolling and Time Intelligence | **Rolling Beta (252D)** | Beta to SPY over the last 252 sessions (about one year). Blank until 252 returns exist. |
| 5 Portfolio | **Portfolio Weight** | Share of the portfolio held in the selected assets: latest month-end holding for strategies, fixed weight for reference portfolios. Blank for single ETFs. |
| 5 Portfolio | **Strategy Target Weight** | Weight the strategy decided on at its latest signal date in the period (traded the next session). |
| 5 Portfolio | **Asset Return Contribution** | Weight x average annual return of each asset. Adds up to the portfolio's Average Annual Return. Reference portfolios only. |
| 5 Portfolio | **Asset Risk Contribution** | Part of the portfolio's annualised volatility caused by each asset. Adds up to Annualized Volatility. Reference portfolios only. |
| 5 Portfolio | **Asset Risk Share** | Asset risk contribution as a share of total portfolio volatility. Adds up to 100%. Reference portfolios only. |
| 5 Portfolio | **Strategy Expected Risk Share** | Share of risk each asset was expected to cause when the strategy set its latest target weights. |
| 6 Trading Costs | **Total Turnover** | Sum of traded weights in the period. 100% means the portfolio value was traded once; includes the initial purchase. Strategies only. |
| 6 Trading Costs | **Annualized Turnover** | Turnover per 252-session year. Strategies only. |
| 6 Trading Costs | **Total Transaction Costs** | Sum of trading costs as a share of portfolio value (10 basis points per unit of turnover). Strategies only. |
| 6 Trading Costs | **Annual Cost Drag** | CAGR before costs minus CAGR after costs. Strategies only. |
| 7 Selection Info | **Trading Sessions** | Number of daily returns behind the result. |
| 7 Selection Info | **Period Shown** | First and last return date and number of sessions actually used. Put this next to every comparison. |
| 7 Selection Info | **Selection Status** | Explains why results are blank, or returns OK. |
| 8 Predictive Analytics | **Forecast Volatility** | Volatility predicted for the next 21 sessions by the selected model. Over several forecasts: their average. |
| 8 Predictive Analytics | **Realized Volatility (Next 21D)** | Volatility that actually occurred in the 21 sessions after the forecast was made. |
| 8 Predictive Analytics | **Forecast MAE** | Mean absolute error: the typical size of a forecast miss, in volatility points. Lower is better. |
| 8 Predictive Analytics | **Forecast RMSE** | Root mean squared error: like MAE, but large misses count more. Lower is better. |
| 8 Predictive Analytics | **Forecast Bias** | Average forecast minus realized volatility. Positive means the model predicted too much risk. |
| 8 Predictive Analytics | **VaR Forecast 95%** | Loss limit for one day, calculated from the 252 returns before it. Expected to be broken on 5% of days. Blank when several days are in context. |
| 8 Predictive Analytics | **VaR Breaches 95%** | Number of days with a return below the 95% VaR forecast. Zero when tested but never broken, blank when not tested. |
| 8 Predictive Analytics | **VaR Breach Rate 95%** | Share of tested days with a breach. A well-calibrated 95% VaR gives about 5%. |
| 8 Predictive Analytics | **Kupiec p-Value 95%** | Probability of a breach count at least this unusual if the true rate were 5%. Below 0.05: the VaR is probably miscalibrated. |
| 8 Predictive Analytics | **VaR Forecast 99%** | Loss limit for one day, calculated from the 252 returns before it. Expected to be broken on 1% of days. Blank when several days are in context. |
| 8 Predictive Analytics | **VaR Breaches 99%** | Number of days with a return below the 99% VaR forecast. Zero when tested but never broken, blank when not tested. |
| 8 Predictive Analytics | **VaR Breach Rate 99%** | Share of tested days with a breach. A well-calibrated 99% VaR gives about 1%. |
| 8 Predictive Analytics | **Kupiec p-Value 99%** | Probability of a breach count at least this unusual if the true rate were 1%. Below 0.05: the VaR is probably miscalibrated. |
| 8 Predictive Analytics | **Forecast Status** | Explains blank forecast results: wrong selection, no model chosen, or a series without forecasts. |
| 9 Efficient Frontier | **Frontier Average Return** | Average annual return of one point on the frontier chart. In-sample points are illustrative, not forecasts. |
| 9 Efficient Frontier | **Frontier Volatility** | Annualised volatility of one point on the frontier chart. |
| 9 Efficient Frontier | **Frontier Sharpe Ratio** | Average return above the T-bill rate per unit of volatility for one point on the frontier chart. |
| 9 Efficient Frontier | **Frontier Weight** | Weight of the selected assets in one frontier portfolio (at most 40% per ETF). Blank for single ETFs and strategies. |
| 10 Dashboard Display | **Benchmark Growth of $10,000** | Value of 10,000 USD in SPY over the same dates as the selected series. Use next to Growth of $10,000. |
| 10 Dashboard Display | **Pairwise Correlation** | Correlation of two ETFs for one analysis window (calculated in Python). Blank unless one pair and one window are in context. |
| 10 Dashboard Display | **Macro Value** | Latest value of one macro series that was already published on the last selected day. |
| 10 Dashboard Display | **Macro Change (1Y)** | Change of the macro value against the value known one year earlier, in the unit of the series. |
| 10 Dashboard Display | **Macro Observation** | Date of the observation behind Macro Value (the period it describes). |
| 10 Dashboard Display | **Comparison Period** | Dates used when several series are compared on one page, including the common inception. |
| 10 Dashboard Display | **Data Coverage** | First and last day of return data in the model, independent of the filters. |
| 10 Dashboard Display | **Title Growth** | Dynamic chart title: growth of the selected series against SPY. |
| 10 Dashboard Display | **Title Risk** | Dynamic chart title: rolling volatility of the selected series. |
| 10 Dashboard Display | **Title Forecast** | Dynamic chart title: volatility forecast for the next 21 sessions against what happened. |
| 10 Dashboard Display | **Portfolio Type Note** | Says whether the selection is a fixed-weight reference portfolio or a simulated trading strategy. |
| 10 Dashboard Display | **Return Contribution Note** | Explains the return contribution chart, including why it is blank for strategies. |
| 10 Dashboard Display | **Risk Share Note** | Explains which kind of risk share is shown for the selection. |
| 10 Dashboard Display | **Drawdown** | How far the series is below its highest value so far, on the last day of the axis point (zero or negative). |
| 10 Dashboard Display | **EWMA Forecast** | Volatility forecast of the EWMA model, whatever model is selected. For charts that show both models. |
| 10 Dashboard Display | **Baseline Forecast** | Volatility forecast of the 63-day historical baseline, whatever model is selected. For charts that show both models. |
| 10 Dashboard Display | **VaR Test Result 95%** | Reads the Kupiec test in words: OK, too many breaches or too few breaches (95% limit, 5% significance). |
| 10 Dashboard Display | **VaR Test Result 99%** | Reads the Kupiec test in words: OK, too many breaches or too few breaches (99% limit, 5% significance). |
| 10 Dashboard Display | **Selected Name** | Name of the selected series for headings and tooltips. |
| 10 Dashboard Display | **Header Info** | Header line of every page: period in use, or the reason why results are blank, plus data coverage. |
| 10 Dashboard Display | **Header Info (Comparison)** | Header line of pages that compare several series over the same dates. |
| 10 Dashboard Display | **Risk Share Shown** | Share of risk by asset: realized share for reference portfolios, expected share at the latest rebalance for strategies. Blank for single ETFs. |
| 10 Dashboard Display | **Frontier Info** | Header line of the optimization page: which dates the optimizer used. |
| 10 Dashboard Display | **Risk Table Note** | Subtitle of the risk comparison table: the dates shared by all rows and the sign convention. |
| 10 Dashboard Display | **Excess Return (pp)** | Difference between the portfolio's and SPY's total return, in percentage points. |
| 10 Dashboard Display | **Forecast MAE (pts)** | Forecast MAE in volatility points (a 15% forecast against 20% realized is 5 points). |
| 10 Dashboard Display | **Forecast RMSE (pts)** | Forecast RMSE in volatility points. |
| 10 Dashboard Display | **Insight ETF** | Page 1: what $10,000 became in the selected ETF and where it ranks among the nine ETFs. |
| 10 Dashboard Display | **Insight Portfolio** | Page 2: final value of $10,000 in the portfolio and in SPY, and the volatility trade-off. |
| 10 Dashboard Display | **Insight Risk** | Page 3: the asset with the largest share of risk, next to its weight. |
| 10 Dashboard Display | **Insight Forecast** | Page 4: forecast error of both models for the selected series. |
| 10 Dashboard Display | **Insight Frontier** | Page 5: best in-sample Sharpe ratio against the walk-forward Maximum Sharpe strategy over the same dates. |
| 10 Dashboard Display | **Insight Strategy** | Page 6: Sharpe rank of the selected strategy among the six strategies and SPY, and its final value. |
| 10 Dashboard Display | **Stress Info** | Tooltip of the stress table: which series fell, from when to when, how far, and whether it recovered. |
| Helpers | **Valid Selection** | TRUE when exactly one series and at most one analysis window and one stress period apply. Guards every result against combining unrelated returns. |
| Helpers | **Common Inception** | First strategy return date (2015-01-05) when any strategy is part of the comparison, otherwise blank. Keeps strategies, portfolios and ETFs on the same start date. |
| Helpers | **Period Start** | Latest of: selected window start, day after the selected stress peak, common inception. Blank = no restriction. |
| Helpers | **Period End** | Earliest of: selected window end, selected stress trough. Blank = no restriction. |
| Helpers | **As-Of Date** | Last date with a return in the current context and period. Rolling and to-date measures look back from here. |
| Helpers | **As-Of Session** | Trading-day number of the as-of date (1 = 2012-01-03). |
| Helpers | **Base Return** | Sum of Returns[Return]. Only used inside iterators, where one series and one date are in context. |
| Helpers | **Base Benchmark Return** | SPY daily return for the date in context, whichever series is selected. |
| Helpers | **Base Risk-Free Return** | T-bill daily return for the date in context. |
| Helpers | **Base Compound Return** | Compounded return of the rows in context, without the period rules. |
| Helpers | **Base Volatility** | Annualised sample standard deviation of the rows in context, without the period rules. Needs at least two returns. |
| Helpers | **Base Beta** | Covariance with SPY divided by the variance of SPY for the dates in context, without the period rules. |

## 3. Helpers (hidden)

Helpers keep the rules in one place. Report users do not see them. Each visible measure is then short: *check
the selection, apply the period, calculate*.

### Valid Selection, Common Inception, Period Start, Period End

**Business purpose.** Guarantee that every number in the report follows the same slicer rules.

**Formula.** Period = from max(window start, stress peak + 1, common inception) to min(window end, stress trough).

**DAX**

```dax
Valid Selection =
HASONEVALUE ( Series[Series Key] )
    && NOT ( ISFILTERED ( 'Analysis Window' ) && NOT HASONEVALUE ( 'Analysis Window'[Window Code] ) )
    && NOT ( ISFILTERED ( 'Stress Period' ) && NOT HASONEVALUE ( 'Stress Period'[Stress Code] ) )
```

```dax
Common Inception =
IF (
    NOT ISEMPTY ( FILTER ( ALLSELECTED ( Series ), Series[Series Type] = "Strategy" ) ),
    CALCULATE ( MIN ( Returns[Date] ), REMOVEFILTERS ( ), Series[Series Type] = "Strategy" )
)
```

```dax
Period Start =
VAR WindowStart = IF ( ISFILTERED ( 'Analysis Window' ), MIN ( 'Analysis Window'[Window Start] ) )
VAR StressStart = IF ( ISFILTERED ( 'Stress Period' ), MIN ( 'Stress Period'[Peak Date] ) + 1 )
RETURN
    MAXX ( { WindowStart, StressStart, [Common Inception] }, [Value] )
```

```dax
Period End =
VAR WindowEnd = IF ( ISFILTERED ( 'Analysis Window' ), MAX ( 'Analysis Window'[Window End] ) )
VAR StressEnd = IF ( ISFILTERED ( 'Stress Period' ), MAX ( 'Stress Period'[Trough Date] ) )
RETURN
    MINX ( FILTER ( { WindowEnd, StressEnd }, NOT ISBLANK ( [Value] ) ), [Value] )
```

**How it works**

- `HASONEVALUE` is true when exactly one series is left in the filter context.
- `ISFILTERED ( 'Analysis Window' )` asks whether the user touched that slicer. Untouched means no restriction.
- `ALLSELECTED ( Series )` means *all series the user selected for the visual*, not just the one in this row. That is how a SPY row knows a strategy is in the same table.
- A stress period runs from the close of the peak day, so the first return that counts is the day after: `Peak Date + 1`.
- `MAXX ( { a, b, c }, [Value] )` takes the largest of a small list and ignores blanks.
- **Never call these helpers inside `SUMX` or `ADDCOLUMNS`.** Inside an iterator, `ALLSELECTED` can see a different selection. The measures read them once, before iterating.

**Filter context and example.** Window = Reporting (2015-01-02 to 2026-11-30), stress = EQ5 (2022 fall) and months April to June give 2022-04-01 to 2022-06-30, 62 sessions: the overlap of all three.

**Build it yourself.** Create `Valid Selection` first with only the `HASONEVALUE` line. Put it in a table with Series Name: each row shows True and the total shows False.


### As-Of Date and As-Of Session

**Business purpose.** Find the day that rolling and to-date measures look back from.

**Formula.** Last date with a return in the current cell.

**DAX**

```dax
As-Of Date =
CALCULATE ( MAX ( Returns[Date] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
```

```dax
As-Of Session =
VAR AsOf = [As-Of Date]
RETURN
    CALCULATE ( MAX ( 'Date'[Trading Day Index] ), REMOVEFILTERS ( 'Date' ), 'Date'[Date] = AsOf )
```

**How it works**

- `MAX ( Returns[Date] )` respects the cell: for the row 2020-Q1 it is 2020-03-31.
- The second measure converts the date into a trading-day number (2012-01-03 = 1), so 'the last 63 sessions' is simple subtraction.

**Filter context and example.** On a weekend there is no return, so both are blank and the rolling measures are blank too.

**Build it yourself.** Create it as `MAX ( Returns[Date] )` and place it next to Year-Quarter.


### Base measures

**Business purpose.** Small building blocks used by several visible measures, so each formula exists once.

**Formula.** Daily values for one series and one date, plus compounding, volatility and beta for whatever rows are in context.

**DAX**

```dax
Base Return =
SUM ( Returns[Return] )
```

```dax
Base Benchmark Return =
CALCULATE ( [Base Return], REMOVEFILTERS ( Series ), Series[Is Benchmark] = TRUE () )
```

```dax
Base Risk-Free Return =
SUM ( 'Risk-Free Rate'[Risk-Free Daily Return] )
```

```dax
Base Compound Return =
IF ( NOT ISEMPTY ( Returns ), PRODUCTX ( Returns, 1 + Returns[Return] ) - 1 )
```

```dax
Base Volatility =
IF ( COUNTROWS ( Returns ) >= 2, STDEVX.S ( Returns, Returns[Return] ) * SQRT ( 252 ) )
```

```dax
Base Beta =
VAR Pairs =
    ADDCOLUMNS (
        SUMMARIZE ( Returns, 'Date'[Date] ),
        "@Series", [Base Return],
        "@Benchmark", [Base Benchmark Return]
    )
VAR MeanSeries = AVERAGEX ( Pairs, [@Series] )
VAR MeanBenchmark = AVERAGEX ( Pairs, [@Benchmark] )
VAR Covariation = SUMX ( Pairs, ( [@Series] - MeanSeries ) * ( [@Benchmark] - MeanBenchmark ) )
VAR BenchmarkVariation = SUMX ( Pairs, ( [@Benchmark] - MeanBenchmark ) ^ 2 )
RETURN
    DIVIDE ( Covariation, BenchmarkVariation )
```

**How it works**

- `SUM ( Returns[Return] )` is safe here only because the calling iterator leaves exactly one row.
- `Base Benchmark Return` removes the Series filter and replaces it with SPY, but keeps the date.
- `Base Compound Return` checks `ISEMPTY` first; otherwise no data would give blank - 1 = -100%.
- `STDEVX.S` returns *not a number* for one row, so volatility needs at least two.
- `Base Beta` is explained under Beta vs Benchmark.

**Filter context and example.** `Base Return` in a total row would add up thousands of returns. It is hidden for that reason.

**Build it yourself.** Create `Base Return` and `Base Benchmark Return`, then compare them by date for TLT.


## 4. Performance

### Daily Return

**Business purpose.** Show what an investment did on one day.

**Formula.** r = return of the day, dividends included; strategies after costs.

**DAX**

```dax
Daily Return =
IF (
    [Valid Selection] && HASONEVALUE ( 'Date'[Date] ),
    CALCULATE ( [Base Return], KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

**How it works**

- Blank unless exactly one date is in context, because daily returns must not be added up.
- `KEEPFILTERS ( DATESBETWEEN ( … ) )` adds the period rule on top of the slicers. The same line appears in most measures.

**Filter context and example.** SPY on 2020-03-23 = -2.56%. In a monthly row it is blank; use `Total Return` there.

**Build it yourself.** Use `SUM ( Returns[Return] )` with Date and Series Name in a table, then add the two checks.


### Total Return

**Business purpose.** The headline question: how much did the investment gain or lose over the period?

**Formula.** (1 + r₁) × (1 + r₂) × … × (1 + r_N) - 1

**DAX**

```dax
Total Return =
IF (
    [Valid Selection],
    CALCULATE ( [Base Compound Return], KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

**How it works**

- `PRODUCTX ( Returns, 1 + Returns[Return] )` multiplies the growth of every day.
- Subtracting 1 turns growth (1.18) into a return (18%).
- `CALCULATE` applies the period before multiplying.

**Filter context and example.** 2020: SPY = 18.33%. Adding the same 253 daily returns would give 22.47%, which is wrong, because it ignores that losses and gains build on a changing amount.

**Build it yourself.** One line is enough to start:

```dax
My Total Return = PRODUCTX ( Returns, 1 + Returns[Return] ) - 1
```

With SPY and Year 2020 you should get 18.33%. Then clear the Series slicer and see why the guard is needed.


### Cumulative Return and Growth of $10,000

**Business purpose.** Draw the classic growth chart that shows the path, not just the end point.

**Formula.** Product of (1 + r) from the first selected day to the date on the axis, minus 1. Growth = 10,000 × (1 + cumulative return).

**DAX**

```dax
Cumulative Return =
VAR AsOf = [As-Of Date]
VAR FirstSelected = CALCULATE ( MIN ( 'Date'[Date] ), ALLSELECTED ( 'Date' ) )
VAR StartDate = MAX ( FirstSelected, [Period Start] )
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( AsOf ),
        CALCULATE (
            [Base Compound Return],
            REMOVEFILTERS ( 'Date' ),
            'Date'[Date] >= StartDate && 'Date'[Date] <= AsOf
        )
    )
```

```dax
Growth of $10,000 =
VAR Growth = [Cumulative Return]
RETURN
    IF ( NOT ISBLANK ( Growth ), 10000 * ( 1 + Growth ) )
```

**How it works**

- `AsOf` is the last day of the current axis point.
- `ALLSELECTED ( 'Date' )` finds where the user's date selection starts.
- `REMOVEFILTERS ( 'Date' )` forgets the axis point; the next line then keeps all days from the start to `AsOf`.
- If the axis shows only month-end days, every session in between is still compounded.

**Filter context and example.** Year slicer 2022, SPY: January -5.27%, June -19.98%, December -18.18%. The last point equals Total Return for 2022. 10,000 USD in SPY on the first day of 2012 was worth 24,238 USD at the end of March 2020.

**Build it yourself.** Start without the period rule:

```dax
My Cumulative Return =
VAR AsOf = MAX ( Returns[Date] )
VAR FirstDay = CALCULATE ( MIN ( 'Date'[Date] ), ALLSELECTED ( 'Date' ) )
RETURN
    CALCULATE (
        PRODUCTX ( Returns, 1 + Returns[Return] ) - 1,
        REMOVEFILTERS ( 'Date' ),
        'Date'[Date] >= FirstDay && 'Date'[Date] <= AsOf
    )
```



### CAGR

**Business purpose.** Compare periods of different length with one yearly growth rate.

**Formula.** (1 + total return) ^ (252 / N) - 1, with N = trading sessions.

**DAX**

```dax
CAGR =
VAR Sessions = [Trading Sessions]
RETURN
    IF ( Sessions > 0, POWER ( 1 + [Total Return], 252 / Sessions ) - 1 )
```

**How it works**

- `Trading Sessions` gives N.
- `POWER ( x, 252 / N )` takes the N/252-year root.
- `Sessions > 0` prevents division by zero.

**Filter context and example.** From 2015-01-05: SPY 13.13% a year, Risk Parity 5.94%. For the 23-session COVID window it gives -98.90% for SPY: mathematically right, practically meaningless. Use Total Return for periods under a year.

**Build it yourself.** Create it from `My Total Return`:

```dax
My CAGR =
VAR Sessions = COUNTROWS ( Returns )
RETURN IF ( Sessions > 0, POWER ( 1 + [My Total Return], 252 / Sessions ) - 1 )
```



### Average Annual Return

**Business purpose.** Show the simple yearly average that return contributions add up to.

**Formula.** mean(r) × 252

**DAX**

```dax
Average Annual Return =
IF (
    [Valid Selection],
    CALCULATE ( AVERAGE ( Returns[Return] ) * 252, KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

**How it works**

- An ordinary average, scaled to a year.

**Filter context and example.** From 2015-01-05 EW9 = 8.78%, the sum of its nine `Asset Return Contribution` values.

**Build it yourself.** `AVERAGE ( Returns[Return] ) * 252`, formatted as a percentage.


## 5. Risk

### Annualized Volatility

**Business purpose.** The standard measure of how much returns jump around.

**Formula.** stdev(r) × √252 (sample standard deviation)

**DAX**

```dax
Annualized Volatility =
IF (
    [Valid Selection],
    CALCULATE ( [Base Volatility], KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

**How it works**

- `STDEVX.S` divides by N - 1 because the data is a sample.
- `√252` converts daily to yearly: variance grows with time, so its square root grows with √time.

**Filter context and example.** From 2015-01-05: SPY 17.62%, Minimum Variance 7.53%. In 2020 SPY's volatility was 33.40%.

**Build it yourself.** Simple version:

```dax
My Volatility = STDEVX.S ( Returns, Returns[Return] ) * SQRT ( 252 )
```



### Sharpe Ratio

**Business purpose.** Return earned per unit of risk, after subtracting what cash would have paid.

**Formula.** mean(r - rf) / stdev(r - rf) × √252

**DAX**

```dax
Sharpe Ratio =
IF (
    [Valid Selection],
    VAR Excess =
        CALCULATETABLE (
            ADDCOLUMNS (
                SUMMARIZE ( Returns, 'Date'[Date] ),
                "@Excess", [Base Return] - [Base Risk-Free Return]
            ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    RETURN
        IF (
            COUNTROWS ( Excess ) >= 2,
            DIVIDE ( AVERAGEX ( Excess, [@Excess] ), STDEVX.S ( Excess, [@Excess] ) ) * SQRT ( 252 )
        )
)
```

**How it works**

- `SUMMARIZE ( Returns, 'Date'[Date] )` gives one row per day.
- `ADDCOLUMNS` adds that day's excess return: the series minus the T-bill.
- The Risk-Free Rate table shares the Date dimension, so each day finds its own rate.
- `DIVIDE` returns blank if the deviation is zero.

**Filter context and example.** From 2015-01-05: SPY 0.67, 60/40 0.64, Maximum Sharpe 0.58, Risk Parity 0.47. A lower-risk strategy does not automatically have a better Sharpe.

**Build it yourself.** Build the daily table first in DAX query view with `EVALUATE ADDCOLUMNS ( … )` to see it, then wrap it in the ratio.


### Sortino Ratio

**Business purpose.** Like Sharpe, but only counts harmful movement.

**Formula.** mean(r - rf) × 252 / ( √mean( min(r - rf, 0)² ) × √252 )

**DAX**

```dax
Sortino Ratio =
IF (
    [Valid Selection],
    VAR Excess =
        CALCULATETABLE (
            ADDCOLUMNS (
                SUMMARIZE ( Returns, 'Date'[Date] ),
                "@Excess", [Base Return] - [Base Risk-Free Return]
            ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    VAR DownsideDeviation = SQRT ( AVERAGEX ( Excess, MIN ( [@Excess], 0 ) ^ 2 ) ) * SQRT ( 252 )
    RETURN
        DIVIDE ( AVERAGEX ( Excess, [@Excess] ) * 252, DownsideDeviation )
)
```

**How it works**

- `MIN ( [@Excess], 0 )` keeps losses and turns gains into zero.
- All days stay in the average, including the zeros.

**Filter context and example.** From 2015-01-05: SPY 0.94, Risk Parity 0.65.

**Build it yourself.** Copy Sharpe and replace the standard deviation with the downside deviation.


### Maximum Drawdown

**Business purpose.** The worst loss an investor would have lived through, from a high point to the next low.

**Formula.** min over time of ( wealth / highest wealth so far - 1 )

**DAX**

```dax
Maximum Drawdown =
IF (
    [Valid Selection],
    VAR Daily =
        CALCULATETABLE (
            SELECTCOLUMNS (
                Returns,
                "@Day", Returns[Date],
                "@Month", EOMONTH ( Returns[Date], 0 ),
                "@Growth", 1 + Returns[Return]
            ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    // Step 1: growth and highest point inside each month
    VAR Monthly =
        ADDCOLUMNS (
            DISTINCT ( SELECTCOLUMNS ( Daily, "@M", [@Month] ) ),
            "@MonthGrowth",
                VAR ThisMonth = [@M]
                RETURN PRODUCTX ( FILTER ( Daily, [@Month] = ThisMonth ), [@Growth] ),
            "@MonthHigh",
                VAR ThisMonth = [@M]
                VAR Days = FILTER ( Daily, [@Month] = ThisMonth )
                RETURN
                    MAXX (
                        Days,
                        VAR ThisDay = [@Day]
                        RETURN PRODUCTX ( FILTER ( Days, [@Day] <= ThisDay ), [@Growth] )
                    )
        )
    // Step 2: wealth at the start of each month (1 before the first return)
    VAR WithOpen =
        ADDCOLUMNS (
            Monthly,
            "@Open",
                VAR ThisMonth = [@M]
                RETURN COALESCE ( PRODUCTX ( FILTER ( Monthly, [@M] < ThisMonth ), [@MonthGrowth] ), 1 )
        )
    // Step 3: highest wealth reached before each month
    VAR WithPeak =
        ADDCOLUMNS (
            WithOpen,
            "@Peak",
                VAR ThisMonth = [@M]
                RETURN MAX ( 1, MAXX ( FILTER ( WithOpen, [@M] < ThisMonth ), [@Open] * [@MonthHigh] ) )
        )
    // Step 4: worst fall below the running peak, day by day
    RETURN
        MINX (
            WithPeak,
            VAR ThisMonth = [@M]
            VAR OpenWealth = [@Open]
            VAR EarlierPeak = [@Peak]
            VAR Days = FILTER ( Daily, [@Month] = ThisMonth )
            VAR Wealth =
                ADDCOLUMNS (
                    Days,
                    "@Wealth",
                        VAR ThisDay = [@Day]
                        RETURN OpenWealth * PRODUCTX ( FILTER ( Days, [@Day] <= ThisDay ), [@Growth] )
                )
            RETURN
                MINX (
                    Wealth,
                    VAR ThisDay = [@Day]
                    VAR PeakSoFar = MAX ( EarlierPeak, MAXX ( FILTER ( Wealth, [@Day] <= ThisDay ), [@Wealth] ) )
                    RETURN DIVIDE ( [@Wealth], PeakSoFar ) - 1
                )
        )
)
```

**How it works**

- Wealth is the running product of (1 + r); it starts at 1.
- The simple version compares each day with all earlier days: 3,749 × 3,749 comparisons, 2.2 seconds per series.
- This version first summarises each month (its growth and its highest point). Each day is then compared with earlier *months* and the days of its own month. Same result, about 0.1 seconds.
- Steps 1 to 4 are commented in the code.

**Filter context and example.** SPY from 2015-01-05 = -33.72%, Minimum Variance = -22.43%. In the EQ4 stress period: -33.72% and -12.32%. With a date slicer, the previous high is searched only inside the selection.

**Build it yourself.** Write the short version. It is correct, only slower:

```dax
My Max Drawdown =
VAR Daily = SELECTCOLUMNS ( Returns, "@Day", Returns[Date], "@Growth", 1 + Returns[Return] )
VAR Wealth =
    ADDCOLUMNS ( Daily, "@Wealth", VAR ThisDay = [@Day] RETURN PRODUCTX ( FILTER ( Daily, [@Day] <= ThisDay ), [@Growth] ) )
RETURN
    MINX (
        Wealth,
        VAR ThisDay = [@Day]
        VAR PeakSoFar = MAX ( 1, MAXX ( FILTER ( Wealth, [@Day] <= ThisDay ), [@Wealth] ) )
        RETURN DIVIDE ( [@Wealth], PeakSoFar ) - 1
    )
```



### Historical VaR 95% and 99%

**Business purpose.** A loss threshold for normal bad days, used in risk reports and limits.

**Formula.** The 5th (or 1st) percentile of daily returns. Reported as a negative return.

**DAX**

```dax
Historical VaR 95% =
IF (
    [Valid Selection],
    CALCULATE (
        IF ( NOT ISEMPTY ( Returns ), PERCENTILEX.INC ( Returns, Returns[Return], 0.05 ) ),
        KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
    )
)
```

```dax
Historical VaR 99% =
IF (
    [Valid Selection],
    CALCULATE (
        IF ( NOT ISEMPTY ( Returns ), PERCENTILEX.INC ( Returns, Returns[Return], 0.01 ) ),
        KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
    )
)
```

**How it works**

- `PERCENTILEX.INC` sorts the returns and interpolates between neighbours, the same rule as Excel's PERCENTILE.INC.
- `ISEMPTY` makes the result blank when no returns are left.

**Filter context and example.** SPY from 2015-01-05 = -1.66%: on about 19 of 20 days SPY did not lose more than that. In 2020: -3.15%.

**Build it yourself.** `PERCENTILEX.INC ( Returns, Returns[Return], 0.05 )`. Change 0.05 to 0.01 for 99%.


### Expected Shortfall 95% and 99%

**Business purpose.** The average loss on the worst days.

**Formula.** mean( r where r ≤ VaR )

**DAX**

```dax
Expected Shortfall 95% =
VAR ValueAtRisk = [Historical VaR 95%]
RETURN
    IF (
        NOT ISBLANK ( ValueAtRisk ),
        CALCULATE (
            AVERAGEX ( FILTER ( Returns, Returns[Return] <= ValueAtRisk ), Returns[Return] ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    )
```

```dax
Expected Shortfall 99% =
VAR ValueAtRisk = [Historical VaR 99%]
RETURN
    IF (
        NOT ISBLANK ( ValueAtRisk ),
        CALCULATE (
            AVERAGEX ( FILTER ( Returns, Returns[Return] <= ValueAtRisk ), Returns[Return] ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    )
```

**How it works**

- `VAR ValueAtRisk` is fixed before the filter, so it is the same for every row.
- `FILTER` keeps only days at or below it, and `AVERAGEX` averages them.

**Filter context and example.** SPY from 2015-01-05: VaR -1.66%, Expected Shortfall -2.68%.

**Build it yourself.** Create it from your VaR measure, storing VaR in a `VAR` first. Then move `[My VaR]` directly into `FILTER` and see the result change: inside the iterator it is recalculated for each row.


## 6. Benchmark comparison

The benchmark is SPY, always measured on **the same dates** as the selected series. SPY has no trading
costs, while strategies are shown after costs. The difference costs the strategies 0.03% to 0.28% a year.

### Benchmark Return, Excess Return and Excess CAGR

**Business purpose.** Did the portfolio beat simply buying the market?

**Formula.** Excess return = total return - SPY total return. Excess CAGR = CAGR - SPY CAGR.

**DAX**

```dax
Benchmark Return =
IF (
    [Valid Selection],
    VAR SeriesDates =
        CALCULATETABLE ( VALUES ( Returns[Date] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
    RETURN
        CALCULATE (
            [Base Compound Return],
            REMOVEFILTERS ( Series ),
            Series[Is Benchmark] = TRUE (),
            SeriesDates
        )
)
```

```dax
Excess Return vs Benchmark =
[Total Return] - [Benchmark Return]
```

```dax
Excess CAGR vs Benchmark =
VAR Sessions = [Trading Sessions]
RETURN
    IF (
        Sessions > 0,
        [CAGR] - ( POWER ( 1 + [Benchmark Return], 252 / Sessions ) - 1 )
    )
```

**How it works**

- `SeriesDates` is the list of days on which the selected series has a return.
- `REMOVEFILTERS ( Series )` plus `Is Benchmark = TRUE` swaps the series for SPY.
- Passing `SeriesDates` as a filter guarantees identical dates.

**Filter context and example.** From 2015-01-05: 60/40 returned 163.31%, SPY 333.00%, so excess return is -169.68 percentage points and excess CAGR -4.64%. In 2022 the B6040 portfolio beat SPY by 1.79 points.

**Build it yourself.** Create `CALCULATE ( [My Total Return], REMOVEFILTERS ( Series ), Series[Is Benchmark] = TRUE () )` and compare it with the real measure for a strategy without a date slicer. The simple one wrongly starts in 2012.


### Beta vs Benchmark

**Business purpose.** How strongly the investment reacts when the market moves.

**Formula.** covariance(r, SPY) / variance(SPY)

**DAX**

```dax
Beta vs Benchmark =
IF (
    [Valid Selection],
    CALCULATE ( [Base Beta], KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

**How it works**

- `Base Beta` builds one row per day with both returns.
- `Covariation` adds up how far both are from their averages on the same day.
- Dividing by SPY's own variation gives the slope. The usual N - 1 cancels, so it is left out.

**Filter context and example.** From 2015-01-05: 60/40 = 0.57, Minimum Variance = 0.23. If SPY falls 10%, 60/40 tends to fall about 5.7% from the market effect.

**Build it yourself.** Build the `Pairs` table in DAX query view for one month, check it by hand, then add the averages and sums.


### Correlation with Benchmark

**Business purpose.** How much diversification an investment adds.

**Formula.** covariance(r, SPY) / ( stdev(r) × stdev(SPY) )

**DAX**

```dax
Correlation with Benchmark =
IF (
    [Valid Selection],
    VAR Pairs =
        CALCULATETABLE (
            ADDCOLUMNS (
                SUMMARIZE ( Returns, 'Date'[Date] ),
                "@Series", [Base Return],
                "@Benchmark", [Base Benchmark Return]
            ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    VAR MeanSeries = AVERAGEX ( Pairs, [@Series] )
    VAR MeanBenchmark = AVERAGEX ( Pairs, [@Benchmark] )
    VAR Covariation = SUMX ( Pairs, ( [@Series] - MeanSeries ) * ( [@Benchmark] - MeanBenchmark ) )
    VAR SeriesVariation = SUMX ( Pairs, ( [@Series] - MeanSeries ) ^ 2 )
    VAR BenchmarkVariation = SUMX ( Pairs, ( [@Benchmark] - MeanBenchmark ) ^ 2 )
    RETURN
        DIVIDE ( Covariation, SQRT ( SeriesVariation * BenchmarkVariation ) )
)
```

**How it works**

- The same `Pairs` table as beta, divided by both variations.

**Filter context and example.** From 2015-01-05: 60/40 = 0.97, so it moves almost exactly with SPY although its risk is smaller. Minimum Variance = 0.54.

**Build it yourself.** Copy beta and change only the last line.


### Tracking Error and Information Ratio

**Business purpose.** How far a portfolio drifts from the benchmark, and whether that was rewarded.

**Formula.** TE = stdev(r - SPY) × √252. IR = mean(r - SPY) × 252 / TE.

**DAX**

```dax
Tracking Error =
IF (
    [Valid Selection],
    VAR Differences =
        CALCULATETABLE (
            ADDCOLUMNS (
                SUMMARIZE ( Returns, 'Date'[Date] ),
                "@Difference", [Base Return] - [Base Benchmark Return]
            ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    RETURN
        IF ( COUNTROWS ( Differences ) >= 2, STDEVX.S ( Differences, [@Difference] ) * SQRT ( 252 ) )
)
```

```dax
Information Ratio =
IF (
    [Valid Selection],
    VAR MeanDifference =
        CALCULATE (
            AVERAGEX (
                SUMMARIZE ( Returns, 'Date'[Date] ),
                [Base Return] - [Base Benchmark Return]
            ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    RETURN
        DIVIDE ( MeanDifference * 252, [Tracking Error] )
)
```

**How it works**

- Both use the daily difference from SPY.
- For SPY itself the difference is always 0, so `DIVIDE` returns blank instead of an error.

**Filter context and example.** From 2015-01-05: 60/40 has TE 8.08% and IR -0.64. A negative IR means the deviation cost return.

**Build it yourself.** Replace the excess over T-bills in Sharpe with the excess over SPY.


## 7. Rolling measures and time intelligence

### MTD, QTD and YTD Return

**Business purpose.** Report performance 'so far' this month, quarter or year.

**Formula.** Compounded return from the first day of the period to the as-of date.

**DAX**

```dax
MTD Return =
VAR AsOf = [As-Of Date]
VAR FirstAllowed = [Common Inception]
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( AsOf ),
        CALCULATE (
            CALCULATE (
                [Base Compound Return],
                FILTER ( DATESMTD ( 'Date'[Date] ), 'Date'[Date] >= FirstAllowed )
            ),
            'Date'[Date] = AsOf
        )
    )
```

```dax
QTD Return =
VAR AsOf = [As-Of Date]
VAR FirstAllowed = [Common Inception]
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( AsOf ),
        CALCULATE (
            CALCULATE (
                [Base Compound Return],
                FILTER ( DATESQTD ( 'Date'[Date] ), 'Date'[Date] >= FirstAllowed )
            ),
            'Date'[Date] = AsOf
        )
    )
```

```dax
YTD Return =
VAR AsOf = [As-Of Date]
VAR FirstAllowed = [Common Inception]
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( AsOf ),
        CALCULATE (
            CALCULATE (
                [Base Compound Return],
                FILTER ( DATESYTD ( 'Date'[Date] ), 'Date'[Date] >= FirstAllowed )
            ),
            'Date'[Date] = AsOf
        )
    )
```

**How it works**

- The outer `CALCULATE` sets the context to one day, the as-of date.
- `DATESYTD` then returns all days from 1 January to that day.
- The result is compounded, not added.
- `FirstAllowed` keeps every series at the common inception when strategies are compared.

**Filter context and example.** As of 2020-03-31 SPY: MTD -12.49%, QTD -19.45%, YTD -19.45%. As of a window's end, YTD still starts on 1 January, because that is what a reader expects.

**Build it yourself.** Simple version:

```dax
My YTD Return = CALCULATE ( PRODUCTX ( Returns, 1 + Returns[Return] ) - 1, DATESYTD ( 'Date'[Date] ) )
```



### Rolling Return, Volatility and Beta

**Business purpose.** Show how risk and return change over time, instead of one average that hides crises.

**Formula.** The same formulas, applied to the last 63 sessions (a quarter) or 252 sessions (a year).

**DAX**

```dax
Rolling Return (252D) =
VAR LastSession = [As-Of Session]
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( LastSession ),
        CALCULATE (
            IF ( COUNTROWS ( Returns ) = 252, [Base Compound Return] ),
            REMOVEFILTERS ( 'Date' ),
            'Date'[Trading Day Index] > LastSession - 252 && 'Date'[Trading Day Index] <= LastSession
        )
    )
```

```dax
Rolling Volatility (63D) =
VAR LastSession = [As-Of Session]
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( LastSession ),
        CALCULATE (
            IF ( COUNTROWS ( Returns ) = 63, [Base Volatility] ),
            REMOVEFILTERS ( 'Date' ),
            'Date'[Trading Day Index] > LastSession - 63 && 'Date'[Trading Day Index] <= LastSession
        )
    )
```

```dax
Rolling Volatility (252D) =
VAR LastSession = [As-Of Session]
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( LastSession ),
        CALCULATE (
            IF ( COUNTROWS ( Returns ) = 252, [Base Volatility] ),
            REMOVEFILTERS ( 'Date' ),
            'Date'[Trading Day Index] > LastSession - 252 && 'Date'[Trading Day Index] <= LastSession
        )
    )
```

```dax
Rolling Beta (63D) =
VAR LastSession = [As-Of Session]
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( LastSession ),
        CALCULATE (
            IF ( COUNTROWS ( Returns ) = 63, [Base Beta] ),
            REMOVEFILTERS ( 'Date' ),
            'Date'[Trading Day Index] > LastSession - 63 && 'Date'[Trading Day Index] <= LastSession
        )
    )
```

```dax
Rolling Beta (252D) =
VAR LastSession = [As-Of Session]
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( LastSession ),
        CALCULATE (
            IF ( COUNTROWS ( Returns ) = 252, [Base Beta] ),
            REMOVEFILTERS ( 'Date' ),
            'Date'[Trading Day Index] > LastSession - 252 && 'Date'[Trading Day Index] <= LastSession
        )
    )
```

**How it works**

- `LastSession` is the trading-day number of the axis point.
- `REMOVEFILTERS ( 'Date' )` allows looking back before the visible period.
- `> LastSession - 63 && <= LastSession` keeps exactly 63 sessions.
- `COUNTROWS ( Returns ) = 63` leaves the start blank until enough history exists.

**Filter context and example.** End of March 2020, SPY: 63-day volatility 54.43%, 252-day 29.14%. The short window reacts faster. TLT's 63-day beta was -0.34: bonds rose while shares fell. For strategies, 252-day values start about a year after 2015-01-05.

**Build it yourself.** Start from the volatility measure, add the index filter, and place it on a Month End axis. For long periods use months: full daily lines take several seconds per series.


## 8. Portfolio

### Portfolio Weight and Strategy Target Weight

**Business purpose.** What does the portfolio hold, and what did the strategy decide to hold?

**Formula.** Weight = asset value / portfolio value.

**DAX**

```dax
Portfolio Weight =
VAR PortfolioType = SELECTEDVALUE ( Series[Series Type] )
VAR LastMonthEnd =
    CALCULATE ( MAX ( 'Strategy Month-End Weights'[Date] ), REMOVEFILTERS ( Asset ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
RETURN
    IF (
        [Valid Selection],
        SWITCH (
            PortfolioType,
            "Strategy",
                CALCULATE (
                    SUM ( 'Strategy Month-End Weights'[Weight] ),
                    'Strategy Month-End Weights'[Date] = LastMonthEnd
                ),
            "Reference portfolio", SUM ( 'Reference Portfolio Weights'[Weight] )
        )
    )
```

```dax
Strategy Target Weight =
VAR LastSignal =
    CALCULATE ( MAX ( 'Strategy Target Weights'[Signal Date] ), REMOVEFILTERS ( Asset ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( LastSignal ),
        CALCULATE (
            SUM ( 'Strategy Target Weights'[Target Weight] ),
            'Strategy Target Weights'[Signal Date] = LastSignal
        )
    )
```

**How it works**

- Strategies: the latest month-end holding in the period. Reference portfolios: their fixed weight.
- Weights add up across assets but never across dates, so one date is picked first.
- `REMOVEFILTERS ( Asset )` makes every asset use the same date.
- Target weights are dated on the signal day; trading happens the next session, and holdings then drift with prices.

**Filter context and example.** With no date filter, Risk Parity held 28.97% IEF and 8.98% SPY at the end of November 2026. Asset Class on rows gives subtotals that add to 100%.

**Build it yourself.** Create `SUM ( 'Strategy Month-End Weights'[Weight] )` without choosing a date. You get 14,300% for a strategy: 143 month-ends added together. That is why the date is picked first.


### Asset Return Contribution

**Business purpose.** Which holding produced the return?

**Formula.** weight × mean(asset return) × 252. The sum equals the portfolio's Average Annual Return.

**DAX**

```dax
Asset Return Contribution =
VAR Period = DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] )
RETURN
    IF (
        [Valid Selection] && SELECTEDVALUE ( Series[Series Type] ) = "Reference portfolio",
        SUMX (
            VALUES ( Asset[Asset Key] ),
            VAR ThisAsset = Asset[Asset Key]
            VAR AssetWeight = CALCULATE ( SUM ( 'Reference Portfolio Weights'[Weight] ) )
            VAR AssetAnnualReturn =
                CALCULATE (
                    AVERAGE ( Returns[Return] ) * 252,
                    REMOVEFILTERS ( Series ),
                    Series[Series Key] = ThisAsset,
                    KEEPFILTERS ( Period )
                )
            RETURN AssetWeight * AssetAnnualReturn
        )
    )
```

**How it works**

- `SUMX ( VALUES ( Asset[Asset Key] ), … )` handles one asset at a time, then adds them.
- ETF returns are stored under Series. Series keys 1 to 9 equal the asset keys, so `Series[Series Key] = ThisAsset` finds them.
- `Period` is read before the loop, so every asset uses the same dates.

**Filter context and example.** 60/40 over the full history: SPY contributes 8.98% and IEF 0.58% a year.

**Build it yourself.** Do one asset by hand: 0.6 × SPY's Average Annual Return.


### Asset Risk Contribution and Asset Risk Share

**Business purpose.** Which holding causes the risk? Often a very different answer from the weights.

**Formula.** weight × covariance(asset, portfolio) / stdev(portfolio) × √252. The sum equals portfolio volatility.

**DAX**

```dax
Asset Risk Contribution =
VAR Period = DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] )
RETURN
    IF (
        [Valid Selection] && SELECTEDVALUE ( Series[Series Type] ) = "Reference portfolio",
        SUMX (
            VALUES ( Asset[Asset Key] ),
            VAR ThisAsset = Asset[Asset Key]
            VAR AssetWeight = CALCULATE ( SUM ( 'Reference Portfolio Weights'[Weight] ) )
            VAR Pairs =
                CALCULATETABLE (
                    ADDCOLUMNS (
                        SUMMARIZE ( Returns, 'Date'[Date] ),
                        "@Portfolio", [Base Return],
                        "@Asset", CALCULATE ( [Base Return], REMOVEFILTERS ( Series ), Series[Series Key] = ThisAsset )
                    ),
                    KEEPFILTERS ( Period )
                )
            VAR MeanPortfolio = AVERAGEX ( Pairs, [@Portfolio] )
            VAR MeanAsset = AVERAGEX ( Pairs, [@Asset] )
            VAR Covariation = SUMX ( Pairs, ( [@Portfolio] - MeanPortfolio ) * ( [@Asset] - MeanAsset ) )
            VAR PortfolioVariation = SUMX ( Pairs, ( [@Portfolio] - MeanPortfolio ) ^ 2 )
            RETURN
                DIVIDE ( AssetWeight * Covariation, SQRT ( PortfolioVariation * ( COUNTROWS ( Pairs ) - 1 ) ) ) * SQRT ( 252 )
        )
    )
```

```dax
Asset Risk Share =
DIVIDE ( [Asset Risk Contribution], [Annualized Volatility] )
```

**How it works**

- For each asset, `Pairs` holds the daily return of the portfolio and of the asset.
- An asset adds risk when it moves together with the portfolio.
- The share divides by portfolio volatility, so all shares total 100%.

**Filter context and example.** 60/40 over the full history: SPY is 60% of the money but **97.8%** of the risk. The two contributions, 9.63% and 0.21%, add to the portfolio's volatility of 9.85%.

**Build it yourself.** Run the saved query *3 Risk contributions* in DAX query view, then remove one `VAR` at a time to see what each step returns.


### Strategy Expected Risk Share

**Business purpose.** Check whether a strategy did what it was designed to do.

**Formula.** Risk share from the optimiser at the signal date (calculated in Python, stored in the model).

**DAX**

```dax
Strategy Expected Risk Share =
VAR LastSignal =
    CALCULATE ( MAX ( 'Strategy Target Weights'[Signal Date] ), REMOVEFILTERS ( Asset ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( LastSignal ),
        CALCULATE (
            SUM ( 'Strategy Target Weights'[Ex-Ante Risk Contribution] ),
            'Strategy Target Weights'[Signal Date] = LastSignal
        )
    )
```

**How it works**

- Picks the latest signal date, then reads the stored value.

**Filter context and example.** Risk Parity shows 11.1% for each of the nine ETFs: equal risk, as designed.

**Build it yourself.** Same pattern as Strategy Target Weight with another column.


## 9. Trading costs

Strategies only; blank for ETFs and reference portfolios.

### Turnover and costs

**Business purpose.** Show how much a strategy trades and what that costs the investor.

**Formula.** Turnover = sum of absolute weight changes. Cost = 0.10% × turnover. Cost drag = CAGR before costs - CAGR after costs.

**DAX**

```dax
Total Turnover =
IF (
    [Valid Selection],
    CALCULATE ( SUM ( Returns[Turnover] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

```dax
Annualized Turnover =
DIVIDE ( [Total Turnover], [Trading Sessions] ) * 252
```

```dax
Total Transaction Costs =
IF (
    [Valid Selection],
    CALCULATE ( SUM ( Returns[Transaction Cost] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

```dax
Annual Cost Drag =
VAR Sessions = [Trading Sessions]
VAR GrossGrowth =
    CALCULATE ( PRODUCTX ( Returns, 1 + Returns[Gross Return] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
RETURN
    IF (
        NOT ISBLANK ( [Total Turnover] ),
        POWER ( GrossGrowth, 252 / Sessions ) - 1 - [CAGR]
    )
```

**How it works**

- Turnover and costs do add up over time, so `SUM` is right here.
- The first purchase counts as 100% turnover, in line with the common-inception rule.
- Cost drag compounds gross and net returns separately and compares them.

**Filter context and example.** Maximum Sharpe turns over 259% a year and loses 0.281% a year to costs. 60/40 turns over 30% and loses 0.033%.

**Build it yourself.** Start with `SUM ( Returns[Turnover] )`, then divide by `Trading Sessions` and multiply by 252.


## 10. Selection info

### Trading Sessions, Period Shown and Selection Status

**Business purpose.** Tell the reader what a number is based on, and why it is missing.

**Formula.** Text and counts, no finance.

**DAX**

```dax
Trading Sessions =
IF (
    [Valid Selection],
    CALCULATE ( COUNTROWS ( Returns ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

```dax
Period Shown =
VAR Sessions = [Trading Sessions]
VAR FirstDay = CALCULATE ( MIN ( Returns[Date] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
VAR LastDay = [As-Of Date]
RETURN
    IF (
        Sessions > 0,
        FORMAT ( FirstDay, "yyyy-mm-dd" ) & " to " & FORMAT ( LastDay, "yyyy-mm-dd" )
            & " (" & FORMAT ( Sessions, "#,0" ) & " sessions)"
    )
```

```dax
Selection Status =
SWITCH (
    TRUE (),
    ISEMPTY ( Series ), "No series matches the filters",
    NOT HASONEVALUE ( Series[Series Key] ), "Select one series (" & COUNTROWS ( Series ) & " in selection)",
    ISFILTERED ( 'Analysis Window' ) && NOT HASONEVALUE ( 'Analysis Window'[Window Code] ), "Select one analysis window",
    ISFILTERED ( 'Stress Period' ) && NOT HASONEVALUE ( 'Stress Period'[Stress Code] ), "Select one stress period",
    ISBLANK ( [Trading Sessions] ), "No returns in the selected period",
    "OK"
)
```

**How it works**

- `Period Shown` joins dates and the session count with `FORMAT` and `&`.
- `SWITCH ( TRUE (), … )` returns the text for the first condition that is true.

**Filter context and example.** Two ETFs selected: every result is blank and the status says "Select one series (2 in selection)". A strategy in 2013: "No returns in the selected period".

**Build it yourself.** Put `Selection Status` in a card and change the slicers.


## 11. Predictive analytics

ETFs and reference portfolios only. The forecasts are calculated in Python; DAX filters, averages and tests them.

### Forecast Volatility and Realized Volatility

**Business purpose.** Show the prediction next to what happened.

**Formula.** Stored forecast for the next 21 sessions; realized = √(252 × average squared return) of those sessions.

**DAX**

```dax
Forecast Volatility =
IF (
    [Valid Selection] && HASONEVALUE ( 'Forecast Model'[Model Code] ),
    CALCULATE ( AVERAGE ( 'Volatility Forecasts'[Forecast Value] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

```dax
Realized Volatility (Next 21D) =
IF (
    [Valid Selection],
    CALCULATE ( AVERAGE ( 'Volatility Forecasts'[Realized Value] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

**How it works**

- Each forecast is dated on the first day it describes, so a date slicer selects forecasts *for* that time.
- `HASONEVALUE ( 'Forecast Model'[Model Code] )` prevents averaging two models together.
- Over several forecasts the result is their average.

**Filter context and example.** SPY from 2020-03-09: EWMA forecast 34.93%, realized 90.91%.

**Build it yourself.** Put Date and both measures in a table with one series and one model.


### Forecast MAE, RMSE and Bias

**Business purpose.** Decide whether a forecast can be trusted.

**Formula.** MAE = average |forecast - realized|. RMSE = √ average (forecast - realized)². Bias = average (forecast - realized).

**DAX**

```dax
Forecast MAE =
IF (
    [Valid Selection] && HASONEVALUE ( 'Forecast Model'[Model Code] ),
    CALCULATE (
        AVERAGEX (
            'Volatility Forecasts',
            ABS ( 'Volatility Forecasts'[Forecast Value] - 'Volatility Forecasts'[Realized Value] )
        ),
        KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
    )
)
```

```dax
Forecast RMSE =
IF (
    [Valid Selection] && HASONEVALUE ( 'Forecast Model'[Model Code] ),
    VAR MeanSquaredError =
        CALCULATE (
            AVERAGEX (
                'Volatility Forecasts',
                ( 'Volatility Forecasts'[Forecast Value] - 'Volatility Forecasts'[Realized Value] ) ^ 2
            ),
            KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
        )
    RETURN
        IF ( NOT ISBLANK ( MeanSquaredError ), SQRT ( MeanSquaredError ) )
)
```

```dax
Forecast Bias =
IF (
    [Valid Selection] && HASONEVALUE ( 'Forecast Model'[Model Code] ),
    CALCULATE (
        AVERAGEX (
            'Volatility Forecasts',
            'Volatility Forecasts'[Forecast Value] - 'Volatility Forecasts'[Realized Value]
        ),
        KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
    )
)
```

**How it works**

- `AVERAGEX` goes through the forecasts one by one.
- `ABS` ignores the direction of a miss; squaring makes large misses count more.
- `SQRT ( BLANK () )` is 0 in DAX, so RMSE checks for blank first. Otherwise a missing result would look like a perfect forecast.

**Filter context and example.** SPY: EWMA MAE 5.55 points, baseline 5.99. Put the model on the axis to compare them.

**Build it yourself.** Start with `AVERAGEX` over the Volatility Forecasts table and `ABS` of the difference, without the guard, and see what happens when no model is selected.


### VaR Forecast, Breaches and Breach Rate

**Business purpose.** Check whether the daily loss limits kept their promise.

**Formula.** Breach = return below the limit set the day before. Rate = breaches / tested days.

**DAX**

```dax
VaR Forecast 95% =
IF (
    [Valid Selection] && HASONEVALUE ( 'Date'[Date] ),
    CALCULATE ( SUM ( 'VaR Backtest'[VaR 95% Value] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

```dax
VaR Forecast 99% =
IF (
    [Valid Selection] && HASONEVALUE ( 'Date'[Date] ),
    CALCULATE ( SUM ( 'VaR Backtest'[VaR 99% Value] ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
)
```

```dax
VaR Breaches 95% =
IF (
    [Valid Selection],
    CALCULATE (
        IF (
            NOT ISEMPTY ( 'VaR Backtest' ),
            COUNTROWS ( FILTER ( 'VaR Backtest', 'VaR Backtest'[Is Breach 95%] ) ) + 0
        ),
        KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
    )
)
```

```dax
VaR Breaches 99% =
IF (
    [Valid Selection],
    CALCULATE (
        IF (
            NOT ISEMPTY ( 'VaR Backtest' ),
            COUNTROWS ( FILTER ( 'VaR Backtest', 'VaR Backtest'[Is Breach 99%] ) ) + 0
        ),
        KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) )
    )
)
```

```dax
VaR Breach Rate 95% =
VAR TestedDays = CALCULATE ( COUNTROWS ( 'VaR Backtest' ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
RETURN
    DIVIDE ( [VaR Breaches 95%], TestedDays )
```

```dax
VaR Breach Rate 99% =
VAR TestedDays = CALCULATE ( COUNTROWS ( 'VaR Backtest' ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
RETURN
    DIVIDE ( [VaR Breaches 99%], TestedDays )
```

**How it works**

- `FILTER` keeps the breach days and `COUNTROWS` counts them.
- `+ 0` turns 'no rows' into 0, but only when there were tested days. Tested and never broken is 0; not tested is blank.

**Filter context and example.** SPY: 159 breaches of the 95% limit in 2,994 days (5.31%), 52 of the 99% limit (1.74%). In 2023 the 99% limit was never broken: 0.

**Build it yourself.** Count first, then divide with `DIVIDE`.


### Kupiec p-Value

**Business purpose.** Is the number of breaches bad luck or a bad model?

**Formula.** LR = 2 × (log-likelihood at the actual rate - log-likelihood at the promised rate), compared with a chi-square distribution.

**DAX**

```dax
Kupiec p-Value 95% =
VAR ExpectedRate = 0.05
VAR Breaches = [VaR Breaches 95%]
VAR TestedDays = CALCULATE ( COUNTROWS ( 'VaR Backtest' ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
VAR ActualRate = DIVIDE ( Breaches, TestedDays )
VAR LogIfExpected = Breaches * LN ( ExpectedRate ) + ( TestedDays - Breaches ) * LN ( 1 - ExpectedRate )
VAR LogIfActual =
    IF ( Breaches > 0, Breaches * LN ( ActualRate ) )
        + IF ( Breaches < TestedDays, ( TestedDays - Breaches ) * LN ( 1 - ActualRate ) )
RETURN
    IF (
        NOT ISBLANK ( Breaches ),
        CHISQ.DIST.RT ( MAX ( 2 * ( LogIfActual - LogIfExpected ), 0 ), 1 )
    )
```

```dax
Kupiec p-Value 99% =
VAR ExpectedRate = 0.01
VAR Breaches = [VaR Breaches 99%]
VAR TestedDays = CALCULATE ( COUNTROWS ( 'VaR Backtest' ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
VAR ActualRate = DIVIDE ( Breaches, TestedDays )
VAR LogIfExpected = Breaches * LN ( ExpectedRate ) + ( TestedDays - Breaches ) * LN ( 1 - ExpectedRate )
VAR LogIfActual =
    IF ( Breaches > 0, Breaches * LN ( ActualRate ) )
        + IF ( Breaches < TestedDays, ( TestedDays - Breaches ) * LN ( 1 - ActualRate ) )
RETURN
    IF (
        NOT ISBLANK ( Breaches ),
        CHISQ.DIST.RT ( MAX ( 2 * ( LogIfActual - LogIfExpected ), 0 ), 1 )
    )
```

**How it works**

- The likelihood says how well a breach rate explains the observed count.
- The `IF`s avoid the logarithm of zero when there are no breaches.
- `CHISQ.DIST.RT` turns the difference into a probability.

**Filter context and example.** SPY 95%: p = 0.44, no objection. SPY 99%: p = 0.0002, more breaches than promised.

**Build it yourself.** Build each `VAR` in DAX query view and return them one after another.


### Forecast Status

**Business purpose.** Explain blank forecast results.

**Formula.** Text only.

**DAX**

```dax
Forecast Status =
VAR Forecasts = CALCULATE ( COUNTROWS ( 'Volatility Forecasts' ), KEEPFILTERS ( DATESBETWEEN ( 'Date'[Date], [Period Start], [Period End] ) ) )
RETURN
    SWITCH (
        TRUE (),
        NOT [Valid Selection], [Selection Status],
        SELECTEDVALUE ( Series[Series Type] ) = "Strategy", "Forecasts cover ETFs and reference portfolios only",
        ISBLANK ( Forecasts ), "No forecast starts in the selected period",
        NOT HASONEVALUE ( 'Forecast Model'[Model Code] ), "Select one forecast model",
        "OK"
    )
```

**How it works**

- Reuses `Selection Status`, then checks for strategies, missing forecasts and the model choice.

**Filter context and example.** Risk Parity selected: 'Forecasts cover ETFs and reference portfolios only'.

**Build it yourself.** Place it in a card under the forecast chart.


## 12. Efficient frontier

Pre-calculated points. `Frontier Portfolio[Basis]` separates hindsight (in-sample) from real strategy results
(out-of-sample) and must be visible in every chart.

### Frontier measures

**Business purpose.** Draw the risk and return chart and show what each point holds.

**Formula.** Values from Python: minimum volatility for each level of average return, long-only, at most 40% per ETF.

**DAX**

```dax
Frontier Average Return =
IF (
    HASONEVALUE ( 'Frontier Portfolio'[Point Key] ),
    SUM ( 'Frontier Portfolio'[Average Return Value] )
)
```

```dax
Frontier Volatility =
IF (
    HASONEVALUE ( 'Frontier Portfolio'[Point Key] ),
    SUM ( 'Frontier Portfolio'[Volatility Value] )
)
```

```dax
Frontier Sharpe Ratio =
IF (
    HASONEVALUE ( 'Frontier Portfolio'[Point Key] ),
    SUM ( 'Frontier Portfolio'[Sharpe Ratio Value] )
)
```

```dax
Frontier Weight =
IF (
    HASONEVALUE ( 'Frontier Portfolio'[Point Key] ),
    SUM ( 'Frontier Weights'[Weight] )
)
```

**How it works**

- One point must be in context; otherwise returns of different portfolios would be added.
- Weights come from a separate table, linked by the point and the asset.

**Filter context and example.** Reporting period, Maximum Sharpe (in-sample): 14.45% return, 14.42% volatility, weights QQQ 40%, GLD 40%, SPY 20%.

**Build it yourself.** Scatter chart: volatility on X, average return on Y, Point Name as details, Point Type as legend, and a slicer for Estimation Window with one choice.


## 13. Dashboard display

Added for the report pages. They reuse the validated measures above; no new financial method is introduced.

### Drawdown and Benchmark Growth of $10,000

**Business purpose.** Draw the drawdown chart and put SPY next to a single selected portfolio.

**Formula.** Drawdown = value today / highest value so far - 1. The highest value includes the starting 100%.

**DAX**

```dax
Drawdown =
VAR AsOf = [As-Of Date]
VAR FirstSelected = CALCULATE ( MIN ( 'Date'[Date] ), ALLSELECTED ( 'Date' ) )
VAR StartDate = MAX ( FirstSelected, [Period Start] )
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( AsOf ),
        VAR Daily =
            CALCULATETABLE (
                SELECTCOLUMNS (
                    Returns,
                    "@Day", Returns[Date],
                    "@Month", EOMONTH ( Returns[Date], 0 ),
                    "@Growth", 1 + Returns[Return]
                ),
                REMOVEFILTERS ( 'Date' ),
                'Date'[Date] >= StartDate && 'Date'[Date] <= AsOf
            )
        VAR Monthly =
            ADDCOLUMNS (
                DISTINCT ( SELECTCOLUMNS ( Daily, "@M", [@Month] ) ),
                "@MonthGrowth",
                    VAR ThisMonth = [@M]
                    RETURN PRODUCTX ( FILTER ( Daily, [@Month] = ThisMonth ), [@Growth] ),
                "@MonthHigh",
                    VAR ThisMonth = [@M]
                    VAR Days = FILTER ( Daily, [@Month] = ThisMonth )
                    RETURN
                        MAXX (
                            Days,
                            VAR ThisDay = [@Day]
                            RETURN PRODUCTX ( FILTER ( Days, [@Day] <= ThisDay ), [@Growth] )
                        )
            )
        VAR Peaks =
            ADDCOLUMNS (
                Monthly,
                "@Peak",
                    VAR ThisMonth = [@M]
                    RETURN COALESCE ( PRODUCTX ( FILTER ( Monthly, [@M] < ThisMonth ), [@MonthGrowth] ), 1 ) * [@MonthHigh]
            )
        RETURN
            DIVIDE ( PRODUCTX ( Monthly, [@MonthGrowth] ), MAX ( 1, MAXX ( Peaks, [@Peak] ) ) ) - 1
    )
```

```dax
Benchmark Growth of $10,000 =
VAR AsOf = [As-Of Date]
VAR FirstSelected = CALCULATE ( MIN ( Returns[Date] ), ALLSELECTED ( 'Date' ) )
VAR StartDate = MAX ( FirstSelected, [Period Start] )
RETURN
    IF (
        [Valid Selection] && NOT ISBLANK ( AsOf ),
        10000
            * ( 1
                + CALCULATE (
                    [Base Compound Return],
                    REMOVEFILTERS ( Series ),
                    Series[Is Benchmark] = TRUE (),
                    REMOVEFILTERS ( 'Date' ),
                    'Date'[Date] >= StartDate && 'Date'[Date] <= AsOf
                ) )
    )
```

**How it works**

- The daily returns are grouped by month, so the engine compares about 140 months instead of 3,000 days.
- `@MonthHigh` is the highest point inside a month; `@Peak` is the highest point since the start.
- `MAX ( 1, ... )` covers a series that never rose above its starting value.
- The benchmark measure replaces the selected series with SPY but keeps the dates.

**Filter context and example.** 60/40 (reference): the deepest month-end drawdown is less deep than Maximum Drawdown (-21.02%), because the low was inside a month.

**Build it yourself.** Build the growth per month first in DAX query view, then add the monthly high and then the running peak.


### Fixed-model forecasts and test results in words

**Business purpose.** Show both models in one chart, and let readers see pass or fail without knowing the Kupiec test.

**Formula.** Result: p-value of 0.05 or more = OK, otherwise too many or too few breaches.

**DAX**

```dax
EWMA Forecast =
CALCULATE ( [Forecast Volatility], REMOVEFILTERS ( 'Forecast Model' ), 'Forecast Model'[Model Code] = "EWMA94" )
```

```dax
Baseline Forecast =
CALCULATE ( [Forecast Volatility], REMOVEFILTERS ( 'Forecast Model' ), 'Forecast Model'[Model Code] = "HIST63" )
```

```dax
VaR Test Result 95% =
VAR PValue = [Kupiec p-Value 95%]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( PValue ), BLANK (),
        PValue >= 0.05, "OK",
        [VaR Breach Rate 95%] > 0.05, "Too many",
        "Too few"
    )
```

```dax
VaR Test Result 99% =
VAR PValue = [Kupiec p-Value 99%]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( PValue ), BLANK (),
        PValue >= 0.05, "OK",
        [VaR Breach Rate 99%] > 0.01, "Too many",
        "Too few"
    )
```

**How it works**

- `REMOVEFILTERS ( 'Forecast Model' )` ignores the model slicer; the next filter fixes the model.
- `SWITCH ( TRUE (), ... )` returns the first text that applies.

**Filter context and example.** SPY: 95% = OK, 99% = Too many.

**Build it yourself.** Write the p-value measure in a table first, then translate it into words.


### Risk Share Shown

**Business purpose.** One chart for both kinds of portfolio.

**Formula.** Realized share for reference portfolios, expected share at the last rebalance for strategies.

**DAX**

```dax
Risk Share Shown =
SWITCH (
    SELECTEDVALUE ( Series[Series Type] ),
    "Reference portfolio", [Asset Risk Share],
    "Strategy", [Strategy Expected Risk Share]
)
```

**How it works**

- `SWITCH` on the series type picks the right measure.
- `Risk Share Note` says which one is shown, because they are different concepts.

**Filter context and example.** 60/40 (reference): SPY 97%. Risk Parity: 11.1% for each ETF.

**Build it yourself.** Combine two existing measures with `SWITCH ( SELECTEDVALUE ( Series[Series Type] ), ... )`.


### Heatmap and macro table

**Business purpose.** Feed the correlation heatmap and the macro table on page 1.

**Formula.** Values from Python (correlation) and FRED (macro). Change = value now - value known one year earlier.

**DAX**

```dax
Pairwise Correlation =
IF (
    HASONEVALUE ( 'Analysis Window'[Window Code] )
        && HASONEVALUE ( 'Correlation Matrix'[Row Ticker] )
        && HASONEVALUE ( 'Correlation Matrix'[Column Ticker] ),
    SUM ( 'Correlation Matrix'[Correlation] )
)
```

```dax
Macro Value =
VAR LastDay = MAX ( 'Macro Point-in-Time'[Date] )
RETURN
    IF (
        HASONEVALUE ( 'Macro Series'[Macro Series Key] ),
        CALCULATE ( SUM ( 'Macro Point-in-Time'[Value] ), 'Date'[Date] = LastDay )
    )
```

```dax
Macro Change (1Y) =
VAR LastDay = MAX ( 'Macro Point-in-Time'[Date] )
VAR YearAgo =
    CALCULATE (
        MAX ( 'Macro Point-in-Time'[Date] ),
        REMOVEFILTERS ( 'Date' ),
        'Date'[Date] <= EDATE ( LastDay, -12 )
    )
VAR ValueThen = CALCULATE ( SUM ( 'Macro Point-in-Time'[Value] ), REMOVEFILTERS ( 'Date' ), 'Date'[Date] = YearAgo )
RETURN
    IF ( NOT ISBLANK ( [Macro Value] ) && NOT ISBLANK ( YearAgo ), [Macro Value] - ValueThen )
```

```dax
Macro Observation =
VAR LastDay = MAX ( 'Macro Point-in-Time'[Date] )
RETURN
    IF (
        HASONEVALUE ( 'Macro Series'[Macro Series Key] ),
        CALCULATE ( MAX ( 'Macro Point-in-Time'[Observation Date] ), 'Date'[Date] = LastDay )
    )
```

**How it works**

- `HASONEVALUE` prevents adding correlations of several pairs or periods.
- The macro table holds what was already **published** on each day, so an old period never shows later revisions.
- The date of the observation is shown because some series are published weeks later.

**Filter context and example.** End of November 2026: 10-year yield 4.94%, +0.94 points in a year. Unemployment 4.10%, observed for October.

**Build it yourself.** Put Indicator and the three measures in a table and move the date slicer back to 2020.


### Header, titles and notes

**Business purpose.** Make the report explain itself: which dates, which portfolio, which definition, and why something is blank.

**Formula.** Text only.

**DAX**

```dax
Header Info =
VAR StatusText = [Selection Status]
RETURN
    IF ( StatusText = "OK", "Period shown: " & [Period Shown], "Please check the filters: " & StatusText )
        & "   |   " & [Data Coverage]
```

```dax
Header Info (Comparison) =
"Period shown: " & [Comparison Period] & ", the same for every series   |   " & [Data Coverage]
```

```dax
Frontier Info =
VAR WindowCode = SELECTEDVALUE ( 'Frontier Portfolio'[Frontier Window Code] )
VAR FirstDay = LOOKUPVALUE ( 'Analysis Window'[Window Start], 'Analysis Window'[Window Code], WindowCode )
VAR LastDay = LOOKUPVALUE ( 'Analysis Window'[Window End], 'Analysis Window'[Window Code], WindowCode )
RETURN
    IF (
        ISBLANK ( WindowCode ),
        "Please select one estimation window",
        "Illustrative, in-sample: optimized on " & FORMAT ( FirstDay, "yyyy-mm-dd" ) & " to " & FORMAT ( LastDay, "yyyy-mm-dd" ) & "   |   Not investment advice"
    )
```

```dax
Comparison Period =
VAR FirstDay = MAX ( MIN ( Returns[Date] ), [Period Start] )
VAR LastReturn = MAX ( Returns[Date] )
VAR LastDay = IF ( ISBLANK ( [Period End] ), LastReturn, MIN ( LastReturn, [Period End] ) )
RETURN
    IF (
        NOT ISBLANK ( LastReturn ) && FirstDay <= LastDay,
        FORMAT ( FirstDay, "yyyy-mm-dd" ) & " to " & FORMAT ( LastDay, "yyyy-mm-dd" ),
        "No returns in the selected period"
    )
```

```dax
Data Coverage =
"Daily data " & FORMAT ( CALCULATE ( MIN ( Returns[Date] ), REMOVEFILTERS () ), "yyyy-mm-dd" )
    & " to " & FORMAT ( CALCULATE ( MAX ( Returns[Date] ), REMOVEFILTERS () ), "yyyy-mm-dd" )
```

```dax
Selected Name =
VAR ShortName = SELECTEDVALUE ( Series[Short Name] )
VAR LongName = SELECTEDVALUE ( Series[Series Name] )
RETURN
    IF (
        ISBLANK ( ShortName ),
        "Select one series",
        IF ( SELECTEDVALUE ( Series[Series Type] ) = "ETF", ShortName & " - " & LongName, ShortName )
    )
```

```dax
Title Growth =
"Growth of $10,000: " & SELECTEDVALUE ( Series[Short Name], "select one portfolio" ) & " vs SPY"
```

```dax
Title Risk =
"Rolling volatility: " & SELECTEDVALUE ( Series[Short Name], "select one series" )
```

```dax
Title Forecast =
"21-session volatility, forecast vs realized: " & SELECTEDVALUE ( Series[Short Name], "select one series" )
```

```dax
Portfolio Type Note =
SWITCH (
    SELECTEDVALUE ( Series[Series Type] ),
    "Strategy", "Simulated strategy: monthly rebalancing, after trading costs",
    "Reference portfolio", "Reference portfolio: fixed weights, rebalanced daily, no trading costs",
    "ETF", "Single ETF",
    "Select one portfolio"
)
```

```dax
Return Contribution Note =
SWITCH (
    SELECTEDVALUE ( Series[Series Type] ),
    "Strategy", "Not available for strategies: daily weights are not stored. Choose a reference portfolio.",
    "Reference portfolio", "Per year; adds up to the average annual return of " & FORMAT ( [Average Annual Return], "0.00%" ),
    "Choose a reference portfolio"
)
```

```dax
Risk Share Note =
SWITCH (
    SELECTEDVALUE ( Series[Series Type] ),
    "Strategy", "Expected share when the latest weights were set; realized share not available",
    "Reference portfolio", "Realized share of volatility in the selected period",
    "Only for portfolios and strategies"
)
```

```dax
Risk Table Note =
"One-day VaR and ES; a loss is negative. All rows: " & [Comparison Period]
```

**How it works**

- `SELECTEDVALUE ( column, "default" )` returns the chosen item, or the default when several are selected.
- `FORMAT` turns dates and numbers into text.
- `STATUS` is a reserved word in DAX, so the variable is called `StatusText`.

**Filter context and example.** Minimum Variance on page 2: the header changes from 2015-01-02 to 2015-01-05 and the contribution note says "Not available for strategies".

**Build it yourself.** Create one title measure and connect it with Format, Title, fx.


## 14. Final refinement: key findings and display units

Ten measures added in the final visual refinement. They only re-express or describe results of the validated measures
above; no new analytical model. The `Insight` measures write the one-line key finding under the KPI cards of each page,
`Stress Info` is the text of the stress-period tooltip, and the `(pp)` and `(pts)` measures multiply a rate by 100 so the
card can say "percentage points" or "points" instead of a misleading "%". Their values are cross-checked against Python in
`tests/powerbi/test_final_refinement.py`.

```dax
Excess Return (pp) =
[Excess Return vs Benchmark] * 100
```

```dax
Forecast MAE (pts) =
[Forecast MAE] * 100
```

```dax
Forecast RMSE (pts) =
[Forecast RMSE] * 100
```

```dax
Insight ETF =
VAR Selected = SELECTEDVALUE ( Series[Short Name] )
VAR SelectedReturn = [Total Return]
VAR Etfs =
    ADDCOLUMNS (
        CALCULATETABLE ( VALUES ( Series[Series Key] ), REMOVEFILTERS ( Series ), Series[Series Type] = "ETF" ),
        "@Name",
            VAR ThisKey = Series[Series Key]
            RETURN CALCULATE ( SELECTEDVALUE ( Series[Short Name] ), REMOVEFILTERS ( Series ), Series[Series Key] = ThisKey ),
        "@Return",
            VAR ThisKey = Series[Series Key]
            RETURN CALCULATE ( [Total Return], REMOVEFILTERS ( Series ), Series[Series Key] = ThisKey )
    )
VAR Position = COUNTROWS ( FILTER ( Etfs, [@Return] > SelectedReturn ) ) + 1
VAR Best = TOPN ( 1, Etfs, [@Return], DESC, [@Name], ASC )
VAR Worst = TOPN ( 1, Etfs, [@Return], ASC, [@Name], ASC )
RETURN
    IF (
        ISBLANK ( SelectedReturn ),
        "Select one ETF",
        Selected & " turned $10,000 into " & FORMAT ( [Growth of $10,000], "$#,0" ) & " and ranks " & Position & " of "
            & COUNTROWS ( Etfs ) & " by total return. Best: " & MAXX ( Best, [@Name] ) & " "
            & FORMAT ( MAXX ( Best, [@Return] ), "+0%;-0%" ) & ". Worst: " & MAXX ( Worst, [@Name] ) & " "
            & FORMAT ( MAXX ( Worst, [@Return] ), "+0%;-0%" ) & "."
    )
```

```dax
Insight Portfolio =
VAR Selected = SELECTEDVALUE ( Series[Short Name] )
VAR PortfolioValue = [Growth of $10,000]
VAR Volatility = [Annualized Volatility]
VAR BenchmarkVolatility = CALCULATE ( [Annualized Volatility], REMOVEFILTERS ( Series ), Series[Is Benchmark] = TRUE () )
VAR Difference = DIVIDE ( Volatility - BenchmarkVolatility, BenchmarkVolatility )
RETURN
    IF (
        ISBLANK ( PortfolioValue ),
        "Select one portfolio",
        Selected & " turned $10,000 into " & FORMAT ( PortfolioValue, "$#,0" ) & ", SPY into "
            & FORMAT ( [Benchmark Growth of $10,000], "$#,0" ) & ". Volatility " & FORMAT ( Volatility, "0.0%" ) & " against "
            & FORMAT ( BenchmarkVolatility, "0.0%" ) & " for SPY (" & FORMAT ( ABS ( Difference ), "0%" )
            & IF ( Difference < 0, " lower", " higher" ) & ")."
    )
```

```dax
Insight Risk =
VAR SeriesType = SELECTEDVALUE ( Series[Series Type] )
VAR Assets =
    ADDCOLUMNS (
        VALUES ( Asset[Asset Key] ),
        "@Ticker", CALCULATE ( SELECTEDVALUE ( Asset[Ticker] ) ),
        "@Share", [Risk Share Shown],
        "@Weight", IF ( SeriesType = "Strategy", [Strategy Target Weight], [Portfolio Weight] )
    )
VAR Largest = TOPN ( 1, FILTER ( Assets, NOT ISBLANK ( [@Share] ) ), [@Share], DESC, [@Weight], DESC, [@Ticker], ASC )
RETURN
    SWITCH (
        TRUE (),
        SeriesType = "ETF" || ISBLANK ( SeriesType ), "Only for portfolios and strategies",
        ISEMPTY ( Largest ), [Risk Share Note],
        MAXX ( Largest, [@Ticker] ) & ": " & FORMAT ( MAXX ( Largest, [@Weight] ), "0%" ) & " of the money, "
            & FORMAT ( MAXX ( Largest, [@Share] ), "0%" )
            & IF ( SeriesType = "Strategy", " of the expected risk at the last rebalance", " of the realized risk" )
    )
```

```dax
Insight Forecast =
VAR Ewma = CALCULATE ( [Forecast MAE], REMOVEFILTERS ( 'Forecast Model' ), 'Forecast Model'[Model Code] = "EWMA94" )
VAR Baseline = CALCULATE ( [Forecast MAE], REMOVEFILTERS ( 'Forecast Model' ), 'Forecast Model'[Model Code] = "HIST63" )
VAR Difference = DIVIDE ( Baseline - Ewma, Baseline )
RETURN
    IF (
        ISBLANK ( Ewma ) || ISBLANK ( Baseline ),
        "No forecasts for this selection",
        SELECTEDVALUE ( Series[Short Name] ) & ": EWMA missed by " & FORMAT ( Ewma * 100, "0.00" ) & " pts on average, the 63-day baseline by "
            & FORMAT ( Baseline * 100, "0.00" ) & " pts. EWMA's error is " & FORMAT ( ABS ( Difference ), "0.0%" )
            & IF ( Difference >= 0, " smaller.", " larger." )
    )
```

```dax
Insight Frontier =
VAR InSample = CALCULATE ( [Frontier Sharpe Ratio], 'Frontier Portfolio'[Point Type] = "Maximum Sharpe" )
VAR WalkForward = CALCULATE ( [Frontier Sharpe Ratio], 'Frontier Portfolio'[Point Name] = "Maximum Sharpe (shrinkage)" )
RETURN
    IF (
        ISBLANK ( InSample ) || ISBLANK ( WalkForward ),
        "Select one estimation window",
        "With hindsight, the best mix reached a Sharpe ratio of " & FORMAT ( InSample, "0.00" )
            & ". The Maximum Sharpe strategy, deciding each month with past data only and paying costs, reached "
            & FORMAT ( WalkForward, "0.00" ) & " over the same dates."
    )
```

```dax
Insight Strategy =
VAR Selected = SELECTEDVALUE ( Series[Short Name] )
VAR Sharpe = [Sharpe Ratio]
VAR Peers =
    ADDCOLUMNS (
        CALCULATETABLE (
            VALUES ( Series[Series Key] ),
            REMOVEFILTERS ( Series ),
            Series[Series Type] = "Strategy" || Series[Is Benchmark] = TRUE ()
        ),
        "@Sharpe",
            VAR ThisKey = Series[Series Key]
            RETURN CALCULATE ( [Sharpe Ratio], REMOVEFILTERS ( Series ), Series[Series Key] = ThisKey )
    )
VAR Position = COUNTROWS ( FILTER ( Peers, [@Sharpe] > Sharpe ) ) + 1
RETURN
    IF (
        ISBLANK ( Sharpe ),
        "Select one strategy",
        Selected & " ranks " & Position & " of " & COUNTROWS ( Peers ) & " by Sharpe ratio and turned $10,000 into "
            & FORMAT ( [Growth of $10,000], "$#,0" ) & " after costs. SPY: " & FORMAT ( [Benchmark Growth of $10,000], "$#,0" ) & "."
    )
```

```dax
Stress Info =
VAR Recovery = SELECTEDVALUE ( 'Stress Period'[Recovery Date] )
VAR LastDay = CALCULATE ( MAX ( Returns[Date] ), REMOVEFILTERS () )
RETURN
    IF (
        HASONEVALUE ( 'Stress Period'[Stress Code] ),
        SELECTEDVALUE ( 'Stress Period'[Trigger Series] ) & " fell " & FORMAT ( - SELECTEDVALUE ( 'Stress Period'[Depth] ), "0.0%" )
            & " from its peak on " & FORMAT ( SELECTEDVALUE ( 'Stress Period'[Peak Date] ), "yyyy-mm-dd" ) & " to its low on "
            & FORMAT ( SELECTEDVALUE ( 'Stress Period'[Trough Date] ), "yyyy-mm-dd" )
            & IF ( ISBLANK ( Recovery ), "; not recovered by " & FORMAT ( LastDay, "yyyy-mm-dd" ), "; back at the peak on " & FORMAT ( Recovery, "yyyy-mm-dd" ) )
            & "."
    )
```
