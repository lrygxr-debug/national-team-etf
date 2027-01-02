"""Run complete All-Market Three-Board empirical backtests, wave audits, ablation, sensitivity grid, and dashboard data export."""

import json
from dataclasses import replace

import numpy as np
import pandas as pd

from backtester import compute_monthly_dca_benchmark, run_backtest
from config import (
    A_SHARE_TRADING_DAYS_PER_YEAR,
    BATCH_ABLATION_SCHEDULE,
    DEFAULT_BACKTEST_END_DATE,
    DEFAULT_BACKTEST_START_DATE,
    DUAL_INNOV_ONLY_WEIGHTS,
    EXIT_SENS_DIP_ACCEL_GRID,
    EXIT_SENS_NT_SELL_GRID,
    EXIT_SENS_PARTIAL_TP_GRID,
    EXIT_SENS_TRAILING_DD_GRID,
    FLOW20_TO_FLOW40_RATIO,
    MB_CHART_DOWNSAMPLE_STEP,
    MODERN_ERA_START_DATE,
    OUTPUT_DIR,
    Q4_FLOW_ANCHOR_DATE,
    RISK_FREE_RATE,
    SENSITIVITY_DD_GRID,
    SENSITIVITY_FLOW40_GRID,
    STAR_ERA_START_DATE,
    WEEKLY_DOWNSAMPLE_STEP,
)
from national_team_tracker import (
    build_multi_board_snapshot,
    build_national_team_dataset,
    validate_against_official_benchmarks,
)
from strategy import StrategyConfig, compute_regime_signals, get_default_strategies

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def run_sensitivity_grid(
    tracker_df: pd.DataFrame,
    per_etf: dict[str, pd.DataFrame],
    base_cfg: StrategyConfig,
) -> pd.DataFrame:
    """Test parameter robustness across 20 combinations of Three-Board flow threshold & composite drawdown filter."""
    rows = []
    for f40 in SENSITIVITY_FLOW40_GRID:
        for dd in SENSITIVITY_DD_GRID:
            cfg = replace(
                base_cfg,
                name=f"f40={int(f40*100)}%_dd={int(dd*100)}%",
                flow_20d_pct_thresh=round(f40 * FLOW20_TO_FLOW40_RATIO, 3),
                flow_40d_pct_thresh=f40,
                min_dd_250d=dd,
            )
            res = run_backtest(
                tracker_df, per_etf, cfg, start_date=DEFAULT_BACKTEST_START_DATE, end_date=DEFAULT_BACKTEST_END_DATE
            )
            m = res.metrics
            m0 = res.metrics_zero_cash
            rows.append({
                "flow_40d_pct": f"{int(f40*100)}%",
                "min_dd_250d": f"{int(dd*100)}%",
                "waves": m["n_waves_closed"],
                "win_rate_pct": m["win_rate_closed_pct"],
                "total_ret_pct": m["total_return_pct"],
                "cagr_mmf_pct": m["cagr_pct"],
                "cagr_0cash_pct": m0["cagr_pct"],
                "max_dd_pct": m["max_dd_pct"],
                "sharpe": m["sharpe"],
                "profit_factor": m["profit_factor"],
                "avg_pos_pct": m["avg_position_pct"],
            })
    return pd.DataFrame(rows)


