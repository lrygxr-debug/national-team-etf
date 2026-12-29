"""Portfolio & trade-level backtesting engine with strict T+1 Open execution.

Features:
- Zero look-ahead bias: signal evaluated at close of day t-1 executes at day t Open.
- Dividend-adjusted total-return prices (adj_open / adj_close) for accurate ETF returns.
- Realistic A-share ETF friction: 0.01% commission + 0.03% slippage (zero stamp duty on ETFs).
- Tracks BOTH equity-only (0% idle cash yield) and realistic MMF cash yield (2% on idle cash).
- Supports custom weighted Three-Board allocations ("weighted", auto-normalizing pre-listing ETFs),
  single broad-based ETF ("single"), and dynamic Three-Board Top-K flow rotation ("basket").
- Tracks both Three-Board Composite benchmark (60/20/20) and classic CSI300 (510300) benchmark.
"""

from dataclasses import dataclass
import numpy as np
import pandas as pd

from config import (
    A_SHARE_TRADING_DAYS_PER_YEAR,
    DCA_MONTHLY_AMOUNT_YUAN,
    DEFAULT_BACKTEST_END_DATE,
    DEFAULT_BACKTEST_START_DATE,
    DEFAULT_INITIAL_CAPITAL,
    ETF_COMMISSION_RATE,
    ETF_SLIPPAGE_RATE,
    FULL_SELL_FRAC_EPS,
    MIN_ANNUALIZE_YEARS,
    MIN_BACKTEST_DAYS,
    MIN_ORDER_ALLOC_YUAN,
    MIN_TRANCHE_ALLOC_YUAN,
    MISSING_FLOW_SENTINEL,
    MMF_COMPOUNDING_DAYS,
    NO_LOSS_CAP_RATIO,
    RISK_FREE_RATE,
    SHARES_ZERO_EPS,
    UNSET_DAY_INDEX,
)
from strategy import StrategyConfig, compute_regime_signals


@dataclass
class BacktestResult:
    config: StrategyConfig
    equity_df: pd.DataFrame         # Daily NAV, position weight, cash, drawdown, benchmarks
    trades_df: pd.DataFrame         # Individual buy/sell fills
    waves_df: pd.DataFrame          # Campaign/wave-level summary (entry -> exit win/loss)
    metrics: dict                   # Headline performance metrics (with idle cash yield)
    metrics_zero_cash: dict         # Headline metrics with 0% idle cash yield (pure alpha check)


def _select_basket_etfs(
    date_idx: int,
    per_etf: dict[str, pd.DataFrame],
    candidates: list[str],
    top_k: int,
) -> dict[str, float]:
    """Select top_k broad-based ETFs across all 3 boards with strongest trailing 20d National Team inflow ratio."""
    scored = []
    for code in candidates:
        edf = per_etf[code]
        if date_idx >= len(edf):
            continue
        p = edf["adj_open"].iloc[date_idx]
        if pd.isna(p) or p <= 0:
            continue
        sig_idx = max(0, date_idx - 1)
        f20_pct = edf["flow_20d_pct"].iloc[sig_idx] if "flow_20d_pct" in edf.columns else 0.0
        if pd.isna(f20_pct):
            f20_pct = MISSING_FLOW_SENTINEL
        scored.append((code, float(f20_pct)))
    if not scored:
        return {"510300": 1.0}
    scored.sort(key=lambda x: x[1], reverse=True)
    chosen = [c for c, _ in scored[:top_k]]
    return {c: 1.0 / len(chosen) for c in chosen}


def _resolve_target_weights(
    date_idx: int,
    per_etf: dict[str, pd.DataFrame],
    cfg: StrategyConfig,
) -> dict[str, float]:
    """Resolve active ETF target weights on date_idx (auto-normalizing if an ETF was not yet listed)."""
    if cfg.trade_mode == "basket":
        return _select_basket_etfs(date_idx, per_etf, cfg.basket_etfs, cfg.basket_top_k)
    if cfg.trade_mode == "single":
        return {cfg.target_etf: 1.0}

    avail = {}
    for code, w in cfg.target_weights.items():
        if w <= 0 or code not in per_etf:
            continue
        px = per_etf[code]["adj_open"].iloc[date_idx]
        if pd.notna(px) and px > 0:
            avail[code] = float(w)
    if not avail:
        return {"510300": 1.0}
    total_w = sum(avail.values())
    return {c: w / total_w for c, w in avail.items()}


