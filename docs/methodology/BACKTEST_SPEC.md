# Walk-forward backtest specification (Stage 05)

## 1. Approved assumptions (from `config/project.yaml` → `backtest`, unchanged)

| Assumption | Value |
|---|---|
| Rebalancing | Monthly |
| Estimation window | 36 months |
| Execution lag | 1 period |
| Transaction cost | 10 bp one-way, per unit of turnover |
| Positions | Long-only, fully invested |
| Weight bounds | 0% to 40% |

## 2. Design Interpretations

| # | Point | Interpretation used | Alternative |
|---|---|---|---|
| I-1 | "Execution lag 1 period" | One **trading session**: the signal uses data up to the month-end close *t*; trades execute at the close of the next session *t+1* | One month (trade at the next month end), which would leave signals a month stale |
| I-2 | Scope of the 40% cap | Applies to the estimation-based strategies (SIV, SMV, SMS, SRP). The fixed portfolios S6040 (60% SPY by definition) and SEW (1/9) are defined by their weights | Applying the cap to 60/40 would turn it into a different portfolio |
| I-3 | Cost base | cost = 0.0010 × Σ_i \|w_i^target − w_i^pre-trade\|, charged at every execution **including the initial formation** (from cash, turnover = 1), which is charged in the first return (section 3) | Excluding initial formation would flatter the first month |
| I-4 | Estimation sample | **Daily** total returns dated in (t − 36 calendar months, t] | 36 monthly returns (fewer observations, noisier covariance) |

**I-4 caveat: correlations of international funds.** EFA and EEM trade on US exchanges, but their
underlying markets close hours before the US close, so their daily prices partly reflect news that
US-listed assets already priced the previous day (non-synchronous trading). Daily returns can
therefore **understate** their correlation with US assets such as SPY. Estimators built on daily data
(minimum variance, risk parity, maximum Sharpe) may treat them as slightly better diversifiers than
they are at monthly horizons. The approved approach keeps daily data (36 monthly observations for 9
assets would make the covariance matrix far noisier); the bias is disclosed rather than corrected.

## 3. Timeline and common inception (approved 2026-12-16)

- Signal dates: the last NYSE session of each month, from **2014-12-31** (the first month-end with 36
  full months of data) to **2026-10-30** (the last whose execution session lies inside the data).
- Execution date: the next NYSE session after each signal date. The first execution is **2015-01-02**.
- **Common inception at the close of 2015-01-02.** Every strategy invests wealth 1 into its first
  targets at that close; SPY is likewise held from that close. No series has a return dated
  2015-01-02.
- **Performance comparisons begin on 2015-01-05** (the first session after inception) for every
  strategy and for SPY: backtest window **2015-01-05 to 2026-11-30** (2,994 sessions).
- **Initial cost:** each strategy's 10 bp formation cost (turnover 1 from cash) is charged in its
  **first return**: r^net_2015-01-05 = (1 + r^gross)(1 − 0.0010) − 1; the formation turnover and cost
  are recorded on that first return row (and on the inception rebalance row).
- **Benchmark cost treatment (disclosure):** SPY is a **cost-free market-index benchmark**
  (buy-and-hold total return, no transaction costs), whereas every strategy is measured **net of
  costs**. Comparisons therefore slightly favour SPY by the strategies' cost drag (0.03%-0.28% a year,
  reported per strategy).
- Asset-level analysis (Stage 04) keeps its own `REPORTING` window starting 2015-01-02.

## 4. Return accounting

For each strategy, with asset total returns r_i,t (dividends reinvested, Stage 02):

1. Drifted weights: w_i,t = w_i,t−1 (1 + r_i,t) / (1 + r^gross_p,t), with r^gross_p,t = Σ_i w_i,t−1 r_i,t.
2. On an execution session e (after inception): the session's return is earned with the pre-trade
   (drifted) weights; at the close the portfolio trades to the target weights;
   turnover_e = Σ_i |w_i^target − w_i,e|; cost_e = 0.0010 × turnover_e;
   net return r^net_p,e = (1 + r^gross_p,e)(1 − cost_e) − 1.
3. Non-execution sessions: r^net = r^gross, no cost (except the first return, which carries the
   inception cost, section 3).
4. The new target weights first apply to the return of the session after e.

## 5. Strategy rules (estimation on the window ending at the signal date)

Σ = Ledoit-Wolf shrunk covariance of daily returns; μ = mean daily excess return (asset return minus
`mart.risk_free_daily.rf_daily` on the same dates; all known at the signal date).

| Code | Rule |
|---|---|
| S6040 | 60% SPY, 40% IEF |
| SEW | 1/9 each |
| SIV | w_i ∝ 1/√Σ_ii, then capped at 40% with the excess redistributed in proportion to the uncapped weights (water-filling) |
| SMV | min wᵀΣw subject to Σw = 1, 0 ≤ w ≤ 0.40 |
| SMS | max wᵀμ_BS / √(wᵀΣw) subject to the same constraints; μ_BS = Bayes-Stein (Jorion 1986) shrinkage of μ toward the global-minimum-variance mean: μ_BS = (1 − φ)μ + φ μ_g 1, φ = (N + 2) / ((N + 2) + T (μ − μ_g 1)ᵀ Σ⁻¹ (μ − μ_g 1)). If no feasible portfolio has positive expected excess return, the minimum-variance portfolio is used and the fallback is recorded |
| SRP | Equal ex-ante risk contribution: w_i (Σw)_i = wᵀΣw / N, with 0 ≤ w ≤ 0.40 (minimised squared deviation; if the cap binds, the solution is "capped risk parity" and is recorded) |

Solver: SciPy SLSQP, start = equal weights, ftol 1e-12, maxiter 1000. Every solution is checked for
feasibility (Σw = 1 within 1e-9, bounds) and optimality (KKT conditions, tested).

## 6. Leakage controls

- Each estimate uses only returns dated on or before its signal date (tested by perturbing all later
  data and confirming identical weights).
- Trades execute one session after the signal; the signal-day and execution-day returns are earned with
  the old weights (tested).
- Risk-free rates are point-in-time (Stage 03 mart).
- Stress periods are found algorithmically (SPY and IEF drawdowns beyond −10%) inside the backtest
  window, not chosen with hindsight.

## 7. Outputs

`data/backtest/*.parquet` + `_manifest.json`, loaded into the warehouse schema `backtest` (optional
layer) and exported to Power BI under contract section `backtest_exports`. Strategy metrics use
the Stage 04 metric library and definitions (`docs/methodology/METRIC_DEFINITIONS.md`) on **net**
returns.
