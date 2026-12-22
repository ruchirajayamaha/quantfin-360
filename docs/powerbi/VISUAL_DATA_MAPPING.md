# Visual and measure inventory (Stage 10)

Which field and measure feeds every visual. The tables are generated from the report files saved by Power BI Desktop.
**59 data visuals** on six main pages and two hidden pages use **53 different measures** (bold). Formulas:
[DAX_MEASURES.md](DAX_MEASURES.md). Design reasons: [DASHBOARD_DESIGN.md](DASHBOARD_DESIGN.md).

## 1. Question answered by each page

| Page | Question |
|---|---|
| Market Intelligence | How did nine ETFs perform, do they move together, and what is the market backdrop? |
| Portfolio Analytics | What did a portfolio earn, did it beat SPY, and which assets earned it? |
| Risk Intelligence | How much could be lost, how does risk change, and where does it come from? |
| Predictive Analytics | Can next month's volatility be forecast, and are the loss limits reliable? |
| Portfolio Optimization | Which mixes would have been best with hindsight? |
| Strategy & Backtesting | Which rule-based strategy worked after costs, compared with simply holding SPY? |

## 2. Visuals

### Market Intelligence

| Visual | Type | Fields and measures | Why this visual |
|---|---|---|---|
| Slicer: ETF | Slicer | Values: Series[Short Name] | One clear choice |
| Slicer: Period | Slicer | Values: Analysis Window[Window] | One clear choice |
| Slicer: Narrow the dates (optional) | Slicer | Values: Date[Date] | One clear choice |
| Header line | Card | Values: **Header Info** | Period and data coverage, or the reason why results are blank |
| KPI cards | Card | Values: **Total Return**, **CAGR**, **Annualized Volatility**, **Sharpe Ratio**, **Maximum Drawdown** | The headline numbers first |
| Growth of $10,000 in each ETF | Line chart | Axis: Date[Month End]; Legend: Series[Short Name]; Values: **Growth of $10,000** | A line shows the path, not only the end. Starting everyone at $10,000 makes nine price levels comparable |
| ETF ranking by total return | Bar chart | Axis: Series[Short Name]; Values: **Total Return** | Sorted bars are the fastest way to read a ranking |
| Correlation of daily returns | Matrix (heatmap) | Columns: Correlation Matrix[Column Ticker]; Rows: Correlation Matrix[Row Ticker]; Values: **Pairwise Correlation** | 81 numbers are unreadable as text; colour shows the blocks (equities together, bonds together) |
| Market and macro backdrop | Table | Values: Macro Series[Indicator], **Macro Value**, **Macro Change (1Y)**, **Macro Observation** | Different units cannot share a chart axis, so a table is the honest choice |

### Portfolio Analytics

| Visual | Type | Fields and measures | Why this visual |
|---|---|---|---|
| Slicer: Portfolio | Slicer | Values: Series[Short Name] | One clear choice |
| Slicer: Period | Slicer | Values: Analysis Window[Window] | One clear choice |
| Header line | Card | Values: **Header Info** | Period and data coverage, or the reason why results are blank |
| KPI cards | Card | Values: **Total Return**, **Benchmark Return**, **Excess Return vs Benchmark**, **CAGR**, **Sharpe Ratio** | The headline numbers first |
| Dynamic title (**Title Growth**) | Line chart | Axis: Date[Month End]; Values: **Growth of $10,000**, **Benchmark Growth of $10,000** | Two lines answer one question: did it beat SPY, and when? |
| Allocation | Bar chart | Axis: Asset[Ticker]; Values: **Portfolio Weight** | Bars compare weights better than a pie |
| Return contribution by asset | Bar chart | Axis: Asset[Ticker]; Values: **Asset Return Contribution** | Shows which asset earned the return; the parts add up to the portfolio |
| Return by calendar year | Column chart | Axis: Date[Year]; Values: **Total Return**, **Benchmark Return** | Shows that outperformance changes from year to year |

### Risk Intelligence

