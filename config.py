"""Configuration for the All-Market Three-Board National Team Broad-Based ETF Trading System.

Covers Main Board (主板), STAR Market (科创板), and ChiNext (创业板) with official
2025 Fund Annual Report (§9.2) Central Huijin ownership ratios and re-weighted
modern Dual-Innovation stabilization weights.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

# Official SSE flagship broad-based ETFs (daily official SSE shares available 2015/2020-2026)
# official_huijin_ratio_2025: Verified from 2025 Fund Annual Reports §9.2 (中央汇金投资 + 汇金资管 + 汇金单一计划)
# signal_weight_modern: Re-weighted institutional relevance for the 2024-2026 Three-Board stabilization era
SSE_TRACKED_ETFS = {
    "510300": {
        "name": "华泰柏瑞沪深300ETF",
        "short_name": "沪深300(华泰)",
        "yf_symbol": "510300.SS",
        "index": "CSI300",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.8276,   # 735.13亿份 (汇金资管42.62% + 汇金投资40.14%)
        "signal_weight_modern": 0.8276,
    },
    "510310": {
        "name": "易方达沪深300ETF",
        "short_name": "沪深300(易方达)",
        "yf_symbol": "510310.SS",
        "index": "CSI300",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.8527,   # 561.48亿份
        "signal_weight_modern": 0.8527,
    },
    "510330": {
        "name": "华夏沪深300ETF",
        "short_name": "沪深300(华夏)",
        "yf_symbol": "510330.SS",
        "index": "CSI300",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.8862,   # 420.28亿份
        "signal_weight_modern": 0.8862,
    },
    "510050": {
        "name": "华夏上证50ETF",
        "short_name": "上证50(华夏)",
        "yf_symbol": "510050.SS",
        "index": "SSE50",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.8605,   # 487.59亿份
        "signal_weight_modern": 0.8605,
    },
    "510500": {
        "name": "南方中证500ETF",
        "short_name": "中证500(南方)",
        "yf_symbol": "510500.SS",
        "index": "CSI500",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.7558,   # 144.07亿份
        "signal_weight_modern": 0.7558,
    },
    "512100": {
        "name": "南方中证1000ETF",
        "short_name": "中证1000(南方)",
        "yf_symbol": "512100.SS",
        "index": "CSI1000",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.8643,   # 221.69亿份
        "signal_weight_modern": 0.8643,
    },
    "510180": {
        "name": "华安上证180ETF",
        "short_name": "上证180(华安)",
        "yf_symbol": "510180.SS",
        "index": "SSE180",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.9193,   # 52.32亿份
        "signal_weight_modern": 0.9193,
    },
    "588080": {
        "name": "易方达科创50ETF",
        "short_name": "科创50(易方达)",
        "yf_symbol": "588080.SS",
        "index": "STAR50",
        "board": "科创板",
        "huijin_weight_tier": 1,                # Official Huijin STAR50 flagship!
        "official_huijin_ratio_2025": 0.4195,   # 216.07亿份 (汇金投资22.92% + 汇金资管19.03%)
        "signal_weight_modern": 0.7500,         # Re-weighted for 2024-2026 Dual-Innovation stabilization regime
    },
    "588000": {
        "name": "华夏科创50ETF",
        "short_name": "科创50(华夏)",
        "yf_symbol": "588000.SS",
        "index": "STAR50",
        "board": "科创板",
        "huijin_weight_tier": 3,                # 2025 Annual Report: Huijin NOT in top 10 (0.00%, retail-heavy)
        "official_huijin_ratio_2025": 0.0000,
        "signal_weight_modern": 0.0000,         # Zero weight in signal pool to prevent retail dip-buying noise!
    },
}

# SZSE flagship broad-based ETFs (Main Board + ChiNext; OHLCV + quarterly scales + live SZSE daily scale)
SZSE_BENCHMARK_ETFS = {
    "159919": {
        "name": "嘉实沪深300ETF",
        "short_name": "沪深300(嘉实)",
        "yf_symbol": "159919.SZ",
        "index": "CSI300",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.8727,   # 356.23亿份
        "signal_weight_modern": 0.8727,
        "sse_flow_proxy": "510300",
    },
    "159845": {
        "name": "华夏中证1000ETF",
        "short_name": "中证1000(华夏)",
        "yf_symbol": "159845.SZ",
        "index": "CSI1000",
        "board": "主板",
        "huijin_weight_tier": 1,
        "official_huijin_ratio_2025": 0.8615,   # 137.26亿份
        "signal_weight_modern": 0.8615,
        "sse_flow_proxy": "512100",
    },
    "159915": {
        "name": "易方达创业板ETF",
        "short_name": "创业板(易方达)",
        "yf_symbol": "159915.SZ",
        "index": "CHINEXT",
        "board": "创业板",
        "huijin_weight_tier": 1,                # Official Huijin #1 ChiNext flagship!
        "official_huijin_ratio_2025": 0.5403,   # 170.20亿份 (汇金投资36.07% + 汇金资管17.96%)
        "signal_weight_modern": 0.7500,         # Re-weighted for 2024-2026 Dual-Innovation stabilization regime
        "sse_flow_proxy": "588080",             # Quarterly flow corr = 0.923 (both E Fund Huijin Dual-Innov!)
    },
    "159952": {
        "name": "广发创业板ETF",
        "short_name": "创业板(广发)",
        "yf_symbol": "159952.SZ",
        "index": "CHINEXT",
        "board": "创业板",
        "huijin_weight_tier": 2,
        "official_huijin_ratio_2025": 0.1628,   # 11.51亿份
        "signal_weight_modern": 0.4000,
        "sse_flow_proxy": "588080",
    },
    "159977": {
        "name": "天弘创业板ETF",
        "short_name": "创业板(天弘)",
        "yf_symbol": "159977.SZ",
        "index": "CHINEXT",
        "board": "创业板",
        "huijin_weight_tier": 2,
        "official_huijin_ratio_2025": 0.0894,   # 4.62亿份 (doubled in 2025H2)
        "signal_weight_modern": 0.2500,
        "sse_flow_proxy": "588080",
    },
    "159949": {
        "name": "华安创业板50ETF",
        "short_name": "创业板50(华安)",
        "yf_symbol": "159949.SZ",
        "index": "CHINEXT50",
        "board": "创业板",
        "huijin_weight_tier": 3,                # Not in Huijin top 10 (0.00%); tracked for scale & high-beta benchmark
        "official_huijin_ratio_2025": 0.0000,
        "signal_weight_modern": 0.0000,
        "sse_flow_proxy": None,
    },
}

# Board & signal channel groupings
CORE_MAIN_SSE_ETFS = ["510300", "510310", "510330", "510050", "510500", "512100", "510180"]
CORE_SIGNAL_ETFS = CORE_MAIN_SSE_ETFS  # Backward-compatible alias for SSE Main-Board 7
STAR_TRACKED_ETFS = ["588080", "588000"]
CHINEXT_TRACKED_ETFS = ["159915", "159952", "159977", "159949"]

# Official Huijin-held channels (13 ETFs across all 3 boards, strictly excluding 0%-Huijin 588000 & 159949)
HUIJIN_MAIN_ETFS = CORE_MAIN_SSE_ETFS + ["159919", "159845"]
HUIJIN_STAR_ETFS = ["588080"]
HUIJIN_CHINEXT_ETFS = ["159915", "159952", "159977"]
ALL_BOARD_HUIJIN_ETFS = HUIJIN_MAIN_ETFS + HUIJIN_STAR_ETFS + HUIJIN_CHINEXT_ETFS

# Active breadth channels before vs after Huijin's 2023-10-23 stabilization expansion into SZSE & Dual-Innovation
BREADTH_CHANNELS_PRE = CORE_MAIN_SSE_ETFS  # 7 channels
BREADTH_CHANNELS_POST = CORE_MAIN_SSE_ETFS + ["159919", "588080", "159915", "159952"]  # 11 channels (Main + STAR + ChiNext)

# Publicly announced regime date when Central Huijin expanded into full ETF stabilization & Dual-Innovation
HUIJIN_DUAL_INNOV_START_DATE = "2023-10-23"

# Core Three-Board Balanced Allocation Weights (matches current A-share & National Team 3-board stabilization structure)
THREE_BOARD_CORE_WEIGHTS = {"510300": 0.60, "588080": 0.20, "159915": 0.20}
THREE_BOARD_EQUAL_WEIGHTS = {"510300": 1.0 / 3.0, "588080": 1.0 / 3.0, "159915": 1.0 / 3.0}
DUAL_INNOV_ONLY_WEIGHTS = {"588080": 0.50, "159915": 0.50}

# Verified Central Huijin (中央汇金投资 + 中央汇金资管 + 2专项资管计划) officially disclosed
# total A-share ETF market value checkpoints (亿元 RMB) from public fund periodic reports & SAC / Wind
OFFICIAL_HUIJIN_ETF_BENCHMARKS = [
    {"date": "2023-12-31", "total_etf_bn": 1247.0, "source": "2023年基金年报汇总(Wind/证券时报)"},
    {"date": "2024-06-30", "total_etf_bn": 5838.0, "source": "2024年基金半年报汇总"},
    {"date": "2024-12-31", "total_etf_bn": 10531.0, "source": "2024年基金年报汇总(Wind/证券时报)"},
    {"date": "2025-06-30", "total_etf_bn": 12899.0, "source": "2025年基金半年报汇总(Wind/证券时报)"},
    {"date": "2025-09-30", "total_etf_bn": 15500.0, "source": "2025年基金三季报估算(证券时报)"},
    {"date": "2025-12-31", "total_etf_bn": 15300.0, "source": "2025年基金年报/中证协报告(45只ETF前十大)"},
    {"date": "2026-06-30", "total_etf_bn": 2500.0, "source": "2026H1大幅减持约1.3万亿后底仓估算"},
    {"date": "2026-12-25", "total_etf_bn": 10500.0, "source": "2026Q4主板+双创全面净流入后估算(含瑞银双创占比测算)"},
]

# Known historical public announcements / key National Team intervention milestones
HUIJIN_ANNOUNCEMENTS = [
    ("2015-07-05", "中央汇金公告已在二级市场买入ETF并将继续操作"),
    ("2023-10-23", "中央汇金公告买入ETF并将在未来继续增持"),
    ("2024-02-06", "中央汇金公告扩大ETF增持范围(新增科创50/创业板/中证1000)"),
    ("2025-04-07", "中央汇金明确'类平准基金'定位并再次增持三板宽基ETF"),
    ("2026-01-14", "2026H1全市场宽基ETF遭遇大额赎回(汇金高位边际减持)"),
    ("2026-11-27", "国常会首次直提'加力发挥国家队稳市作用'，双创护盘比重显著跃升"),
]

# Trading cost assumptions (China A-share ETF realistic costs: zero stamp duty!)
ETF_COMMISSION_RATE = 0.0001   # 万1佣金 (0.01%)
ETF_SLIPPAGE_RATE = 0.0003     # 0.03% 冲击/滑点成本
RISK_FREE_RATE = 0.02          # 2.0% 年化无风险利率 (货币基金/国债逆回购)
