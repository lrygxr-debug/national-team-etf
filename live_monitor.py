"""Live daily trading signal monitor for the All-Market Three-Board National Team ETF System.

Usage:
    python3 live_monitor.py            # Use cached data and print latest Three-Board trading signal
    python3 live_monitor.py --refresh  # Fetch latest official SSE/SZSE ETF shares & prices first
"""

import argparse

from backtester import run_backtest
from config import (
    DEFAULT_INITIAL_CAPITAL,
    DUAL_WEIGHT_BASELINE_DATE,
    MODERN_ERA_START_DATE,
    SSE_DEFAULT_WORKERS,
)
from data_fetcher import fetch_all_prices, fetch_sse_daily_shares
from national_team_tracker import build_multi_board_snapshot, build_national_team_dataset
from strategy import compute_regime_signals, get_default_strategies


def main():
    parser = argparse.ArgumentParser(description="国家队全市场三板宽基ETF跟随交易系统(主板+科创板+创业板重权统一版) - 每日盘前信号监控")
    parser.add_argument("--refresh", action="store_true", help="从上交所/深交所和行情源拉取最新交易日数据")
    parser.add_argument("--capital", type=float, default=DEFAULT_INITIAL_CAPITAL, help="参考总资金(元)，默认100万")
    args = parser.parse_args()

    if args.refresh:
        print("[REFRESH] 正在拉取最新宽基ETF行情与上交所/深交所官方份额数据...")
        prices = fetch_all_prices(force=True)
        trading_dates = prices["510300"]["date"].tolist()
        fetch_sse_daily_shares(trading_dates, force=False, max_workers=SSE_DEFAULT_WORKERS)

    tracker_df, per_etf = build_national_team_dataset()
    mb_df = build_multi_board_snapshot(tracker_df, per_etf, refresh_szse=args.refresh)
    strategies = get_default_strategies()
    core_cfg = strategies[0]  # S1_核心推荐_三板均衡左侧分批 (60%主板 + 20%科创 + 20%创业)
    sig_df = compute_regime_signals(tracker_df, core_cfg)

    res = run_backtest(
        tracker_df,
        per_etf,
        core_cfg,
        start_date=MODERN_ERA_START_DATE,
        end_date=str(tracker_df["date"].iloc[-1]),
        initial_capital=args.capital,
    )

    latest = sig_df.iloc[-1]
    eq_last = res.equity_df.iloc[-1]

    base_2025_rows = tracker_df[tracker_df["date"] <= DUAL_WEIGHT_BASELINE_DATE]
    dual_w_2025 = float(base_2025_rows["nt_dual_weight_pct"].iloc[-1]) if len(base_2025_rows) > 0 else 0.0
    dual_w_mult = (float(latest["nt_dual_weight_pct"]) / dual_w_2025) if dual_w_2025 > 0 else 0.0

    main_aum = mb_df[mb_df["board"].str.startswith("主板")]["aum_yi"].sum()
    star_aum = mb_df[mb_df["board"] == "科创板"]["aum_yi"].sum()
    chinext_aum = mb_df[mb_df["board"].str.startswith("创业板")]["aum_yi"].sum()
    total_15_aum = main_aum + star_aum + chinext_aum
    q4_star = mb_df[mb_df["board"] == "科创板"]["flow_q4_yi"].sum()
    q4_chinext = mb_df[mb_df["board"].str.startswith("创业板")]["flow_q4_yi"].sum()
    q4_main = mb_df[mb_df["board"].str.startswith("主板")]["flow_q4_yi"].sum()

    print("=" * 92)
    print(f"  国家队全市场三板宽基ETF跟随交易系统 (严格2025年报官方权重版) — 实时报告 ({latest['date']})")
    print("=" * 92)
    print(
        f"  [国家队估算持仓(含双创)] 总持仓: {latest['est_nt_holdings_yi']:,.1f} 亿元 | "
        f"主板: {latest['est_nt_main_yi']:,.1f}亿({latest['nt_main_weight_pct']:.1f}%) | "
        f"科创: {latest['est_nt_star_yi']:,.1f}亿({latest['nt_star_weight_pct']:.1f}%) | "
        f"创业: {latest['est_nt_chinext_yi']:,.1f}亿({latest['nt_chinext_weight_pct']:.1f}%)"
    )
    print(
        f"    · 双创国家队持仓合计: {latest['est_nt_dual_yi']:,.1f} 亿元 "
        f"(占国家队持仓权重 {latest['nt_dual_weight_pct']:.1f}%，较2025年底 {dual_w_2025:.1f}% 跃升 {dual_w_mult:.1f} 倍)"
    )
    print("    · 口径说明: 估算持仓基于8个官方披露锚点校准，仅用于持仓展示，不参与交易信号计算")
    print(f"  [全市场15只旗舰总规模] {total_15_aum:,.1f} 亿元 (2026Q4净流入 {q4_main+q4_star+q4_chinext:+,.1f} 亿，双创占 {(star_aum+chinext_aum)/total_15_aum*100:.1f}%)")
    print(f"    · 主板 (9只旗舰)  : {main_aum:8,.1f} 亿 ({main_aum/total_15_aum*100:4.1f}%) | Q4净流入: {q4_main:+8,.1f} 亿")
    print(f"    · 科创板 (2只50)  : {star_aum:8,.1f} 亿 ({star_aum/total_15_aum*100:4.1f}%) | Q4净流入: {q4_star:+8,.1f} 亿 (汇金588080近40日: {latest['star_huijin_flow_40d_yi']:+,.1f}亿)")
    print(f"    · 创业板 (4只旗舰): {chinext_aum:8,.1f} 亿 ({chinext_aum/total_15_aum*100:4.1f}%) | Q4净流入: {q4_chinext:+8,.1f} 亿 (汇金三只近40日: {latest['chinext_huijin_flow_40d_yi']:+,.1f}亿)")
    print("-" * 92)
    print(
        f"  [三板官方权重信号]  近20日: {latest['flow_20d_yi']:+,.1f}亿 ({latest['flow_20d_pct']*100:+.1f}%) | "
        f"近40日: {latest['flow_40d_yi']:+,.1f}亿 ({latest['flow_40d_pct']*100:+.1f}%) | "
        f"三板广度: {int(latest['breadth_buy_20d'])}/{int(latest['active_signal_channels'])}"
    )
    print(
        f"  [三板综合位置参考]  三板综合指数年内回撤: {latest['comp_dd_250d']*100:+.2f}% | "
        f"510300: {latest['p510300_close']:.3f} | 588080: {per_etf['588080']['close'].iloc[-1]:.3f} | 159915: {per_etf['159915']['close'].iloc[-1]:.3f}"
    )
    print("-" * 92)
    print("  [15只三板旗舰宽基ETF实时明细 (严格采用2025年报§9.2官方汇金占比作为信号权重)]")
    for _, r in mb_df.iterrows():
        f20_s = f"{r['flow_20d_yi']:+7.1f}亿" if r["flow_20d_yi"] == r["flow_20d_yi"] else "    N/A"
        fq4_s = f"{r['flow_q4_yi']:+7.1f}亿" if r["flow_q4_yi"] == r["flow_q4_yi"] else "    N/A"
        print(
            f"    [{r['board']:7s}] {r['code']} {r['name']:11s} | 汇金:{r['huijin_ratio_2025_pct']:4.1f}% | 权重:{r['signal_weight']:.2f} | "
            f"规模:{r['aum_yi']:7.1f}亿 | 20日:{f20_s} | Q4:{fq4_s}"
        )
    print("-" * 92)

    raw_buy = bool(latest["raw_nt_buy"])
    nt_sell = bool(latest["nt_sell_trigger"])
    wave_active = bool(eq_last["wave_active"])
    batches_done = int(eq_last["batches_done"])
    pos_pct = float(eq_last["position_pct"]) * 100
    w_main = int(round(core_cfg.target_weights.get("510300", 0.0) * 100))
    w_star = int(round(core_cfg.target_weights.get("588080", 0.0) * 100))
    w_cyb = int(round(core_cfg.target_weights.get("159915", 0.0) * 100))

    print(f"  [核心策略状态 ({core_cfg.name}) — {w_main}%主板(510300) + {w_star}%科创(588080) + {w_cyb}%创业(159915)]")
    print(f"    1. 三板国家队大买信号: {'[已触发]' if raw_buy else '[未触发]'} | 2. 三板减持警报: {'[触发警报!]' if nt_sell else '[无减持风险]'}")
    print(f"    3. 当前模拟持仓状态  : {'持仓中' if wave_active else '空仓(货币基金)'} | 批数: {batches_done}/{core_cfg.num_batches} | 仓位: {pos_pct:.1f}%")

    if nt_sell:
        verdict = "【风控清仓】全市场三板国家队主力通道出现大规模同步减持，建议主板+科创+创业全线跟随离场，资金转入货币基金防守。"
    elif wave_active:
        open_wave = res.waves_df.iloc[-1]
        tp_label = f"+{core_cfg.partial_tp_pct*100:.0f}%" if core_cfg.partial_tp_pct is not None else "目标"
        verdict = (
            f"【{batches_done}批建仓完成-三板持有待涨】本轮自 {open_wave['entry_date']} 起分{batches_done}批完成三板均衡建仓"
            f"（{w_main}%沪深300+{w_star}%科创50+{w_cyb}%创业板，当前实时浮盈亏 {open_wave['return_pct']:+.2f}%），"
            f"无国家队减持信号，继续持有等待{tp_label}分批止盈或三板减持离场信号。"
        )
    elif raw_buy:
        tranche_amt = args.capital / core_cfg.num_batches
        tranche_pct = int(round(100 / core_cfg.num_batches))
        verdict = (
            f"【启动三板分批跟买】建议次日开盘买入第1批({tranche_pct}%，约 {tranche_amt:,.0f} 元)，"
            f"按 {w_main}% 510300 + {w_star}% 588080 + {w_cyb}% 159915 同步建仓，"
            f"预留{core_cfg.num_batches - 1}批按每{core_cfg.batch_interval_days}交易日或综合指数回调{core_cfg.dip_accelerate_pct*100:.1f}%加速。"
        )
    else:
        verdict = "【空仓观望】未触发全市场三板国家队大额托底买入信号，资金配置货币基金/国债逆回购等待机会。"

    print(f"\n  >>> 今日行动建议: {verdict}")
    print("=" * 92)


if __name__ == "__main__":
    main()