| Visual | Type | Fields and measures | Why this visual |
|---|---|---|---|
| Slicer: ETF, portfolio or strategy | Slicer | Values: Series[Short Name] | One clear choice |
| Slicer: Period | Slicer | Values: Analysis Window[Window] | One clear choice |
| Header line | Card | Values: **Header Info** | Period and data coverage, or the reason why results are blank |
| KPI cards | Card | Values: **Annualized Volatility**, **Maximum Drawdown**, **Historical VaR 95%**, **Expected Shortfall 95%**, **Beta vs Benchmark** | The headline numbers first |
| Drawdown: distance below the highest value so far | Area chart | Axis: Date[Month End]; Values: **Drawdown** | The filled area shows depth and length of losses at the same time |
| Dynamic title (**Title Risk**) | Line chart | Axis: Date[Month End]; Values: **Rolling Volatility (63D)**, **Rolling Volatility (252D)** | Short window reacts fast, long window shows the level |
| Rolling beta against SPY | Line chart | Axis: Date[Month End]; Values: **Rolling Beta (252D)** | Beta is not constant; a single number hides that |
| Risk contribution by asset | Bar chart | Axis: Asset[Ticker]; Values: **Risk Share Shown**, **Portfolio Weight** | Next to the weight it shows hidden concentration |
| Risk comparison | Table | Values: Series[Short Name], **Annualized Volatility**, **Maximum Drawdown**, **Historical VaR 95%**, **Historical VaR 99%**, **Expected Shortfall 95%**, **Beta vs Benchmark** | Exact numbers for nine portfolios; light colour marks high risk |

### Predictive Analytics

| Visual | Type | Fields and measures | Why this visual |
|---|---|---|---|
| Slicer: ETF or reference portfolio | Slicer | Values: Series[Short Name] | One clear choice |
| Slicer: Forecast model (error cards) | Slicer | Values: Forecast Model[Forecast Model] | One clear choice |
| Slicer: Period | Slicer | Values: Analysis Window[Window] | One clear choice |
| Header line | Card | Values: **Header Info** | Period and data coverage, or the reason why results are blank |
| KPI cards | Card | Values: **EWMA Forecast**, **Baseline Forecast**, **Realized Volatility (Next 21D)**, **Forecast MAE**, **Forecast RMSE** | The headline numbers first |
| Dynamic title (**Title Forecast**) | Line chart | Axis: Date[Date]; Values: **Realized Volatility (Next 21D)**, **EWMA Forecast**, **Baseline Forecast** | Forecast and outcome on one axis show the delay after a shock |
| Value at risk: expected against observed breaches | Table | Values: Series[Short Name], **VaR Breach Rate 95%**, **Kupiec p-Value 95%**, **VaR Test Result 95%**, **VaR Breach Rate 99%**, **Kupiec p-Value 99%**, **VaR Test Result 99%** | Promise against reality, with a test result in words |
| Forecast error by series (MAE): shorter is better | Bar chart | Axis: Series[Short Name]; Legend: Forecast Model[Forecast Model]; Values: **Forecast MAE** | Pairs of bars compare two models for each series |

### Portfolio Optimization

| Visual | Type | Fields and measures | Why this visual |
|---|---|---|---|
| Slicer: Data used for the optimization | Slicer | Values: Frontier Portfolio[Estimation Window] | One clear choice |
| Header line | Card | Values: **Frontier Info** | Period and data coverage, or the reason why results are blank |
| KPI cards | Card | Values: **Frontier Average Return**, **Frontier Volatility**, **Frontier Sharpe Ratio** | The headline numbers first |
| KPI cards | Card | Values: **Frontier Average Return**, **Frontier Volatility**, **Frontier Sharpe Ratio** | The headline numbers first |
| Efficient frontier: Illustrative, In-sample | Scatter chart | Axis: Frontier Portfolio[Chart Label]; Legend: Frontier Portfolio[Point Type]; Tooltip: **Frontier Sharpe Ratio**; X axis: **Frontier Volatility**; Values: **Frontier Average Return** | Risk and return need two axes; each dot is one portfolio or ETF |
| Optimal weights | Bar chart | Axis: Asset[Ticker]; Legend: Frontier Portfolio[Point Type]; Values: **Frontier Weight** | Shows how concentrated 'optimal' portfolios are |
| In-sample: optimal portfolios and single ETFs | Table | Values: Frontier Portfolio[Point Name], **Frontier Average Return**, **Frontier Volatility**, **Frontier Sharpe Ratio** | Exact values behind the chart |
| Walk-forward strategies over the same dates | Table | Values: Frontier Portfolio[Point Name], **Frontier Average Return**, **Frontier Volatility**, **Frontier Sharpe Ratio** | Reality check next to the hindsight result, in a separate table |

### Strategy & Backtesting

