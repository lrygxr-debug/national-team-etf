"""All-Market Three-Board National Team broad-based ETF strategy rules and signal definitions.

All signals computed on day t use strictly causal data available by close of day t:
- Re-weighted Three-Board National Team capital flows across Main Board (9 ETFs),
  STAR Market (588080, official 41.95% Huijin), and ChiNext (159915/159952/159977,
  official 54.03%/16.28%/8.94% Huijin), excluding 0%-Huijin retail channels (588000/159949).
- Three-Board Composite Index (60% 主板300 + 20% 科创50 + 20% 创业板) drawdown & trend.
- All orders execute strictly at day t+1 Open with zero look-ahead bias.
"""

from dataclasses import dataclass, field
import pandas as pd

from config import (
    DUAL_INNOV_ONLY_WEIGHTS,
    THREE_BOARD_CORE_WEIGHTS,
    THREE_BOARD_EQUAL_WEIGHTS,
)


@dataclass
class StrategyConfig:
    """Parameters for an All-Market Three-Board National Team batch-following strategy."""

    name: str
    description: str

    # --- Three-Board National Team "Bought a Lot" Entry Prerequisite ---
    flow_20d_pct_thresh: float = 0.10       # 20d re-weighted Three-Board inflow >= 10%
    flow_40d_pct_thresh: float = 0.15       # OR 40d re-weighted Three-Board inflow >= 15%
    min_flow_20d_yi: float = 0.0            # Require recent 20d flow non-negative
    min_flow_40d_yi: float = 0.0            # Require 40d cumulative flow non-negative (avoids post-sell bounce)
    min_breadth_buy_frac: float = 0.55      # >= 55% of active Three-Board Huijin channels buying (>=4/7 pre, >=6/11 post)
    min_dd_250d: float = -0.12              # Three-Board Composite Index at least 12% below 250-day high
    require_below_ma120: bool = False

    # --- Optional Right-Side Stabilization Confirmation ---
    require_stabilization: bool = False
    stabilize_window: int = 45
    stabilize_ma: str = "comp_ma20"

    # --- Staggered Batch Buying ("分批跟着买入") ---
    num_batches: int = 4                    # Split capital into N equal tranches (4 x 25%)
    batch_interval_days: int = 10           # Trading days between scheduled batches
    dip_accelerate_pct: float = -0.045      # Deploy next batch early if Three-Board Composite dips -4.5%
    require_nt_not_selling_for_batch: bool = True

    # --- Exit / Take-Profit / Risk Control Rules ---
    nt_sell_flow_20d_pct: float = -0.08     # Exit when 20d Three-Board outflow <= -8%
    nt_sell_min_breadth_frac: float = 0.55  # Synchronized outflow across >= 55% of active channels
    use_nt_sell_exit: bool = True

    partial_tp_pct: float | None = 0.25     # Volatility-scaled for Three-Board (+25% sell half)
    full_tp_pct: float | None = None
    trailing_stop_trigger: float | None = 0.20
    trailing_stop_dd: float | None = -0.12  # Volatility-scaled (-12% pullback from peak after +20%)
    hard_stop_loss: float | None = None
    max_hold_days: int | None = None

    # --- Portfolio / Execution Settings ---
    trade_mode: str = "weighted"            # "weighted" (target_weights), "single" (target_etf), or "basket" (dynamic top-K)
    target_etf: str = "510300"
    target_weights: dict[str, float] = field(default_factory=lambda: dict(THREE_BOARD_CORE_WEIGHTS))
    basket_etfs: list[str] = field(default_factory=lambda: ["510300", "510050", "510500", "512100", "588080", "159915"])
    basket_top_k: int = 3
    idle_cash_annual_rate: float = 0.02     # 2% annual yield on idle cash (511880 / reverse repo)
    cooldown_days: int = 20


