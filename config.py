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
        "signal_weight_modern": 0.4195,         # Strict 2025 Annual Report §9.2 official Huijin ratio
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
        "sse_flow_proxy": None,                 # Strictly-lagged quarterly scale only (no proxy extrapolation)
    },
    "159915": {
        "name": "易方达创业板ETF",
        "short_name": "创业板(易方达)",
        "yf_symbol": "159915.SZ",
        "index": "CHINEXT",
        "board": "创业板",
        "huijin_weight_tier": 1,                # Official Huijin #1 ChiNext flagship!
        "official_huijin_ratio_2025": 0.5403,   # 170.20亿份 (汇金投资36.07% + 汇金资管17.96%)
        "signal_weight_modern": 0.5403,         # Strict 2025 Annual Report §9.2 official Huijin ratio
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
        "signal_weight_modern": 0.1628,         # Strict 2025 Annual Report §9.2 official Huijin ratio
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
        "signal_weight_modern": 0.0894,         # Strict 2025 Annual Report §9.2 official Huijin ratio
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
POST_EXPANSION_HUIJIN_ETFS = [c for c in ALL_BOARD_HUIJIN_ETFS if c not in CORE_MAIN_SSE_ETFS]

# Active breadth channels before vs after Huijin's 2023-10-23 stabilization expansion into SZSE & Dual-Innovation
BREADTH_CHANNELS_PRE = CORE_MAIN_SSE_ETFS  # 7 channels
BREADTH_CHANNELS_POST = CORE_MAIN_SSE_ETFS + ["159919", "588080", "159915", "159952"]  # 11 channels (Main + STAR + ChiNext)

# Publicly announced regime date when Central Huijin expanded into full ETF stabilization & Dual-Innovation
HUIJIN_DUAL_INNOV_START_DATE = "2023-10-23"

# Core Three-Board Balanced Allocation Weights ([EMPIRICAL] 60/20/20 balanced vs 33/33/33 equal vs 50/50 Dual-Innov)
THREE_BOARD_CORE_WEIGHTS = {"510300": 0.60, "588080": 0.20, "159915": 0.20}
# Pre-STAR50 (before 2020-11-16) proportional renormalization of THREE_BOARD_CORE_WEIGHTS: 0.60/(0.60+0.20)=0.75, 0.20/0.80=0.25
PRE_STAR_COMPOSITE_WEIGHTS = {"510300": 0.75, "159915": 0.25}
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

# --- Trading Calendar, Units & Regulatory Disclosure Constants ---
A_SHARE_TRADING_DAYS_PER_YEAR = 243.0  # SSE/SZSE historical average (~242-244 trading days/yr); unified across CAGR, Vol & idle-cash compounding
WAN_TO_YI = 10_000.0           # Unit conversion: 万份 -> 亿份
YUAN_TO_YI = 1e8               # Unit conversion: 元 -> 亿元
CHINA_UTC_OFFSET_HOURS = 8     # Asia/Shanghai (UTC+8)

# CSRC《公开募集证券投资基金信息披露管理办法》第14条: quarterly reports disclosed within 15 workdays (~21 calendar days)
QUARTERLY_REPORT_LAG_DAYS = 21

# Verified exchange listing / effective valid-price start dates
ETF_EFFECTIVE_START_DATES = {
    "512100": "2016-11-04",
    "588000": "2020-11-16",
    "588080": "2020-11-16",
}
VOLUME_FILTERED_SZSE_ETFS = ("159952", "159949", "159977", "159845")
Q4_FLOW_ANCHOR_DATE = "2026-09-30"
DUAL_WEIGHT_BASELINE_DATE = "2025-12-31"

# --- Data Fetching / HTTP Client Settings ---
DEFAULT_FETCH_START_DATE = "2015-01-01"
DEFAULT_FETCH_END_DATE = "2026-12-31"
HTTP_TIMEOUT_YAHOO_SEC = 20
HTTP_TIMEOUT_EASTMONEY_SEC = 15
HTTP_TIMEOUT_SSE_SEC = 12
HTTP_TIMEOUT_SZSE_SEC = 10
SSE_MAX_RETRIES = 4
SSE_RETRY_BACKOFF_SEC = 0.4
SSE_CHECKPOINT_INTERVAL = 250
SSE_DEFAULT_WORKERS = 12
EM_NAV_PAGE_SIZE = 50

# --- Data Cleaning, Split Guards & Causal Proxy Parameters ---
# [EMPIRICAL] Tolerances for aligning split-adjusted Yahoo prices to quarterly unadjusted unit NAV
NAV_RATIO_TRIGGER_TOL = 0.20
NAV_RATIO_SNAP_TOL = 0.15

# Verified exchange share consolidation events (date -> pre-event NAV adjustment factor)
SPLIT_510500_DATE, SPLIT_510500_PRE_FACTOR = "2015-04-14", 0.320
SPLIT_512100_DATE, SPLIT_512100_PRE_FACTOR = "2022-09-02", 0.3655
SPLIT_510310_DATE = "2024-09-20"
SPLIT_510310_PRE_DATES = ("2024-09-18", "2024-09-19")
SPLIT_510310_PRE_FACTOR, SPLIT_510310_DAY_FACTOR = 0.5, 2.0

# [EMPIRICAL] STAR50 IPO window artifact filter & 1-day SSE exchange feed glitch ("snapback") filter
STAR_IPO_WINDOW_END_DATE = "2020-12-01"
STAR_IPO_SHARE_RATIO_HIGH = 1.35
STAR_IPO_SHARE_RATIO_LOW = 0.72
SNAPBACK_RATIO_HIGH = 1.8
SNAPBACK_RATIO_LOW = 0.55
SNAPBACK_REVERT_TOL = 0.15

# [EMPIRICAL] Causal SZSE proxy daily share-return clip (applies to 159919/159915/159952/159977; 159845 uses quarterly scale directly)
SZSE_PROXY_DAILY_RET_CLIP = (-0.15, 0.25)

# --- Signal & Indicator Windows ---
ROLLING_FLOW_WINDOWS = (5, 10, 20, 40, 60, 120)  # 1w, 2w, 1m, 2m, 3m, 6m trading-day windows
BREADTH_FLOW_THRESHOLD_YI = 1.0  # [EMPIRICAL] Min 20d net flow (亿元) to count as active buying/selling
ZSCORE_WINDOW_DAYS = 250         # ~1 trading year trailing window
ZSCORE_MIN_PERIODS = 60          # ~1 trading quarter minimum observations

# --- Three-Board National Team Holdings State-Space Estimator Parameters ---
# [EMPIRICAL / IN-SAMPLE CALIBRATED — 仅作持仓展示，不参与交易信号]: Hand-calibrated to align daily
# estimated holdings with the 8 official Huijin checkpoints (2023-12 to 2026-12). Trading triggers
# depend ONLY on strict 2025AR-weighted AUM & daily flow, NOT on these coefficients.
HOLDINGS_MODEL_PARAMS = {
    "init_main_yi": 200.0,
    "pre_surge_flow_pct": 0.010,
    "pre_surge_capture": 0.40,
    "pre_normal_capture": 0.10,
    "pre_main_floor_yi": 150.0,
    "pre_main_cap_aum_frac": 0.35,
    "pre_main_cap_yi": 850.0,
    "dual_init_aum_frac": 0.08,
    "post_floor_step_date": "2024-06-01",
    "post_main_capture": 1.08,
    "post_main_floor_yi_early": 250.0,
    "post_main_floor_frac_early": 0.20,
    "post_main_floor_yi_late": 350.0,
    "post_main_floor_frac_late": 0.48,
    "post_main_cap_frac": 0.98,
    "post_star_capture": 0.90,
    "post_star_floor_frac_late": 0.22,
    "post_star_cap_frac": 0.88,
    "post_chinext_capture": 0.90,
    "post_chinext_floor_frac_late": 0.25,
    "post_chinext_cap_frac": 0.85,
}

# --- Backtest Engine & Research Pipeline Defaults ---
DEFAULT_BACKTEST_START_DATE = "2015-04-01"
DEFAULT_BACKTEST_END_DATE = "2026-12-28"
STAR_ERA_START_DATE = "2021-01-04"
MODERN_ERA_START_DATE = "2023-10-01"

DEFAULT_INITIAL_CAPITAL = 1_000_000.0
MIN_BACKTEST_DAYS = 20
MIN_TRANCHE_ALLOC_YUAN = 100.0
MIN_ORDER_ALLOC_YUAN = 10.0
SHARES_ZERO_EPS = 1e-9
FULL_SELL_FRAC_EPS = 0.999
NO_LOSS_CAP_RATIO = 99.0        # Display cap for profit_factor / payoff_ratio when 0 losing waves
MISSING_FLOW_SENTINEL = -999.0
UNSET_DAY_INDEX = -999
DCA_MONTHLY_AMOUNT_YUAN = 10_000.0
MIN_ANNUALIZE_YEARS = 0.1

# Research sensitivity & ablation schedules
SENSITIVITY_FLOW40_GRID = (0.10, 0.12, 0.15, 0.18, 0.22)
SENSITIVITY_DD_GRID = (-0.10, -0.12, -0.14, -0.18)
FLOW20_TO_FLOW40_RATIO = 0.67   # Matches S1 default ratio 0.10 / 0.15 = 0.667
EXIT_SENS_PARTIAL_TP_GRID = (None, 0.20, 0.25, 0.30, 0.35)
EXIT_SENS_TRAILING_DD_GRID = (-0.08, -0.10, -0.12, -0.15)
EXIT_SENS_NT_SELL_GRID = (-0.05, -0.08, -0.10, -0.12)
EXIT_SENS_DIP_ACCEL_GRID = (-0.030, -0.045, -0.060, -0.080)
BATCH_ABLATION_SCHEDULE = ((1, 1), (2, 10), (3, 10), (4, 10), (5, 8))
WEEKLY_DOWNSAMPLE_STEP = 5      # ~1 trading week per point for dashboard canvas rendering
MB_CHART_DOWNSAMPLE_STEP = 12   # ~2.5 weeks per point for multi-board 6y chart