def run_backtest(
    tracker_df: pd.DataFrame,
    per_etf: dict[str, pd.DataFrame],
    cfg: StrategyConfig,
    start_date: str = DEFAULT_BACKTEST_START_DATE,
    end_date: str = DEFAULT_BACKTEST_END_DATE,
    initial_capital: float = DEFAULT_INITIAL_CAPITAL,
    idle_cash_rate_override: float | None = None,
) -> BacktestResult:
    """Run a strict T+1 Open portfolio simulation for StrategyConfig."""
    sig_df = compute_regime_signals(tracker_df, cfg)
    mask = (sig_df["date"] >= start_date) & (sig_df["date"] <= end_date)
    indices = np.where(mask.values)[0]
    if len(indices) < MIN_BACKTEST_DAYS:
        raise ValueError("Not enough trading days in selected date range.")

    cost_rate = ETF_COMMISSION_RATE + ETF_SLIPPAGE_RATE
    cash_rate = cfg.idle_cash_annual_rate if idle_cash_rate_override is None else idle_cash_rate_override
    daily_cash_factor = (1.0 + cash_rate) ** (1.0 / MMF_COMPOUNDING_DAYS)

    cash = initial_capital
    holdings: dict[str, float] = {}
    wave_active = False
    wave_id = 0
    wave_batches_done = 0
    wave_last_batch_day = UNSET_DAY_INDEX
    wave_last_batch_ref = 0.0
    wave_target_weights: dict[str, float] = {"510300": 1.0}
    wave_start_date = None
    wave_invested_cost = 0.0
    wave_realized_proceeds = 0.0
    wave_peak_ret = 0.0
    wave_partial_tp_done = False
    wave_hold_days = 0
    wave_batch_budget = 0.0
    last_exit_day = UNSET_DAY_INDEX

    trades = []
    waves = []
    daily_rows = []

    dates = sig_df["date"].values
    comp_vals = sig_df["comp_idx"].values
    p300_close = sig_df["p510300_adj_close"].values
    entry_triggers = sig_df["entry_trigger"].values
    nt_sell_triggers = sig_df["nt_sell_trigger"].values
    nt_flow_pauses = sig_df["nt_flow_pause"].values

    bm_comp_start = comp_vals[indices[0]]
    bm_300_start = p300_close[indices[0]]

    def _holdings_value_at(idx: int, price_col: str = "adj_close") -> float:
        val = 0.0
        for code, sh in holdings.items():
            if sh > 0:
                px = per_etf[code][price_col].iloc[idx]
                if pd.isna(px):
                    px = per_etf[code]["adj_close"].iloc[idx]
                val += sh * float(px)
        return val

    def _portfolio_value_at(idx: int, price_col: str = "adj_close") -> float:
        return cash + _holdings_value_at(idx, price_col)

    def _buy_tranche(idx: int, budget: float, weight_map: dict[str, float], reason: str) -> float:
        nonlocal cash, wave_invested_cost
        alloc = min(budget, cash)
        if alloc <= MIN_TRANCHE_ALLOC_YUAN:
            return 0.0
        total_spent = 0.0
        for code, w in weight_map.items():
            per_alloc = alloc * w
            if per_alloc <= MIN_ORDER_ALLOC_YUAN:
                continue
            px = float(per_etf[code]["adj_open"].iloc[idx])
            if np.isnan(px) or px <= 0:
                continue
            exec_px = px * (1.0 + cost_rate)
            sh = per_alloc / exec_px
            holdings[code] = holdings.get(code, 0.0) + sh
            cash -= per_alloc
            total_spent += per_alloc
            wave_invested_cost += per_alloc
            trades.append({
                "wave_id": wave_id,
                "date": dates[idx],
                "action": "BUY",
                "code": code,
                "weight_pct": round(w * 100, 1),
                "price": round(px, 4),
                "amount": round(per_alloc, 2),
                "batch_no": wave_batches_done + 1,
                "reason": reason,
            })
        return total_spent

    def _sell_fraction(idx: int, frac: float, reason: str) -> float:
        nonlocal cash, wave_realized_proceeds
        total_proceeds = 0.0
        for code in list(holdings.keys()):
            sh = holdings[code]
            if sh <= 0:
                continue
            sell_sh = sh * frac
            px = float(per_etf[code]["adj_open"].iloc[idx])
            if np.isnan(px) or px <= 0:
                px = float(per_etf[code]["adj_close"].iloc[idx])
            proceeds = sell_sh * px * (1.0 - cost_rate)
            holdings[code] = sh - sell_sh
            if holdings[code] < SHARES_ZERO_EPS:
                del holdings[code]
            cash += proceeds
            total_proceeds += proceeds
            wave_realized_proceeds += proceeds
            trades.append({
                "wave_id": wave_id,
                "date": dates[idx],
                "action": "SELL" if frac >= FULL_SELL_FRAC_EPS else "PARTIAL_SELL",
                "code": code,
                "weight_pct": 0.0,
                "price": round(px, 4),
                "amount": round(proceeds, 2),
                "batch_no": wave_batches_done,
                "reason": reason,
            })
        return total_proceeds

    for step_k, idx in enumerate(indices):
        if step_k > 0 and cash > 0:
            cash *= daily_cash_factor

        prev_idx = idx - 1
        if prev_idx >= 0:
            sig_entry = bool(entry_triggers[prev_idx])
            sig_nt_sell = bool(nt_sell_triggers[prev_idx])
            sig_pause = bool(nt_flow_pauses[prev_idx])
            prev_comp = float(comp_vals[prev_idx])
        else:
            sig_entry = sig_nt_sell = sig_pause = False
            prev_comp = float(comp_vals[idx])

        # --- Check EXIT & next staggered batch if wave is active ---
        if wave_active:
            wave_hold_days += 1
            prev_hold_val = _holdings_value_at(prev_idx, "adj_close")
            total_wave_val = wave_realized_proceeds + prev_hold_val
            wave_ret = (total_wave_val / wave_invested_cost - 1.0) if wave_invested_cost > 0 else 0.0
            if wave_ret > wave_peak_ret:
                wave_peak_ret = wave_ret

            exit_reason = None
            if cfg.use_nt_sell_exit and sig_nt_sell:
                exit_reason = "国家队三板大幅减持清仓"
            elif cfg.full_tp_pct is not None and wave_ret >= cfg.full_tp_pct:
                exit_reason = f"目标止盈(+{cfg.full_tp_pct*100:.0f}%)"
            elif (
                cfg.trailing_stop_trigger is not None
                and cfg.trailing_stop_dd is not None
                and wave_peak_ret >= cfg.trailing_stop_trigger
                and (wave_ret - wave_peak_ret) <= cfg.trailing_stop_dd
            ):
                exit_reason = f"移动止盈(峰值+{wave_peak_ret*100:.1f}%回落)"
            elif cfg.hard_stop_loss is not None and wave_ret <= cfg.hard_stop_loss and wave_batches_done >= cfg.hard_stop_min_batches:
                exit_reason = f"风控止损({cfg.hard_stop_loss*100:.0f}%)"
            elif cfg.max_hold_days is not None and wave_hold_days >= cfg.max_hold_days:
                exit_reason = f"到期退出({cfg.max_hold_days}日)"

            if exit_reason is not None:
                _sell_fraction(idx, 1.0, exit_reason)
                final_wave_ret = (wave_realized_proceeds / wave_invested_cost - 1.0) if wave_invested_cost > 0 else 0.0
                etf_label = ",".join(f"{c}({int(round(w*100))}%)" for c, w in wave_target_weights.items())
                waves.append({
                    "wave_id": wave_id,
                    "entry_date": wave_start_date,
                    "exit_date": dates[idx],
                    "hold_days": wave_hold_days,
                    "batches_used": wave_batches_done,
                    "etfs": etf_label,
                    "invested_amt": round(wave_invested_cost, 2),
                    "return_pct": round(final_wave_ret * 100, 2),
                    "peak_ret_pct": round(wave_peak_ret * 100, 2),
                    "win": final_wave_ret > 0,
                    "status": "CLOSED",
                    "exit_reason": exit_reason,
                })
                wave_active = False
                last_exit_day = step_k
            else:
                if (
                    cfg.partial_tp_pct is not None
                    and not wave_partial_tp_done
                    and wave_ret >= cfg.partial_tp_pct
                ):
                    _sell_fraction(
                        idx,
                        cfg.partial_tp_sell_frac,
                        f"分批止盈{cfg.partial_tp_sell_frac*100:.0f}%(+{cfg.partial_tp_pct*100:.0f}%)",
                    )
                    wave_partial_tp_done = True

                if wave_batches_done < cfg.num_batches and not wave_partial_tp_done:
                    days_since_last = step_k - wave_last_batch_day
                    dip_from_last = (prev_comp / wave_last_batch_ref - 1.0) if wave_last_batch_ref > 0 else 0.0
                    can_add = (not cfg.require_nt_not_selling_for_batch) or (not sig_pause)
                    if can_add and (days_since_last >= cfg.batch_interval_days or dip_from_last <= cfg.dip_accelerate_pct):
                        reason = (
                            f"逢低加速第{wave_batches_done+1}批({dip_from_last*100:.1f}%)"
                            if dip_from_last <= cfg.dip_accelerate_pct
                            else f"定时第{wave_batches_done+1}批建仓"
                        )
                        spent = _buy_tranche(idx, wave_batch_budget, wave_target_weights, reason)
                        if spent > 0:
                            wave_batches_done += 1
                            wave_last_batch_day = step_k
                            wave_last_batch_ref = prev_comp

        # --- If flat, check whether a NEW Three-Board National Team wave triggers ---
        if (not wave_active) and sig_entry and (step_k - last_exit_day >= cfg.cooldown_days) and (not sig_nt_sell):
            wave_id += 1
            wave_active = True
            wave_batches_done = 0
            wave_start_date = dates[idx]
            wave_start_equity = _portfolio_value_at(idx, "adj_open")
            wave_batch_budget = wave_start_equity / cfg.num_batches
            wave_invested_cost = 0.0
            wave_realized_proceeds = 0.0
            wave_peak_ret = 0.0
            wave_partial_tp_done = False
            wave_hold_days = 0
            wave_target_weights = _resolve_target_weights(idx, per_etf, cfg)

            spent = _buy_tranche(idx, wave_batch_budget, wave_target_weights, "国家队三板大买确认-第1批建仓")
            if spent > 0:
                wave_batches_done = 1
                wave_last_batch_day = step_k
                wave_last_batch_ref = prev_comp

        eod_hold = _holdings_value_at(idx, "adj_close")
        eod_eq = cash + eod_hold
        daily_rows.append({
            "date": dates[idx],
            "equity": eod_eq,
            "nav": eod_eq / initial_capital,
            "cash": cash,
            "holdings_val": eod_hold,
            "position_pct": eod_hold / eod_eq if eod_eq > 0 else 0.0,
            "benchmark_nav": comp_vals[idx] / bm_comp_start,
            "bm_510300_nav": p300_close[idx] / bm_300_start,
            "wave_active": wave_active,
            "batches_done": wave_batches_done if wave_active else 0,
            "est_nt_holdings_yi": sig_df["est_nt_holdings_yi"].iloc[idx],
            "est_nt_main_yi": sig_df["est_nt_main_yi"].iloc[idx],
            "est_nt_star_yi": sig_df["est_nt_star_yi"].iloc[idx],
            "est_nt_chinext_yi": sig_df["est_nt_chinext_yi"].iloc[idx],
            "est_nt_dual_yi": sig_df["est_nt_dual_yi"].iloc[idx],
            "nt_dual_weight_pct": sig_df["nt_dual_weight_pct"].iloc[idx],
            "all_board_aum_yi": sig_df["all_board_aum_yi"].iloc[idx],
            "core7_aum_yi": sig_df["core7_aum_yi"].iloc[idx],
            "flow_20d_yi": sig_df["flow_20d_yi"].iloc[idx],
            "flow_40d_yi": sig_df["flow_40d_yi"].iloc[idx],
            "flow_20d_pct": sig_df["flow_20d_pct"].iloc[idx],
            "flow_40d_pct": sig_df["flow_40d_pct"].iloc[idx],
            "p510300_close": sig_df["p510300_close"].iloc[idx],
            "comp_idx": comp_vals[idx],
        })

    if wave_active and wave_invested_cost > 0:
        last_idx = indices[-1]
        cur_val = wave_realized_proceeds + _holdings_value_at(last_idx, "adj_close")
        open_ret = cur_val / wave_invested_cost - 1.0
        etf_label = ",".join(f"{c}({int(round(w*100))}%)" for c, w in wave_target_weights.items())
        waves.append({
            "wave_id": wave_id,
            "entry_date": wave_start_date,
            "exit_date": dates[last_idx],
            "hold_days": wave_hold_days,
            "batches_used": wave_batches_done,
            "etfs": etf_label,
            "invested_amt": round(wave_invested_cost, 2),
            "return_pct": round(open_ret * 100, 2),
            "peak_ret_pct": round(max(wave_peak_ret, open_ret) * 100, 2),
            "win": open_ret > 0,
            "status": "OPEN",
            "exit_reason": "持仓中(实时)",
        })

    eq_df = pd.DataFrame(daily_rows)
    eq_df["peak_nav"] = eq_df["nav"].cummax()
    eq_df["drawdown"] = eq_df["nav"] / eq_df["peak_nav"] - 1.0
    eq_df["bm_peak"] = eq_df["benchmark_nav"].cummax()
    eq_df["bm_drawdown"] = eq_df["benchmark_nav"] / eq_df["bm_peak"] - 1.0
    eq_df["bm300_peak"] = eq_df["bm_510300_nav"].cummax()
    eq_df["bm300_drawdown"] = eq_df["bm_510300_nav"] / eq_df["bm300_peak"] - 1.0

    trades_df = pd.DataFrame(trades)
    waves_df = pd.DataFrame(waves)

    metrics = _compute_metrics(eq_df, waves_df, cash_rate)

    if idle_cash_rate_override is None and cfg.idle_cash_annual_rate > 0:
        zero_res = run_backtest(
            tracker_df, per_etf, cfg, start_date=start_date, end_date=end_date,
            initial_capital=initial_capital, idle_cash_rate_override=0.0,
        )
        metrics_zero = zero_res.metrics
    else:
        metrics_zero = metrics

    return BacktestResult(
        config=cfg,
        equity_df=eq_df,
        trades_df=trades_df,
        waves_df=waves_df,
        metrics=metrics,
        metrics_zero_cash=metrics_zero,
    )