def run_exit_sensitivity_grid(
    tracker_df: pd.DataFrame,
    per_etf: dict[str, pd.DataFrame],
    base_cfg: StrategyConfig,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Audit robustness of empirical exit/risk parameters (partial TP x trailing DD, and NT sell x dip accel)."""
    tp_rows = []
    for ptp in EXIT_SENS_PARTIAL_TP_GRID:
        for tdd in EXIT_SENS_TRAILING_DD_GRID:
            ptp_lbl = "无分批止盈" if ptp is None else f"+{int(ptp*100)}%"
            cfg = replace(
                base_cfg,
                name=f"ptp={ptp_lbl}_tdd={int(tdd*100)}%",
                partial_tp_pct=ptp,
                trailing_stop_dd=tdd,
            )
            res = run_backtest(
                tracker_df, per_etf, cfg, start_date=DEFAULT_BACKTEST_START_DATE, end_date=DEFAULT_BACKTEST_END_DATE
            )
            m, m0 = res.metrics, res.metrics_zero_cash
            tp_rows.append({
                "partial_tp_pct": ptp_lbl,
                "trailing_stop_dd": f"{int(tdd*100)}%",
                "waves": m["n_waves_closed"],
                "win_rate_pct": m["win_rate_closed_pct"],
                "total_ret_pct": m["total_return_pct"],
                "cagr_mmf_pct": m["cagr_pct"],
                "cagr_0cash_pct": m0["cagr_pct"],
                "max_dd_pct": m["max_dd_pct"],
                "sharpe": m["sharpe"],
                "calmar": m["calmar"],
            })

    ctrl_rows = []
    for nts in EXIT_SENS_NT_SELL_GRID:
        for dip in EXIT_SENS_DIP_ACCEL_GRID:
            cfg = replace(
                base_cfg,
                name=f"nts={int(nts*100)}%_dip={dip*100:.1f}%",
                nt_sell_flow_20d_pct=nts,
                dip_accelerate_pct=dip,
            )
            res = run_backtest(
                tracker_df, per_etf, cfg, start_date=DEFAULT_BACKTEST_START_DATE, end_date=DEFAULT_BACKTEST_END_DATE
            )
            m, m0 = res.metrics, res.metrics_zero_cash
            ctrl_rows.append({
                "nt_sell_flow_20d_pct": f"{int(nts*100)}%",
                "dip_accelerate_pct": f"{dip*100:.1f}%",
                "waves": m["n_waves_closed"],
                "win_rate_pct": m["win_rate_closed_pct"],
                "total_ret_pct": m["total_return_pct"],
                "cagr_mmf_pct": m["cagr_pct"],
                "cagr_0cash_pct": m0["cagr_pct"],
                "max_dd_pct": m["max_dd_pct"],
                "sharpe": m["sharpe"],
                "calmar": m["calmar"],
            })
    return pd.DataFrame(tp_rows), pd.DataFrame(ctrl_rows)


def run_batch_comparison(
    tracker_df: pd.DataFrame,
    per_etf: dict[str, pd.DataFrame],
    base_cfg: StrategyConfig,
    start_date: str = DEFAULT_BACKTEST_START_DATE,
) -> pd.DataFrame:
    """Directly compare 1-shot all-in vs 2/3/4/5 staggered batches on identical Three-Board signals."""
    rows = []
    for n_b, interval in BATCH_ABLATION_SCHEDULE:
        cfg = replace(
            base_cfg,
            name=f"{n_b}批建仓",
            num_batches=n_b,
            batch_interval_days=interval,
        )
        res = run_backtest(tracker_df, per_etf, cfg, start_date=start_date, end_date=DEFAULT_BACKTEST_END_DATE)
        m = res.metrics
        m0 = res.metrics_zero_cash
        rows.append({
            "batches": f"{n_b}批 (每批{100//n_b}%)" if n_b > 1 else "1批 (一次性满仓)",
            "waves_closed": m["n_waves_closed"],
            "win_rate_pct": m["win_rate_closed_pct"],
            "total_ret_mmf_pct": m["total_return_pct"],
            "total_ret_0cash_pct": m0["total_return_pct"],
            "cagr_mmf_pct": m["cagr_pct"],
            "cagr_0cash_pct": m0["cagr_pct"],
            "max_dd_pct": m["max_dd_pct"],
            "sharpe": m["sharpe"],
            "calmar": m["calmar"],
            "avg_pos_pct": m["avg_position_pct"],
        })
    return pd.DataFrame(rows)


def run_multi_board_targets(
    tracker_df: pd.DataFrame,
    per_etf: dict[str, pd.DataFrame],
    s1_cfg: StrategyConfig,
    s2_cfg: StrategyConfig,
    s6_cfg: StrategyConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, dict, dict]:
    """Compare all 3 boards' flagship ETFs and combined Three-Board portfolios under the unified Three-Board signal."""
    targets = [
        ("主板-沪深300(510300)", replace(s1_cfg, trade_mode="single", target_etf="510300"), "510300"),
        ("主板-上证50(510050)", replace(s1_cfg, trade_mode="single", target_etf="510050"), "510050"),
        ("主板-中证500(510500)", replace(s1_cfg, trade_mode="single", target_etf="510500"), "510500"),
        ("主板-中证1000(512100)", replace(s1_cfg, trade_mode="single", target_etf="512100"), "512100"),
        ("科创板-易方达科创50(588080)", replace(s1_cfg, trade_mode="single", target_etf="588080"), "588080"),
        ("科创板-华夏科创50(588000)", replace(s1_cfg, trade_mode="single", target_etf="588000"), "588000"),
        ("创业板-易方达创业板(159915)", replace(s1_cfg, trade_mode="single", target_etf="159915"), "159915"),
        ("创业板-华安创业板50(159949)", replace(s1_cfg, trade_mode="single", target_etf="159949"), "159949"),
        ("创业板-广发创业板(159952)", replace(s1_cfg, trade_mode="single", target_etf="159952"), "159952"),
        ("★ S1三板均衡(60/20/20)", s1_cfg, "comp"),
        ("★ S2三板等权(33/33/33)", s2_cfg, "comp"),
        ("★ S6双创纯进攻(588080+159915)", s6_cfg, "dual"),
    ]

    out_tables = {}
    mb_series = {}
    sim6_series = {}
    w_star_dual = DUAL_INNOV_ONLY_WEIGHTS["588080"]
    w_cyb_dual = DUAL_INNOV_ONLY_WEIGHTS["159915"]

    for tag, start_dt in [("6y", STAR_ERA_START_DATE), ("3y", MODERN_ERA_START_DATE)]:
        rows = []
        eq_map = {}
        for label, cfg, bm_code in targets:
            res = run_backtest(tracker_df, per_etf, cfg, start_date=start_dt, end_date=DEFAULT_BACKTEST_END_DATE)
            m, m0 = res.metrics, res.metrics_zero_cash
            if bm_code == "comp":
                own_ret = m["bm_total_return_pct"]
                own_mdd = m["bm_max_dd_pct"]
            elif bm_code == "dual":
                e1 = per_etf["588080"].set_index("date")["adj_close"]
                e2 = per_etf["159915"].set_index("date")["adj_close"]
                sub_d = tracker_df[
                    (tracker_df["date"] >= start_dt) & (tracker_df["date"] <= DEFAULT_BACKTEST_END_DATE)
                ]["date"]
                d_ret = (
                    w_star_dual * e1.reindex(sub_d).pct_change().fillna(0)
                    + w_cyb_dual * e2.reindex(sub_d).pct_change().fillna(0)
                )
                d_nav = (1.0 + d_ret).cumprod()
                own_ret = round((d_nav.iloc[-1] - 1.0) * 100, 1)
                own_mdd = round((d_nav / d_nav.cummax() - 1.0).min() * 100, 1)
            else:
                ep = per_etf[bm_code]
                esub = ep[
                    (ep["date"] >= start_dt) & (ep["date"] <= DEFAULT_BACKTEST_END_DATE)
                ].dropna(subset=["adj_close"])
                own_ret = round((esub["adj_close"].iloc[-1] / esub["adj_close"].iloc[0] - 1.0) * 100, 1)
                own_mdd = round(((esub["adj_close"] / esub["adj_close"].cummax()) - 1.0).min() * 100, 1)

            rows.append({
                "label": label,
                "waves": f"{m['n_waves_closed']}/{m['n_waves_total']}",
                "wr": m["win_rate_closed_pct"],
                "tot": m["total_return_pct"],
                "cagr": m["cagr_pct"],
                "cagr0": m0["cagr_pct"],
                "mdd": m["max_dd_pct"],
                "sharpe": m["sharpe"],
                "own_ret": own_ret,
                "own_mdd": own_mdd,
            })
            if tag == "6y" and label in (
                "主板-沪深300(510300)",
                "科创板-易方达科创50(588080)",
                "创业板-易方达创业板(159915)",
                "★ S1三板均衡(60/20/20)",
                "★ S2三板等权(33/33/33)",
                "★ S6双创纯进攻(588080+159915)",
            ):
                eq_map[label] = res.equity_df
        out_tables[tag] = pd.DataFrame(rows)

        if tag == "6y":
            base_df = eq_map["★ S1三板均衡(60/20/20)"]
            n = len(base_df)
            keep = [i for i in range(n) if i == 0 or i == n - 1 or i % MB_CHART_DOWNSAMPLE_STEP == 0]
            main_bm = per_etf["510300"].set_index("date")["adj_close"].reindex(base_df["date"]).ffill().values
            star_bm = per_etf["588080"].set_index("date")["adj_close"].reindex(base_df["date"]).ffill().values
            cyb_bm = per_etf["159915"].set_index("date")["adj_close"].reindex(base_df["date"]).ffill().values
            mb_series = {
                "d": [base_df["date"].iloc[i] for i in keep],
                "s1": [round(float(eq_map["★ S1三板均衡(60/20/20)"]["nav"].iloc[i]), 3) for i in keep],
                "s2": [round(float(eq_map["★ S2三板等权(33/33/33)"]["nav"].iloc[i]), 3) for i in keep],
                "s6": [round(float(eq_map["★ S6双创纯进攻(588080+159915)"]["nav"].iloc[i]), 3) for i in keep],
                "main": [round(float(eq_map["主板-沪深300(510300)"]["nav"].iloc[i]), 3) for i in keep],
                "star": [round(float(eq_map["科创板-易方达科创50(588080)"]["nav"].iloc[i]), 3) for i in keep],
                "cyb": [round(float(eq_map["创业板-易方达创业板(159915)"]["nav"].iloc[i]), 3) for i in keep],
                "bm_comp": [round(float(base_df["benchmark_nav"].iloc[i]), 3) for i in keep],
                "bm_star": [round(float(star_bm[i] / star_bm[0]), 3) for i in keep],
                "bm_cyb": [round(float(cyb_bm[i] / cyb_bm[0]), 3) for i in keep],
            }
            keep_sim = [i for i in range(n) if i == 0 or i == n - 1 or i % WEEKLY_DOWNSAMPLE_STEP == 0]
            sim6_series = {
                "d": [base_df["date"].iloc[i] for i in keep_sim],
                "main": [round(float(eq_map["主板-沪深300(510300)"]["nav"].iloc[i]), 4) for i in keep_sim],
                "star": [round(float(eq_map["科创板-易方达科创50(588080)"]["nav"].iloc[i]), 4) for i in keep_sim],
                "cyb": [round(float(eq_map["创业板-易方达创业板(159915)"]["nav"].iloc[i]), 4) for i in keep_sim],
                "bm_main": [round(float(main_bm[i] / main_bm[0]), 4) for i in keep_sim],
                "bm_star": [round(float(star_bm[i] / star_bm[0]), 4) for i in keep_sim],
                "bm_cyb": [round(float(cyb_bm[i] / cyb_bm[0]), 4) for i in keep_sim],
            }

    return out_tables["6y"], out_tables["3y"], mb_series, sim6_series


def main():
    tracker_df, per_etf = build_national_team_dataset()
    mb_snap = build_multi_board_snapshot(tracker_df, per_etf, refresh_szse=False)
    strategies = get_default_strategies()
    s1_cfg, s2_cfg, s3_cfg, s4_cfg, s5_cfg, s6_cfg, s7_cfg = strategies

    print("=" * 106)
    print("1. 官方披露持仓对比验证 (三板拆分: 主板 + 科创板 + 创业板)")
    print("=" * 106)
    val_df = validate_against_official_benchmarks(tracker_df)
    print(val_df.to_string(index=False))

    # --- Full 12-year period: 2015-04-01 to 2026-12-28 ---
    print("\n" + "=" * 106)
    print("2. 全策略三板实证对比 (2015-04-01 至 2026-12-28，近12年，全策略含双创，严格T+1开盘成交)")
    print("=" * 106)
    summary_full = []
    full_results = {}
    for cfg in strategies:
        res = run_backtest(
            tracker_df, per_etf, cfg, start_date=DEFAULT_BACKTEST_START_DATE, end_date=DEFAULT_BACKTEST_END_DATE
        )
        full_results[cfg.name] = res
        m = res.metrics
        m0 = res.metrics_zero_cash
        summary_full.append({
            "策略名称": cfg.name,
            "已完结波段": m["n_waves_closed"],
            "波段胜率%": m["win_rate_closed_pct"],
            "盈亏比": m["payoff_ratio"],
            "获利因子": m["profit_factor"],
            "总收益(含2%货基)%": m["total_return_pct"],
            "年化(含货基)%": m["cagr_pct"],
            "总收益(0%现金)%": m0["total_return_pct"],
            "年化(0%现金)%": m0["cagr_pct"],
            "最大回撤%": m["max_dd_pct"],
            "夏普": m["sharpe"],
            "卡玛": m["calmar"],
            "平均仓位%": m["avg_position_pct"],
            "均持仓天": m["avg_hold_days"],
        })

    bm_ref = full_results[s1_cfg.name].metrics
    bm_eq = full_results[s1_cfg.name].equity_df
    rf_pct = RISK_FREE_RATE * 100.0
    bm_comp_vol = bm_eq["benchmark_nav"].pct_change().dropna().std() * np.sqrt(A_SHARE_TRADING_DAYS_PER_YEAR) * 100
    bm_comp_sh = round((bm_ref["bm_cagr_pct"] - rf_pct) / bm_comp_vol, 2) if bm_comp_vol > 0 else 0.0
    bm300_vol = bm_eq["bm_510300_nav"].pct_change().dropna().std() * np.sqrt(A_SHARE_TRADING_DAYS_PER_YEAR) * 100
    bm300_sh = round((bm_ref["bm300_cagr_pct"] - rf_pct) / bm300_vol, 2) if bm300_vol > 0 else 0.0

    summary_full.append({
        "策略名称": "基准A_三板综合指数(60/20/20)买入持有",
        "已完结波段": 1,
        "波段胜率%": 100.0,
        "盈亏比": np.nan,
        "获利因子": np.nan,
        "总收益(含2%货基)%": bm_ref["bm_total_return_pct"],
        "年化(含货基)%": bm_ref["bm_cagr_pct"],
        "总收益(0%现金)%": bm_ref["bm_total_return_pct"],
        "年化(0%现金)%": bm_ref["bm_cagr_pct"],
        "最大回撤%": bm_ref["bm_max_dd_pct"],
        "夏普": bm_comp_sh,
        "卡玛": round(bm_ref["bm_cagr_pct"] / abs(bm_ref["bm_max_dd_pct"]), 2),
        "平均仓位%": 100.0,
        "均持仓天": len(bm_eq),
    })
    summary_full.append({
        "策略名称": "基准B_沪深300ETF(510300)买入持有",
        "已完结波段": 1,
        "波段胜率%": 100.0,
        "盈亏比": np.nan,
        "获利因子": np.nan,
        "总收益(含2%货基)%": bm_ref["bm300_total_return_pct"],
        "年化(含货基)%": bm_ref["bm300_cagr_pct"],
        "总收益(0%现金)%": bm_ref["bm300_total_return_pct"],
        "年化(0%现金)%": bm_ref["bm300_cagr_pct"],
        "最大回撤%": bm_ref["bm300_max_dd_pct"],
        "夏普": bm300_sh,
        "卡玛": round(bm_ref["bm300_cagr_pct"] / abs(bm_ref["bm300_max_dd_pct"]), 2),
        "平均仓位%": 100.0,
        "均持仓天": len(bm_eq),
    })
    summary_full_df = pd.DataFrame(summary_full)
    print(summary_full_df.to_string(index=False))

    dca_comp = compute_monthly_dca_benchmark(
        tracker_df, DEFAULT_BACKTEST_START_DATE, DEFAULT_BACKTEST_END_DATE, price_col="comp_idx"
    )
    dca_300 = compute_monthly_dca_benchmark(
        tracker_df, DEFAULT_BACKTEST_START_DATE, DEFAULT_BACKTEST_END_DATE, price_col="p510300_adj_open"
    )
    print(f"\n[对比基准] 三板综合指数每月定投 ({dca_comp['months']}期): 累计={dca_comp['total_return_on_cost_pct']:+.2f}%, 约年化={dca_comp['approx_cagr_pct']:+.2f}%")
    print(f"[对比基准] 沪深300每月定投 ({dca_300['months']}期): 累计={dca_300['total_return_on_cost_pct']:+.2f}%, 约年化={dca_300['approx_cagr_pct']:+.2f}%")

    # --- Modern Huijin Quasi-Stabilization Era: 2023-10-01 to 2026-12-28 ---
    print("\n" + "=" * 106)
    print("3. 汇金全面ETF平准基金时代专项回测 (2023-10-01 至 2026-12-28，双创权重全面生效期)")
    print("=" * 106)
    summary_modern = []
    modern_results = {}
    for cfg in strategies:
        res = run_backtest(
            tracker_df, per_etf, cfg, start_date=MODERN_ERA_START_DATE, end_date=DEFAULT_BACKTEST_END_DATE
        )
        modern_results[cfg.name] = res
        m = res.metrics
        m0 = res.metrics_zero_cash
        summary_modern.append({
            "策略名称": cfg.name,
            "完结/总波段": f"{m['n_waves_closed']}/{m['n_waves_total']}",
            "完结胜率%": m["win_rate_closed_pct"],
            "总收益(含货基)%": m["total_return_pct"],
            "年化(含货基)%": m["cagr_pct"],
            "年化(0%现金)%": m0["cagr_pct"],
            "最大回撤%": m["max_dd_pct"],
            "夏普": m["sharpe"],
            "平均仓位%": m["avg_position_pct"],
        })
    bm_m = modern_results[s1_cfg.name].metrics
    summary_modern.append({
        "策略名称": "基准A_三板综合指数(60/20/20)买入持有",
        "完结/总波段": "1/1",
        "完结胜率%": 100.0,
        "总收益(含货基)%": bm_m["bm_total_return_pct"],
        "年化(含货基)%": bm_m["bm_cagr_pct"],
        "年化(0%现金)%": bm_m["bm_cagr_pct"],
        "最大回撤%": bm_m["bm_max_dd_pct"],
        "夏普": np.nan,
        "平均仓位%": 100.0,
    })
    summary_modern.append({
        "策略名称": "基准B_沪深300ETF买入持有",
        "完结/总波段": "1/1",
        "完结胜率%": 100.0,
        "总收益(含货基)%": bm_m["bm300_total_return_pct"],
        "年化(含货基)%": bm_m["bm300_cagr_pct"],
        "年化(0%现金)%": bm_m["bm300_cagr_pct"],
        "最大回撤%": bm_m["bm300_max_dd_pct"],
        "夏普": np.nan,
        "平均仓位%": 100.0,
    })
    summary_modern_df = pd.DataFrame(summary_modern)
    print(summary_modern_df.to_string(index=False))

    # --- Wave-by-wave audits (Three-Board S1, S2, S3, S5, S6 + Single-Board STAR/ChiNext/Main) ---
    s1_res = full_results[s1_cfg.name]
    s2_res = full_results[s2_cfg.name]
    s3_res = full_results[s3_cfg.name]
    s4_res = full_results[s4_cfg.name]
    s5_res = full_results[s5_cfg.name]
    s6_res = full_results[s6_cfg.name]
    s7_res = full_results[s7_cfg.name]

    star_res_6y = run_backtest(
        tracker_df, per_etf, replace(s1_cfg, trade_mode="single", target_etf="588080"),
        STAR_ERA_START_DATE, DEFAULT_BACKTEST_END_DATE,
    )
    cyb_res_12y = run_backtest(
        tracker_df, per_etf, replace(s1_cfg, trade_mode="single", target_etf="159915"),
        DEFAULT_BACKTEST_START_DATE, DEFAULT_BACKTEST_END_DATE,
    )
    main_res_12y = run_backtest(
        tracker_df, per_etf, replace(s1_cfg, trade_mode="single", target_etf="510300"),
        DEFAULT_BACKTEST_START_DATE, DEFAULT_BACKTEST_END_DATE,
    )

    print("\n=== 逐笔波段审计: S1_核心推荐_三板均衡左侧分批 (60/20/20, 2015-2026) ===")
    print(s1_res.waves_df.to_string(index=False))
    print("\n=== 逐笔波段审计: S5_全市场三板强流轮动版 (2015-2026) ===")
    print(s5_res.waves_df.to_string(index=False))
    print("\n=== 逐笔波段审计: S6_双创纯进攻版 (科创50+创业板, 2015-2026) ===")
    print(s6_res.waves_df.to_string(index=False))

    # --- Batching ablation on Three-Board S1 (12y & 6y) ---
    print("\n" + "=" * 106)
    print("4. 分批建仓消融实验 (基于 S1_核心推荐_三板均衡，含双创，2015-2026)")
    print("=" * 106)
    batch_df = run_batch_comparison(tracker_df, per_etf, s1_cfg, start_date=DEFAULT_BACKTEST_START_DATE)
    batch_6y_df = run_batch_comparison(tracker_df, per_etf, s1_cfg, start_date=STAR_ERA_START_DATE)
    print(batch_df.to_string(index=False))
    print("\n[科创板上市以来 2021-2026 分批消融]")
    print(batch_6y_df.to_string(index=False))

    # --- 20-param entry sensitivity grid + 36-param exit/risk sensitivity grids on Three-Board S1 ---
    print("\n" + "=" * 106)
    print("5. 20组入场参数敏感性检验 (基于 S1_核心推荐_三板均衡，含双创，2015-2026)")
    print("=" * 106)
    sens_df = run_sensitivity_grid(tracker_df, per_etf, s1_cfg)
    print(sens_df.to_string(index=False))
    print(
        f"\n[入场稳健性] 20组参数中: 正夏普占比={(sens_df['sharpe']>0).mean()*100:.0f}%, "
        f"胜率中位数={sens_df['win_rate_pct'].median():.1f}%, "
        f"年化(含货基)中位数={sens_df['cagr_mmf_pct'].median():.2f}%, "
        f"年化(0%现金)中位数={sens_df['cagr_0cash_pct'].median():.2f}%, "
        f"最大回撤中位数={sens_df['max_dd_pct'].median():.2f}%"
    )

    print("\n" + "=" * 106)
    print("5B. 止盈与离场/加仓经验参数敏感性验证 (分批止盈 x 移动回撤 20组 + 减持阈值 x 逢低加速 16组)")
    print("=" * 106)
    exit_tp_df, exit_ctrl_df = run_exit_sensitivity_grid(tracker_df, per_etf, s1_cfg)
    print("[止盈/移动回撤 20组]")
    print(exit_tp_df.to_string(index=False))
    print(
        f"\n[止盈稳健性] 20组参数中: 正夏普占比={(exit_tp_df['sharpe']>0).mean()*100:.0f}%, "
        f"胜率中位数={exit_tp_df['win_rate_pct'].median():.1f}%, "
        f"年化(含货基)中位数={exit_tp_df['cagr_mmf_pct'].median():.2f}%, "
        f"年化区间=[{exit_tp_df['cagr_mmf_pct'].min():.2f}%, {exit_tp_df['cagr_mmf_pct'].max():.2f}%], "
        f"最大回撤中位数={exit_tp_df['max_dd_pct'].median():.2f}%"
    )
    print("\n[国家队减持清仓阈值 x 逢低加速加仓 16组]")
    print(exit_ctrl_df.to_string(index=False))
    print(
        f"\n[离场/加速稳健性] 16组参数中: 正夏普占比={(exit_ctrl_df['sharpe']>0).mean()*100:.0f}%, "
        f"胜率中位数={exit_ctrl_df['win_rate_pct'].median():.1f}%, "
        f"年化(含货基)中位数={exit_ctrl_df['cagr_mmf_pct'].median():.2f}%, "
        f"年化区间=[{exit_ctrl_df['cagr_mmf_pct'].min():.2f}%, {exit_ctrl_df['cagr_mmf_pct'].max():.2f}%], "
        f"最大回撤中位数={exit_ctrl_df['max_dd_pct'].median():.2f}%"
    )

    # --- Multi-board 12-target PK table (6y & 3y) under unified Three-Board signal ---
    print("\n" + "=" * 106)
    print("6. 三板横向大PK (在严格2025年报官方权重三板信号下的单标的与组合表现)")
    print("=" * 106)
    mb6_df, mb3_df, mb_series, sim6_series = run_multi_board_targets(tracker_df, per_etf, s1_cfg, s2_cfg, s6_cfg)
    print("[2021-2026 全6年]")
    print(mb6_df.to_string(index=False))
    print("\n[2023-2026 汇金平准3.25年]")
    print(mb3_df.to_string(index=False))

    # --- Save all structured CSVs ---
    summary_full_df.to_csv(OUTPUT_DIR / "strategy_comparison_2015_2026.csv", index=False)
    summary_modern_df.to_csv(OUTPUT_DIR / "strategy_comparison_2023_2026.csv", index=False)
    s1_res.waves_df.to_csv(OUTPUT_DIR / "s1_waves_2015_2026.csv", index=False)
    s1_res.trades_df.to_csv(OUTPUT_DIR / "s1_trades_2015_2026.csv", index=False)
    s2_res.waves_df.to_csv(OUTPUT_DIR / "s2_waves_2015_2026.csv", index=False)
    s5_res.waves_df.to_csv(OUTPUT_DIR / "s5_waves_2015_2026.csv", index=False)
    s6_res.waves_df.to_csv(OUTPUT_DIR / "s6_waves_2015_2026.csv", index=False)
    sens_df.to_csv(OUTPUT_DIR / "sensitivity_grid.csv", index=False)
    exit_tp_df.to_csv(OUTPUT_DIR / "exit_tp_sensitivity.csv", index=False)
    exit_ctrl_df.to_csv(OUTPUT_DIR / "exit_ctrl_sensitivity.csv", index=False)
    batch_df.to_csv(OUTPUT_DIR / "batch_ablation.csv", index=False)
    batch_6y_df.to_csv(OUTPUT_DIR / "batch_ablation_6y.csv", index=False)
    val_df.to_csv(OUTPUT_DIR / "huijin_calibration.csv", index=False)
    mb_snap.to_csv(OUTPUT_DIR / "multi_board_snapshot_15etfs.csv", index=False)
    mb6_df.to_csv(OUTPUT_DIR / "multi_board_backtest_6y.csv", index=False)
    mb3_df.to_csv(OUTPUT_DIR / "multi_board_backtest_3y.csv", index=False)

    # Daily equity curves & Three-Board National Team holdings
    eq_merged = s1_res.equity_df[[
        "date", "nav", "benchmark_nav", "bm_510300_nav", "drawdown", "bm_drawdown",
        "position_pct", "est_nt_holdings_yi", "est_nt_main_yi", "est_nt_star_yi",
        "est_nt_chinext_yi", "est_nt_dual_yi", "nt_dual_weight_pct",
        "all_board_aum_yi", "flow_20d_yi", "flow_40d_yi", "flow_20d_pct", "flow_40d_pct",
        "p510300_close", "comp_idx"
    ]].copy()
    eq_merged = eq_merged.rename(columns={"nav": "s1_nav", "drawdown": "s1_drawdown"})
    eq_merged["s2_nav"] = s2_res.equity_df["nav"].values
    eq_merged["s3_nav"] = s3_res.equity_df["nav"].values
    eq_merged["s4_nav"] = s4_res.equity_df["nav"].values
    eq_merged["s5_nav"] = s5_res.equity_df["nav"].values
    eq_merged["s6_nav"] = s6_res.equity_df["nav"].values
    eq_merged["s7_nav"] = s7_res.equity_df["nav"].values
    eq_merged.to_csv(OUTPUT_DIR / "daily_equity_curves.csv", index=False)

    # Downsampled weekly series (~570 points) for fast, crisp HTML Canvas rendering
    weekly = eq_merged.iloc[::WEEKLY_DOWNSAMPLE_STEP].copy()
    if weekly["date"].iloc[-1] != eq_merged["date"].iloc[-1]:
        weekly = pd.concat([weekly, eq_merged.iloc[[-1]]], ignore_index=True)

    latest = tracker_df.iloc[-1]
    sig_s1 = compute_regime_signals(tracker_df, s1_cfg).iloc[-1]
    s1_open = s1_res.waves_df.iloc[-1]
    i_q3 = tracker_df[tracker_df["date"] <= Q4_FLOW_ANCHOR_DATE].index[-1]
    q4_nt_m = float(latest["est_nt_main_yi"] - tracker_df["est_nt_main_yi"].iloc[i_q3])
    q4_nt_s = float(latest["est_nt_star_yi"] - tracker_df["est_nt_star_yi"].iloc[i_q3])
    q4_nt_c = float(latest["est_nt_chinext_yi"] - tracker_df["est_nt_chinext_yi"].iloc[i_q3])
    q4_nt_tot = q4_nt_m + q4_nt_s + q4_nt_c

    live_snapshot = {
        "as_of_date": str(latest["date"]),
        "p510300_close": round(float(latest["p510300_close"]), 3),
        "p588080_close": round(float(per_etf["588080"]["close"].iloc[-1]), 3),
        "p159915_close": round(float(per_etf["159915"]["close"].iloc[-1]), 3),
        "comp_dd250_pct": round(float(latest["comp_dd_250d"]) * 100, 2),
        "all_board_aum_yi": round(float(latest["all_board_aum_yi"]), 1),
        "est_nt_holdings_yi": round(float(latest["est_nt_holdings_yi"]), 1),
        "est_nt_main_yi": round(float(latest["est_nt_main_yi"]), 1),
        "est_nt_star_yi": round(float(latest["est_nt_star_yi"]), 1),
        "est_nt_chinext_yi": round(float(latest["est_nt_chinext_yi"]), 1),
        "est_nt_dual_yi": round(float(latest["est_nt_dual_yi"]), 1),
        "nt_main_weight_pct": round(float(latest["nt_main_weight_pct"]), 1),
        "nt_star_weight_pct": round(float(latest["nt_star_weight_pct"]), 1),
        "nt_chinext_weight_pct": round(float(latest["nt_chinext_weight_pct"]), 1),
        "nt_dual_weight_pct": round(float(latest["nt_dual_weight_pct"]), 1),
        "q4_nt_main_yi": round(q4_nt_m, 1),
        "q4_nt_star_yi": round(q4_nt_s, 1),
        "q4_nt_chinext_yi": round(q4_nt_c, 1),
        "q4_nt_dual_pct": round((q4_nt_s + q4_nt_c) / q4_nt_tot * 100, 1) if q4_nt_tot > 0 else 0.0,
        "daily_flow_yi": round(float(latest["daily_flow_yi"]), 1),
        "flow_20d_yi": round(float(latest["flow_20d_yi"]), 1),
        "flow_40d_yi": round(float(latest["flow_40d_yi"]), 1),
        "flow_20d_pct": round(float(latest["flow_20d_pct"]) * 100, 1),
        "flow_40d_pct": round(float(latest["flow_40d_pct"]) * 100, 1),
        "main_flow_40d_yi": round(float(latest["main_flow_40d_yi"]), 1),
        "star_huijin_flow_40d_yi": round(float(latest["star_huijin_flow_40d_yi"]), 1),
        "chinext_huijin_flow_40d_yi": round(float(latest["chinext_huijin_flow_40d_yi"]), 1),
        "dual_flow_40d_yi": round(float(latest["dual_flow_40d_yi"]), 1),
        "breadth_buy_20d": int(latest["breadth_buy_20d"]),
        "active_signal_channels": int(latest["active_signal_channels"]),
        "raw_nt_buy_active": bool(sig_s1["raw_nt_buy"]),
        "nt_sell_active": bool(sig_s1["nt_sell_trigger"]),
        "s1_wave_active": bool(s1_res.equity_df["wave_active"].iloc[-1]),
        "s1_batches_done": int(s1_res.equity_df["batches_done"].iloc[-1]),
        "s1_position_pct": round(float(s1_res.equity_df["position_pct"].iloc[-1]) * 100, 1),
        "s1_open_entry_date": str(s1_open["entry_date"]),
        "s1_open_ret_pct": float(s1_open["return_pct"]),
    }
    with open(OUTPUT_DIR / "live_snapshot.json", "w", encoding="utf-8") as f:
        json.dump(live_snapshot, f, ensure_ascii=False, indent=2)

    def _pack_waves(wdf: pd.DataFrame) -> list[dict]:
        return [
            {
                "id": int(r["wave_id"]),
                "in": str(r["entry_date"]),
                "out": str(r["exit_date"]),
                "d": int(r["hold_days"]),
                "b": int(r["batches_used"]),
                "etf": str(r["etfs"]),
                "pk": float(r["peak_ret_pct"]),
                "ret": float(r["return_pct"]),
                "st": str(r["status"]),
                "rs": str(r["exit_reason"]),
            }
            for _, r in wdf.iterrows()
        ]

    dashboard_payload = {
        "live": live_snapshot,
        "summaryFull": summary_full_df.replace({np.nan: None}).to_dict("records"),
        "summaryModern": summary_modern_df.replace({np.nan: None}).to_dict("records"),
        "dcaComp": dca_comp,
        "dca300": dca_300,
        "calibration": val_df.to_dict("records"),
        "multiBoard15": mb_snap.replace({np.nan: None}).to_dict("records"),
        "multiBoard6y": mb6_df.to_dict("records"),
        "multiBoard3y": mb3_df.to_dict("records"),
        "mbSeries": mb_series,
        "waves": {
            "s1": _pack_waves(s1_res.waves_df),
            "s2": _pack_waves(s2_res.waves_df),
            "s3": _pack_waves(s3_res.waves_df),
            "s5": _pack_waves(s5_res.waves_df),
            "s6": _pack_waves(s6_res.waves_df),
            "star": _pack_waves(star_res_6y.waves_df),
            "cyb": _pack_waves(cyb_res_12y.waves_df),
            "main": _pack_waves(main_res_12y.waves_df),
        },
        "batchAblation": batch_df.to_dict("records"),
        "batchAblation6y": batch_6y_df.to_dict("records"),
        "sensitivity": sens_df.to_dict("records"),
        "exitSensTp": exit_tp_df.to_dict("records"),
        "exitSensCtrl": exit_ctrl_df.to_dict("records"),
        "series": {
            "d": weekly["date"].tolist(),
            "s1": [round(float(x), 4) for x in weekly["s1_nav"].tolist()],
            "s2": [round(float(x), 4) for x in weekly["s2_nav"].tolist()],
            "s3": [round(float(x), 4) for x in weekly["s3_nav"].tolist()],
            "s4": [round(float(x), 4) for x in weekly["s4_nav"].tolist()],
            "s5": [round(float(x), 4) for x in weekly["s5_nav"].tolist()],
            "s6": [round(float(x), 4) for x in weekly["s6_nav"].tolist()],
            "s7": [round(float(x), 4) for x in weekly["s7_nav"].tolist()],
            "bm": [round(float(x), 4) for x in weekly["benchmark_nav"].tolist()],
            "bm300": [round(float(x), 4) for x in weekly["bm_510300_nav"].tolist()],
            "dd1": [round(float(x) * 100, 2) for x in weekly["s1_drawdown"].tolist()],
            "ddb": [round(float(x) * 100, 2) for x in weekly["bm_drawdown"].tolist()],
            "pos": [round(float(x) * 100, 1) for x in weekly["position_pct"].tolist()],
            "nt_m": [round(float(x), 1) for x in weekly["est_nt_main_yi"].tolist()],
            "nt_s": [round(float(x), 1) for x in weekly["est_nt_star_yi"].tolist()],
            "nt_c": [round(float(x), 1) for x in weekly["est_nt_chinext_yi"].tolist()],
            "nt": [round(float(x), 1) for x in weekly["est_nt_holdings_yi"].tolist()],
            "dw": [round(float(x), 1) for x in weekly["nt_dual_weight_pct"].tolist()],
            "f40p": [round(float(x) * 100, 1) if pd.notna(x) else 0.0 for x in weekly["flow_40d_pct"].tolist()],
            "cidx": [round(float(x), 3) for x in weekly["comp_idx"].tolist()],
        },
        "sim6": sim6_series,
    }
    with open(OUTPUT_DIR / "dashboard_data.json", "w", encoding="utf-8") as f:
        json.dump(dashboard_payload, f, ensure_ascii=False, separators=(",", ":"))
    print(f"\n[SAVED] Complete Three-Board research outputs & dashboard_data.json exported to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
