# DAX validation (Stage 09)

**Question:** do the measures in the Power BI model give the same numbers as the independent Python
calculations? **Answer:** yes. Every compared value is within the approved tolerances, and the largest
difference seen is about 4e-14.

## 1. Method

1. The model was opened in Power BI Desktop and fully refreshed.
2. `scripts/run_dax.ps1` ran 15 DAX queries ([tests/powerbi/dax](../../tests/powerbi/dax)) in Desktop's own
   engine. The queries call the **model's measures by name** and contain no formulas of their own. Together they
   use all 42 visible measures.
3. Results were stored with 17 significant digits in
   `stage09_dax_results.json` (withheld from the public repository because it contains daily/window series derived from licensed Yahoo Finance prices; summary regression counts are in [final_pbix_regression.json](../validation/final_pbix_regression.json)).
4. `tests/powerbi/test_stage09_dax_measures.py` compares them with the stored Stage 04 and Stage 05
   references, or with a separate Python calculation where no stored reference exists.

Tolerances are unchanged from [METRIC_DEFINITIONS.md](../methodology/METRIC_DEFINITIONS.md): 1e-9 for returns and
risk, 1e-8 for ratios.

## 2. Results

| Query | What it tests | Compared with | Result |
|---|---|---|---|
| 01 | 11 ETFs and portfolios × 6 analysis windows × 18 metrics | Stage 04 reference (1,176 values) | Pass |
| 02 | 6 strategies and SPY, no date filter | Stage 05 reference (129 values); all 2,994 sessions from 2015-01-05 | Pass |
| 03 | 8 stress periods × 7 series | Stage 05 stress results (168 values) | Pass |
| 04, 05 | Rolling, to-date and cumulative measures at every quarter end, 17 series | Stage 04 rolling reference and Python | Pass |
| 06 | Risk contributions, shares, weights, return contributions | Stage 04 reference (99 values); sums equal portfolio volatility and return | Pass |
| 07 | Holdings, targets and risk shares, every December | Stage 05 outputs (1,782 values) | Pass |
| 08 | Year slicer: 12 years × 17 series × 21 metrics | Python (4,284 values) | Pass |
| 09 | Window + stress + month filters together | Python, 62 overlapping sessions | Pass |
| 10, 15 | Cumulative return with a year slicer, and with gaps on the axis | Python | Pass |
| 11, 12 | Asset slicer, totals | Parts add to the whole; series performance unchanged | Pass |
| 13 | Single days, first strategy return | Exports; one-day volatility blank | Pass |
| 14 | 10 selection cases: none, two series, two windows, two stress periods, no data, weekend | Expected blank and message | Pass |

**Every-day check.** In a separate run, five rolling and cumulative measures were compared with the Stage 04
reference on *every* trading day: 131,146 values, no missing or extra value, largest difference 3e-14. The result
is recorded here; the raw output was not kept. `Cumulative Return` was afterwards rewritten without changing its
logic for this case and re-checked by queries 04, 05, 10 and 15.

**Largest differences in queries 01 and 02**

| Metric | Max difference |
|---|---|
| Total return, excess return | 4e-14 |
| CAGR, excess CAGR | 9e-15 |
| Beta, correlation, Sharpe, Sortino, information ratio | 3e-15 |
| Volatility, tracking error, drawdown | 2e-15 |
| VaR, expected shortfall | 4e-17 |

## 3. Would the tests catch a wrong formula?

Six visible measures were replaced, inside a query only, by a typical mistake. All six were caught.

| Mistake | Effect found |
|---|---|
| Population instead of sample standard deviation | Volatility off by 0.000017 |
| Common inception ignored | SPY 653.55% instead of 333.00% |
| Returns added instead of compounded | 60/40 103.20% instead of 163.31% |
| `PERCENTILEX.EXC` instead of `.INC` | VaR off by 0.000023 |
| Sharpe without the risk-free rate | 60/40 0.84 instead of 0.64 |
| Worst single day instead of drawdown | -5.42% instead of -21.20% |

An initial negative-control attempt replaced *helper* measures and went unnoticed. That was a flaw in the experiment: a measure
defined in a query does not change other measures stored in the model, so nothing had actually been broken.

## 4. Discrepancies found and resolved

| Finding | Cause | Resolution |
|---|---|---|
| `Cumulative Return` 0.05% instead of 6.70% (B6040, 2012 Q1) | The first version compounded only the days visible on the axis | Measure rewritten to count every session from the first selected day; test 15 added |
| `STDEVX.S` returns *not a number* for one day | Engine behaviour | Measures need at least two returns, otherwise blank |
| Textbook drawdown needed 2.2 s per series | Work grows with the square of the days | Month-by-month version, about 0.1 s, same result |
| Red underlines in the formula editor for three measures | Editor warning about variables inside `DATESBETWEEN`; the engine reported no error | Measures rewritten; validation repeated |

No tolerance was changed.

## 5. Speed

| Typical use | Time |
|---|---|
| KPI table, 7 series, about 20 measures | 0.7 s |
| Maximum drawdown for all 17 series | 0.9 s |
| Monthly line chart, 7 series, full history | 1.2 to 1.6 s |
| Daily line chart, 7 series, one year | 1.2 s |
| Daily line chart, full history | 4 s per strategy, up to 10 s per series from 2012 |

**Advice for Stage 10:** use a month axis for long periods and daily detail for a year or less.

## 6. Revalidation after Stage 06 (2026-12-20)

Five tables and 18 measures were added. All 15 queries above were run again in the extended model and pass at the same tolerances. Nine
further queries ([tests/powerbi/dax_stage06](../../tests/powerbi/dax_stage06)) check the new measures against Python at 1e-9; results are in
`stage06_dax_results.json` (withheld from the public repository for data-licensing reasons; summary regression counts are in [final_pbix_regression.json](../validation/final_pbix_regression.json)).

## 7. Repeat it

Open `powerbi/QUANTFIN360.pbip` in Power BI Desktop, then:

```powershell
.\scripts\run_dax.ps1 -Path .\tests\powerbi\dax -Out .\tmp_stage09_dax_results.json
.\scripts\run_dax.ps1 -Path .\tests\powerbi\dax_stage06 -Out .\tmp_stage06_dax_results.json
.\.venv\Scripts\python.exe -m pytest tests\powerbi
```