def _compute_metrics(eq_df: pd.DataFrame, waves_df: pd.DataFrame, cash_rate: float) -> dict:
    """Compute standard institutional performance metrics."""
    n_days = len(eq_df)
    years = n_days / A_SHARE_TRADING_DAYS_PER_YEAR
    total_ret = eq_df["nav"].iloc[-1] - 1.0
    cagr = (eq_df["nav"].iloc[-1] ** (1.0 / max(years, MIN_ANNUALIZE_YEARS))) - 1.0

    bm_total_ret = eq_df["benchmark_nav"].iloc[-1] - 1.0
    bm_cagr = (eq_df["benchmark_nav"].iloc[-1] ** (1.0 / max(years, MIN_ANNUALIZE_YEARS))) - 1.0
    bm300_total_ret = eq_df["bm_510300_nav"].iloc[-1] - 1.0
    bm300_cagr = (eq_df["bm_510300_nav"].iloc[-1] ** (1.0 / max(years, MIN_ANNUALIZE_YEARS))) - 1.0

    daily_ret = eq_df["nav"].pct_change().dropna()
    ann_vol = daily_ret.std() * np.sqrt(A_SHARE_TRADING_DAYS_PER_YEAR)
    sharpe = (cagr - RISK_FREE_RATE) / ann_vol if ann_vol > SHARES_ZERO_EPS else 0.0

    max_dd = eq_df["drawdown"].min()
    bm_max_dd = eq_df["bm_drawdown"].min()
    bm300_max_dd = eq_df["bm300_drawdown"].min()
    calmar = cagr / abs(max_dd) if abs(max_dd) > SHARES_ZERO_EPS else 0.0
    avg_pos = eq_df["position_pct"].mean()

    closed = waves_df[waves_df["status"] == "CLOSED"] if len(waves_df) > 0 else pd.DataFrame()
    all_w = waves_df
    n_closed = len(closed)
    n_total_waves = len(all_w)

    if n_closed > 0:
        win_rate_closed = closed["win"].mean()
        avg_win = closed.loc[closed["win"], "return_pct"].mean() if closed["win"].any() else 0.0
        avg_loss = closed.loc[~closed["win"], "return_pct"].mean() if (~closed["win"]).any() else 0.0
        gross_profit = closed.loc[closed["return_pct"] > 0, "return_pct"].sum()
        gross_loss = abs(closed.loc[closed["return_pct"] < 0, "return_pct"].sum())
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (NO_LOSS_CAP_RATIO if gross_profit > 0 else 0.0)
        avg_wave_ret = closed["return_pct"].mean()
        avg_hold = closed["hold_days"].mean()
    else:
        win_rate_closed = avg_win = avg_loss = profit_factor = avg_wave_ret = avg_hold = 0.0

    win_rate_all = all_w["win"].mean() if n_total_waves > 0 else 0.0

    return {
        "years": round(years, 2),
        "cash_rate_pct": round(cash_rate * 100, 1),
        "total_return_pct": round(total_ret * 100, 2),
        "cagr_pct": round(cagr * 100, 2),
        "bm_total_return_pct": round(bm_total_ret * 100, 2),
        "bm_cagr_pct": round(bm_cagr * 100, 2),
        "bm300_total_return_pct": round(bm300_total_ret * 100, 2),
        "bm300_cagr_pct": round(bm300_cagr * 100, 2),
        "excess_return_pct": round((total_ret - bm_total_ret) * 100, 2),
        "ann_vol_pct": round(ann_vol * 100, 2),
        "sharpe": round(sharpe, 2),
        "max_dd_pct": round(max_dd * 100, 2),
        "bm_max_dd_pct": round(bm_max_dd * 100, 2),
        "bm300_max_dd_pct": round(bm300_max_dd * 100, 2),
        "calmar": round(calmar, 2),
        "avg_position_pct": round(avg_pos * 100, 1),
        "n_waves_closed": int(n_closed),
        "n_waves_total": int(n_total_waves),
        "win_rate_closed_pct": round(win_rate_closed * 100, 1),
        "win_rate_all_pct": round(win_rate_all * 100, 1),
        "avg_wave_ret_pct": round(avg_wave_ret, 2),
        "avg_win_pct": round(avg_win, 2),
        "avg_loss_pct": round(avg_loss, 2),
        "payoff_ratio": round(abs(avg_win / avg_loss), 2) if avg_loss < -1e-6 else (NO_LOSS_CAP_RATIO if avg_win > 0 else 0.0),
        "profit_factor": round(profit_factor, 2),
        "avg_hold_days": round(avg_hold, 1),
    }