| Visual | Type | Fields and measures | Why this visual |
|---|---|---|---|
| Slicer: Strategy (cards) | Slicer | Values: Series[Short Name] | One clear choice |
| Slicer: Period | Slicer | Values: Analysis Window[Window] | One clear choice |
| Header line | Card | Values: **Header Info (Comparison)** | Period and data coverage, or the reason why results are blank |
| KPI cards | Card | Values: **CAGR**, **Sharpe Ratio**, **Maximum Drawdown**, **Annualized Turnover**, **Annual Cost Drag** | The headline numbers first |
| Growth of $10,000: strategies and SPY | Line chart | Axis: Date[Month End]; Legend: Series[Short Name]; Values: **Growth of $10,000** | Seven comparable paths from the same day |
| Ranking by Sharpe ratio | Bar chart | Axis: Series[Short Name]; Values: **Sharpe Ratio** | Ranks return per unit of risk instead of return alone |
| Strategy scorecard | Table | Values: Series[Short Name], **CAGR**, **Annualized Volatility**, **Sharpe Ratio**, **Maximum Drawdown**, **Annualized Turnover**, **Annual Cost Drag** | All trade-offs in one row per strategy |
| Return during stress periods | Matrix (heatmap) | Columns: Stress Period[Episode]; Rows: Series[Short Name]; Values: **Total Return** | Shows which strategy protected in which crisis |

### Series tooltip (hidden)

| Visual | Type | Fields and measures |
|---|---|---|
| Header line | Card | Values: **Selected Name** |
| KPI cards | Card | Values: **CAGR**, **Annualized Volatility** |
| KPI cards | Card | Values: **Sharpe Ratio**, **Maximum Drawdown** |

### Series Detail (hidden)

| Visual | Type | Fields and measures |
|---|---|---|
| Header line | Card | Values: **Selected Name** |
| Header line | Card | Values: **Header Info** |
| KPI cards | Card | Values: **Total Return**, **CAGR**, **Annualized Volatility**, **Sharpe Ratio**, **Sortino Ratio**, **Maximum Drawdown**, **Beta vs Benchmark** |
| Dynamic title (**Title Growth**) | Line chart | Axis: Date[Month End]; Values: **Growth of $10,000**, **Benchmark Growth of $10,000** |
| Drawdown | Area chart | Axis: Date[Month End]; Values: **Drawdown** |
| Year by year | Table | Values: Date[Year], **Total Return**, **Benchmark Return**, **Excess Return vs Benchmark**, **Annualized Volatility**, **Maximum Drawdown** |

## 3. What each slicer changes

| Page | Slicer | Changes | Does not change |
|---|---|---|---|
| Market Intelligence | ETF | Cards, header | Charts and tables, because they compare all ETFs |
| Market Intelligence | Period | Everything | – |
| Market Intelligence | Date boxes | Everything except the heatmap | Heatmap: correlations are calculated in Python for six fixed periods |
| Portfolio Analytics | Portfolio, Period | Everything | – |
| Risk Intelligence | Series | Everything except the comparison table | Comparison table |
| Risk Intelligence | Period | Everything | – |
| Predictive Analytics | Series | Cards, forecast chart | VaR table and error chart, because they compare all series |
| Predictive Analytics | Forecast model | Last two cards (MAE, RMSE) | The charts always show both models |
| Predictive Analytics | Period | Everything | – |
| Portfolio Optimization | Data used | Everything | – |
| Strategy & Backtesting | Strategy | Cards | Charts, tables and header |
| Strategy & Backtesting | Period | Everything except stress periods | Stress table: each column has its own dates |

Slicers are **not synced** between pages. "Series" means ETFs on one page, portfolios on another and strategies on a third, so a
synced choice would often be invalid.

## 4. Click interactions

Clicking a bar in a **ranking** (pages 1 and 6) filters the growth chart to that series. All other chart-to-chart
interactions are switched off on purpose: most cards need exactly one series, and a second filter from a click would make them
blank. A test checks that no chart click reaches the cards or the header line.

## 5. Measures not shown on a page

31 visible measures are available for further analysis but are not placed on a page: Asset Risk Contribution, Asset Risk Share, Average Annual Return, Comparison Period, Correlation with Benchmark, Cumulative Return, Daily Return, Data Coverage, Excess CAGR vs Benchmark, Expected Shortfall 99%, Forecast Bias, Forecast Status, Forecast Volatility, Information Ratio, MTD Return, Period Shown, QTD Return, Rolling Beta (63D), Rolling Return (252D), Selection Status, Strategy Expected Risk Share, Strategy Target Weight, Total Transaction Costs, Total Turnover, Tracking Error, Trading Sessions, VaR Breaches 95%, VaR Breaches 99%, VaR Forecast 95%, VaR Forecast 99%, YTD Return.
