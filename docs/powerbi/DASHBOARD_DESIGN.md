# Dashboard design (Stage 10)

**Report:** `powerbi/QUANTFIN360.pbip` · six pages, 1600 x 900 (16:9) · **Theme:** `powerbi/theme/QUANTFIN360_Theme.json`
· [Visual inventory](VISUAL_DATA_MAPPING.md) · [Insights](DASHBOARD_INSIGHTS.md)

![Market Intelligence](../../assets/screenshots/01_market_intelligence.jpg)

## 1. Design idea

Every page uses the same frame, so a reader learns it once.

| Area | Content |
|---|---|
| Left | Project name, six page buttons (the active one is highlighted), Reset filters |
| Top | Title, one-line question, slicers, and a live line with the period really used and the data coverage |
| Cards | Five headline numbers (six on the optimization page) |
| Middle | One large main visual and one supporting visual |
| Bottom | Tables, heatmaps and breakdowns for detail |

The reading order is: headline, picture, detail.

## 2. Colours

| Role | Colour | Used for |
|---|---|---|
| Background | `#0B1220` | Page |
| Container | `#131F32` | Cards, charts, navigation |
| Border | `#26364D` | Thin outlines and grid lines |
| Primary text / secondary text | `#F1F5F9` / `#A8B6CC` | Numbers and titles / labels and notes |
| Primary accent | `#22D3EE` | Selected portfolio, active page, EWMA |
| Secondary accent | `#60A5FA` | Weights, buttons |
| Positive / negative / warning | `#34D399` / `#F87171` / `#FBBF24` | Gain or pass / loss or fail / second model, risk share |

**Series colours are fixed.** SPY is light grey on every page because it is the benchmark. Each ETF (page 1) and each strategy
(page 6) keeps its colour when filters or rankings change. Both colour orders were checked with a script for colour-blind
separation and contrast on the dark card. The first ETF version failed that check, because EFA and EEM were two similar
oranges, and was replaced.

**Colour is never the only signal.** Losses have a minus sign, test results are written as "OK" or "Too many", rankings are
sorted, and every chart has a legend or labels.

## 3. Choices that were avoided

| Avoided | Reason |
|---|---|
| Pie, gauge, 3D | Angles and perspective are hard to compare |
| Two different scales on one chart | The crossing point would be meaningless |
| Labels on all 25 frontier points | Unreadable; only ETFs and the two optimal portfolios are named |
| Total rows | Adding returns or ratios of different portfolios is wrong |
| Daily points on long charts | Month-end points look the same and load much faster. The calculation below them stays daily |

## 4. Navigation and interaction

| Element | How it is built |
|---|---|
| Page buttons | Native **page navigator**. It updates itself and hides helper pages |
| Reset filters | One **bookmark per page** that stores the default slicers, linked to a button |
| Tooltip | Hidden page *Series tooltip*, used by both ranking charts and the risk table: name, CAGR, volatility, Sharpe, drawdown |
| Drill-through | Hidden page *Series Detail*: right-click any ETF, portfolio or strategy, then **Drill through**. *Back* returns |
| Dynamic text | Titles, notes and the header line are DAX measures |

In Power BI Desktop, buttons need **Ctrl + click**. In the published or reading view a normal click is enough.

## 5. Accuracy rules visible in the report

- The header line shows the dates that were **really used**. Choosing a strategy moves the start from 2015-01-02 to 2015-01-05,
  the approved common start.
- Missing results stay blank and are explained, for example "Not available for strategies: daily weights are not stored".
- The frontier is titled **Illustrative, In-sample**. Walk-forward strategies are in a separate table and not in the chart.
- VaR and expected shortfall are labelled with confidence level and horizon. A loss is a negative number.
- Strategies include costs and SPY does not; this is written on the page.

## 6. How it was built

The theme, page layouts and bookmarks were written as Power BI project files (PBIR, Microsoft's text format for reports),
checked against Microsoft's published schemas, then opened, refreshed, inspected and saved in Power BI Desktop 2.157. Every
visual is a native, editable Power BI visual.

To reuse the theme in another report: **View → Themes → Browse for themes** and select the JSON file.

Four text columns were added in Power Query for readable charts: `Series[Short Name]`,
`Macro Series[Indicator]`, `Stress Period[Episode]` and `Frontier Portfolio[Chart Label]`. No value or relationship changed.

## 7. Performance

Measured with Desktop's Performance analyzer on the project laptop with about 0.7 GB of free memory.

| Page | Time until everything is shown | Slowest visual |
|---|---|---|
| Market Intelligence | 1.9 s | Growth chart, 9 series (1.9 s) |
| Portfolio Analytics | 0.6 to 0.8 s | Growth chart (0.6 s) |
| Risk Intelligence | 1.7 to 1.9 s | Drawdown chart (1.8 s) |
| Predictive Analytics | 0.4 to 0.6 s | Cards (0.4 s) |
| Portfolio Optimization | 0.4 to 0.5 s | Cards (0.4 s) |
| Strategy & Backtesting | 1.5 to 1.7 s | Growth chart, 7 series (1.6 s) |

## 8. Known limitations

- Both custom report-page tooltips (Series tooltip and Stress tooltip) are verified via mouse hover in Power BI Desktop.
- Alternative text is written for every chart, but was not tested with a screen reader.
- There is no phone layout. The report is designed for a laptop or a larger screen.
- The heatmap follows the Period slicer but not the date boxes; this is written under its title.