def compute_monthly_dca_benchmark(
    tracker_df: pd.DataFrame,
    start_date: str = DEFAULT_BACKTEST_START_DATE,
    end_date: str = DEFAULT_BACKTEST_END_DATE,
    price_col: str = "comp_idx",
) -> dict:
    """Simulate equal monthly DCA into Three-Board Composite Index (or 510300) for honest benchmark comparison."""
    df = tracker_df[(tracker_df["date"] >= start_date) & (tracker_df["date"] <= end_date)].copy()
    df["ym"] = df["date"].str[:7]
    first_days = df.groupby("ym").first().reset_index()
    total_invested = len(first_days) * DCA_MONTHLY_AMOUNT_YUAN
    total_shares = (DCA_MONTHLY_AMOUNT_YUAN / (first_days[price_col] * (1 + ETF_COMMISSION_RATE + ETF_SLIPPAGE_RATE))).sum()
    final_val = total_shares * df[price_col].iloc[-1]
    total_ret = (final_val / total_invested - 1.0) * 100
    years = len(df) / A_SHARE_TRADING_DAYS_PER_YEAR
    return {
        "months": len(first_days),
        "total_return_on_cost_pct": round(total_ret, 2),
        "approx_cagr_pct": round(((final_val / total_invested) ** (1.0 / (years / 2.0)) - 1.0) * 100, 2),
    }
