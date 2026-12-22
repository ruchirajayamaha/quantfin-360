"""Walk-forward engine (docs/backtest/BACKTEST_SPEC.md).

Two separate steps make leakage easy to test:
1. targets(): for each signal date, estimate from returns dated in (signal - 36 months, signal] only.
2. simulate(): session-by-session accounting with weight drift, execution one session after the
   signal, and transaction costs on turnover.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quantfin.backtest import optimizers as O


@dataclass(frozen=True)
class Params:
    estimation_window_months: int
    execution_lag_sessions: int
    cost_rate: float          # one-way cost per unit of turnover (10 bp = 0.0010)
    max_weight: float
    min_weight: float


def params_from_config(project_cfg: dict) -> Params:
    bt = project_cfg["backtest"]
    if bt["rebalance_frequency"] != "monthly":
        raise ValueError("only monthly rebalancing is specified")
    if not bt["long_only"] or bt["min_weight"] != 0:
        raise ValueError("engine implements long-only with min_weight 0 as approved")
    return Params(bt["estimation_window_months"], bt["execution_lag_periods"],
                  bt["transaction_cost_bps"] / 10_000.0, bt["max_weight"], bt["min_weight"])


# ------------------------------------------------------------------ schedule
def schedule(sessions: pd.DatetimeIndex, month_end_sessions: pd.DatetimeIndex, p: Params) -> pd.DataFrame:
    """Signal dates = month-end sessions with a full estimation window; execution = signal + lag sessions."""
    first_data = sessions.min()
    rows = []
    for s in month_end_sessions:
        window_start = s - pd.DateOffset(months=p.estimation_window_months)
        if window_start < first_data - pd.Timedelta(days=7):   # need the full 36 months
            continue
        pos = sessions.get_loc(s) + p.execution_lag_sessions
        if pos >= len(sessions):
            continue                                            # execution would fall outside the data
        rows.append({"signal_date": s, "execution_date": sessions[pos],
                     "est_start_exclusive": window_start})
    return pd.DataFrame(rows)


def estimation_slice(returns: pd.DataFrame, signal: pd.Timestamp, start_exclusive: pd.Timestamp) -> pd.DataFrame:
    """Returns dated in (start_exclusive, signal]: nothing after the signal date."""
    return returns.loc[(returns.index > start_exclusive) & (returns.index <= signal)]


# ------------------------------------------------------------------ targets
def target_for(strategy: dict, window: pd.DataFrame, rf_window: pd.Series, tickers: list[str],
               p: Params) -> tuple[O.Solution, dict]:
    method = strategy["method"]
    cap = p.max_weight if strategy.get("apply_weight_cap", False) else 1.0
    info = {"n_obs": len(window), "est_window_start": window.index.min(), "est_window_end": window.index.max()}
    if method == "fixed":
        if strategy["weights"] == "equal":
            w = np.full(len(tickers), 1 / len(tickers))
        else:
            w = np.array([float(strategy["weights"].get(t, 0.0)) for t in tickers])
        sol = O.fixed(w)
        cov, _ = O.ledoit_wolf(window.to_numpy())        # for ex-ante risk reporting only
        info.update(lw_shrinkage=None, bayes_stein_phi=None)
    else:
        cov, shrink = O.ledoit_wolf(window.to_numpy())
        info.update(lw_shrinkage=shrink, bayes_stein_phi=None)
        if method == "inverse_volatility":
            sol = O.inverse_volatility(cov, cap)
        elif method == "minimum_variance":
            sol = O.minimum_variance(cov, cap)
        elif method == "maximum_sharpe":
            excess = window.sub(rf_window, axis=0)
            mu_bs, phi = O.bayes_stein(excess.mean().to_numpy() * O.A, cov, len(window))
            sol = O.maximum_sharpe(mu_bs, cov, cap)
            info.update(bayes_stein_phi=phi, ex_ante_excess_return=float(sol.weights @ mu_bs))
        elif method == "risk_parity":
            sol = O.risk_parity(cov, cap)
        else:
            raise ValueError(f"unknown method {method}")
    info["ex_ante_volatility"] = float(np.sqrt(sol.weights @ cov @ sol.weights))
    info["ex_ante_risk_contribution"] = O.risk_contributions(sol.weights, cov)
    return sol, info


def targets(strategy: dict, returns: pd.DataFrame, rf: pd.Series, sched: pd.DataFrame, p: Params) -> list[dict]:
    tickers = list(returns.columns)
    out = []
    for row in sched.itertuples():
        win = estimation_slice(returns, row.signal_date, row.est_start_exclusive)
        sol, info = target_for(strategy, win, rf.loc[win.index], tickers, p)
        out.append({"signal_date": row.signal_date, "execution_date": row.execution_date,
                    "weights": sol.weights, "success": sol.success, "message": sol.message,
                    "fallback_used": sol.fallback_used, "cap_binding": sol.cap_binding, **info})
    return out


# ------------------------------------------------------------------ simulation
def simulate(returns: pd.DataFrame, target_list: list[dict], cost_rate: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Daily accounting under the common-inception convention (BACKTEST_SPEC.md section 3-4).

    Inception = the close of the first execution session: wealth 1 is invested into the first
    targets there. That session has no return row. The formation cost (turnover 1 from cash) is
    charged in the FIRST return: net_1 = (1 + gross_1)(1 - formation cost) - 1, and the formation
    turnover/cost are recorded on that first return row. Later executions are charged on their
    own session: net = (1 + gross)(1 - cost) - 1.

    Returns (daily frame from the session after inception: date, gross_return, turnover, cost,
             net_return; end-of-day weights frame from the inception session onward).
    """
    by_exec = {t["execution_date"]: t for t in target_list}
    inception = target_list[0]["execution_date"]
    dates = returns.index[returns.index >= inception]
    R = returns.loc[dates].to_numpy()
    w = by_exec[inception]["weights"].copy()            # formed at the inception close
    pending_turnover = float(np.abs(w).sum())           # from cash: = 1
    daily, eod = [], np.empty((len(dates), R.shape[1]))
    eod[0] = w
    for i in range(1, len(dates)):
        d = dates[i]
        gross = float(w @ R[i])
        drifted = w * (1 + R[i]) / (1 + gross)
        turnover = 0.0
        if d in by_exec:
            target = by_exec[d]["weights"]
            turnover = float(np.abs(target - drifted).sum())
            w = target.copy()
        else:
            w = drifted
        # cost factor: this session's trades and, on the first return, the inception trades
        factor = (1 - cost_rate * turnover) * (1 - cost_rate * pending_turnover)
        booked_turnover = turnover + pending_turnover
        pending_turnover = 0.0
        net = (1 + gross) * factor - 1
        daily.append((d, gross, booked_turnover, 1 - factor, net))
        eod[i] = w
    daily_df = pd.DataFrame(daily, columns=["date", "gross_return", "turnover", "cost", "net_return"])
    return daily_df, pd.DataFrame(eod, index=dates, columns=returns.columns)


# ------------------------------------------------------------------ stress episodes
def drawdown_episodes(dates: pd.DatetimeIndex, r: np.ndarray, threshold: float) -> list[dict]:
    """Non-overlapping peak-to-trough episodes deeper than `threshold` (negative), found from the data.

    Segments run between successive new highs of the wealth index (W0 = 1 before the first return).
    A segment that never regains the previous high (end of data) is included as unrecovered.
    """
    w = np.concatenate([[1.0], np.cumprod(1 + np.asarray(r, dtype=float))])
    episodes, peak = [], 0
    for i in range(1, len(w) + 1):
        new_high = i < len(w) and w[i] >= w[peak]
        if new_high or i == len(w):
            seg = w[peak:i]
            trough = peak + int(np.argmin(seg))
            depth = float(seg.min() / w[peak] - 1)
            if depth <= threshold:
                episodes.append({"peak_date": None if peak == 0 else dates[peak - 1],
                                 "trough_date": dates[trough - 1], "depth": depth,
                                 "recovery_date": dates[i - 1] if new_high else None})
            if i < len(w):
                peak = i
    return episodes