def compute_regime_signals(tracker_df: pd.DataFrame, cfg: StrategyConfig) -> pd.DataFrame:
    """Compute strictly causal daily Three-Board regime flags on tracker_df."""
    df = tracker_df.copy()

    heavy_inflow = (
        (df["flow_20d_pct"] >= cfg.flow_20d_pct_thresh)
        | (df["flow_40d_pct"] >= cfg.flow_40d_pct_thresh)
    )
    flow_recent_ok = (df["flow_20d_yi"] >= cfg.min_flow_20d_yi) & (df["flow_40d_yi"] >= cfg.min_flow_40d_yi)
    breadth_ok = df["breadth_buy_frac"] >= cfg.min_breadth_buy_frac
    position_ok = df["comp_dd_250d"] <= cfg.min_dd_250d
    if cfg.require_below_ma120:
        position_ok = position_ok & (df["comp_idx"] < df["comp_ma120"])

    raw_nt_buy = (heavy_inflow & flow_recent_ok & breadth_ok & position_ok).fillna(False)
    df["raw_nt_buy"] = raw_nt_buy

    if cfg.require_stabilization:
        recent_nt_buy = raw_nt_buy.rolling(cfg.stabilize_window, min_periods=1).max().astype(bool)
        ma_col = cfg.stabilize_ma if cfg.stabilize_ma in df.columns else "comp_ma20"
        stabilized = (df["comp_idx"] >= df[ma_col]) & (df["flow_20d_yi"] >= 0.0)
        df["entry_trigger"] = (recent_nt_buy & stabilized).fillna(False)
    else:
        df["entry_trigger"] = raw_nt_buy

    nt_sell = (
        (df["flow_20d_pct"] <= cfg.nt_sell_flow_20d_pct)
        & (df["breadth_sell_frac"] >= cfg.nt_sell_min_breadth_frac)
    ).fillna(False)
    df["nt_sell_trigger"] = nt_sell

    df["nt_flow_pause"] = ((df["flow_10d_yi"] < -30.0) & (df["flow_20d_pct"] < -0.02)).fillna(False)
    return df


def get_default_strategies() -> list[StrategyConfig]:
    """Return the complete Three-Board (主板+科创板+创业板) National Team strategy suite."""
    return [
        StrategyConfig(
            name="S1_核心推荐_三板均衡左侧分批",
            description="三板国家队重权信号(主板+科创588080+创业159915等)低位确认后，分4批买入60%主板300+20%科创50+20%创业板(科创上市前75/25)，波动率适配+25%止盈半仓与-12%移动止盈",
            flow_20d_pct_thresh=0.10,
            flow_40d_pct_thresh=0.15,
            min_flow_20d_yi=0.0,
            min_flow_40d_yi=0.0,
            min_breadth_buy_frac=0.55,
            min_dd_250d=-0.12,
            require_stabilization=False,
            num_batches=4,
            batch_interval_days=10,
            dip_accelerate_pct=-0.045,
            use_nt_sell_exit=True,
            nt_sell_flow_20d_pct=-0.08,
            nt_sell_min_breadth_frac=0.55,
            partial_tp_pct=0.25,
            trailing_stop_trigger=0.20,
            trailing_stop_dd=-0.12,
            hard_stop_loss=None,
            trade_mode="weighted",
            target_weights=dict(THREE_BOARD_CORE_WEIGHTS),
        ),
        StrategyConfig(
            name="S2_三板等权高弹性版(33/33/33)",
            description="同S1三板国家队信号，但提高双创配置比重至66.7%(沪深300/科创50/创业板各1/3等权)，充分吃满双创反转弹性",
            flow_20d_pct_thresh=0.10,
            flow_40d_pct_thresh=0.15,
            min_flow_20d_yi=0.0,
            min_flow_40d_yi=0.0,
            min_breadth_buy_frac=0.55,
            min_dd_250d=-0.12,
            require_stabilization=False,
            num_batches=4,
            batch_interval_days=10,
            dip_accelerate_pct=-0.045,
            use_nt_sell_exit=True,
            nt_sell_flow_20d_pct=-0.08,
            nt_sell_min_breadth_frac=0.55,
            partial_tp_pct=0.25,
            trailing_stop_trigger=0.20,
            trailing_stop_dd=-0.12,
            hard_stop_loss=None,
            trade_mode="weighted",
            target_weights=dict(THREE_BOARD_EQUAL_WEIGHTS),
        ),
        StrategyConfig(
            name="S3_三板重手稳健版(门槛18%)",
            description="提高三板国家队净流入确认门槛(40日>=18%或20日>=12%)，只打国家队最重手托底的系统性底部波段，仓位更轻、防守更稳",
            flow_20d_pct_thresh=0.12,
            flow_40d_pct_thresh=0.18,
            min_flow_20d_yi=0.0,
            min_flow_40d_yi=0.0,
            min_breadth_buy_frac=0.55,
            min_dd_250d=-0.12,
            require_stabilization=False,
            num_batches=4,
            batch_interval_days=10,
            dip_accelerate_pct=-0.045,
            use_nt_sell_exit=True,
            nt_sell_flow_20d_pct=-0.08,
            nt_sell_min_breadth_frac=0.55,
            partial_tp_pct=0.25,
            trailing_stop_trigger=0.20,
            trailing_stop_dd=-0.12,
            hard_stop_loss=None,
            trade_mode="weighted",
            target_weights=dict(THREE_BOARD_CORE_WEIGHTS),
        ),
        StrategyConfig(
            name="S4_三板纯跟买跟卖(无主观止盈)",
            description="完全摒弃技术面止盈止损：三板国家队大买后分4批买60/20/20三板组合，只在国家队全市场同步大额减持时跟着清仓",
            flow_20d_pct_thresh=0.10,
            flow_40d_pct_thresh=0.15,
            min_flow_20d_yi=0.0,
            min_flow_40d_yi=0.0,
            min_breadth_buy_frac=0.55,
            min_dd_250d=-0.12,
            require_stabilization=False,
            num_batches=4,
            batch_interval_days=10,
            dip_accelerate_pct=-0.045,
            use_nt_sell_exit=True,
            nt_sell_flow_20d_pct=-0.08,
            nt_sell_min_breadth_frac=0.55,
            partial_tp_pct=None,
            full_tp_pct=None,
            trailing_stop_trigger=None,
            trailing_stop_dd=None,
            hard_stop_loss=None,
            trade_mode="weighted",
            target_weights=dict(THREE_BOARD_CORE_WEIGHTS),
        ),
        StrategyConfig(
            name="S5_全市场三板强流轮动版",
            description="动态将分批资金买入当轮国家队净流入比例最强的Top-3全市场宽基ETF（候选池含主板300/50/500/1000 + 科创50 588080 + 创业板 159915）",
            flow_20d_pct_thresh=0.10,
            flow_40d_pct_thresh=0.15,
            min_flow_20d_yi=0.0,
            min_flow_40d_yi=0.0,
            min_breadth_buy_frac=0.55,
            min_dd_250d=-0.12,
            require_stabilization=False,
            num_batches=4,
            batch_interval_days=10,
            dip_accelerate_pct=-0.045,
            use_nt_sell_exit=True,
            nt_sell_flow_20d_pct=-0.08,
            nt_sell_min_breadth_frac=0.55,
            partial_tp_pct=0.25,
            trailing_stop_trigger=0.20,
            trailing_stop_dd=-0.12,
            hard_stop_loss=None,
            trade_mode="basket",
            basket_etfs=["510300", "510050", "510500", "512100", "588080", "159915"],
            basket_top_k=3,
        ),
        StrategyConfig(
            name="S6_双创纯进攻版(科创50+创业板)",
            description="三板国家队重权信号发令，但将100%仓位集中打入双创宽基(50%易方达科创50 + 50%易方达创业板)，检验双创高弹性的收益与回撤上限",
            flow_20d_pct_thresh=0.10,
            flow_40d_pct_thresh=0.15,
            min_flow_20d_yi=0.0,
            min_flow_40d_yi=0.0,
            min_breadth_buy_frac=0.55,
            min_dd_250d=-0.12,
            require_stabilization=False,
            num_batches=4,
            batch_interval_days=10,
            dip_accelerate_pct=-0.045,
            use_nt_sell_exit=True,
            nt_sell_flow_20d_pct=-0.08,
            nt_sell_min_breadth_frac=0.55,
            partial_tp_pct=0.25,
            trailing_stop_trigger=0.20,
            trailing_stop_dd=-0.12,
            hard_stop_loss=None,
            trade_mode="weighted",
            target_weights=dict(DUAL_INNOV_ONLY_WEIGHTS),
        ),
        StrategyConfig(
            name="S7_三板右侧企稳+硬止损对照版",
            description="对照组：等三板综合指数站上MA20企稳才建仓，并叠加-12%机械硬止损（验证为何高波动三板左侧护盘策略不宜设窄硬止损）",
            flow_20d_pct_thresh=0.10,
            flow_40d_pct_thresh=0.15,
            min_flow_20d_yi=0.0,
            min_flow_40d_yi=0.0,
            min_breadth_buy_frac=0.55,
            min_dd_250d=-0.12,
            require_stabilization=True,
            stabilize_window=45,
            stabilize_ma="comp_ma20",
            num_batches=4,
            batch_interval_days=8,
            dip_accelerate_pct=-0.04,
            use_nt_sell_exit=True,
            nt_sell_flow_20d_pct=-0.08,
            nt_sell_min_breadth_frac=0.55,
            partial_tp_pct=0.20,
            trailing_stop_trigger=0.15,
            trailing_stop_dd=-0.09,
            hard_stop_loss=-0.12,
            trade_mode="weighted",
            target_weights=dict(THREE_BOARD_CORE_WEIGHTS),
        ),
    ]
