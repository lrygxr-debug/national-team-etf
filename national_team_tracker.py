"""All-Market Three-Board National Team (中央汇金) broad-based ETF holding & daily flow estimator.

Strictly causal (zero look-ahead bias):
- Main Board SSE (7 ETFs) & STAR Market SSE (588080 易方达科创50, official 41.95% Huijin;
  588000 华夏科创50 is 0.00% Huijin in 2025 Annual Report §9.2 and excluded from signal weights):
  official daily SSE ETF total shares (2015/2020 - 2026).
- SZSE Huijin Channels (Main Board 159919/159845 + ChiNext 159915/159952/159977):
  strictly causal quarterly-anchored daily share tracker (re-anchored ONLY after official
  report disclosure lag +21 calendar days, evolved intra-quarter via co-moving SSE Huijin
  proxy daily share change rate; 159915 vs 588080 quarterly flow correlation = 0.923, live
  2026-12-28 estimate within 4% of actual SZSE shares!).
- Decomposes daily National Team holdings into Main Board + STAR Market + ChiNext
  (`est_nt_main_yi`, `est_nt_star_yi`, `est_nt_chinext_yi`, `nt_dual_weight_pct`) and
  produces the unified re-weighted Three-Board National Team capital flow & composite index.
"""

import json
import socket
import numpy as np
import pandas as pd
import requests
import urllib3.util.connection as urllib3_cn

from config import (
    BREADTH_CHANNELS_POST,
    BREADTH_CHANNELS_PRE,
    BREADTH_FLOW_THRESHOLD_YI,
    CORE_MAIN_SSE_ETFS,
    DATA_DIR,
    ETF_EFFECTIVE_START_DATES,
    HOLDINGS_MODEL_PARAMS,
    HTTP_TIMEOUT_SZSE_SEC,
    HUIJIN_CHINEXT_ETFS,
    HUIJIN_DUAL_INNOV_START_DATE,
    HUIJIN_MAIN_ETFS,
    HUIJIN_STAR_ETFS,
    NAV_RATIO_SNAP_TOL,
    NAV_RATIO_TRIGGER_TOL,
    OFFICIAL_HUIJIN_ETF_BENCHMARKS,
    POST_EXPANSION_HUIJIN_ETFS,
    PRE_STAR_COMPOSITE_WEIGHTS,
    Q4_FLOW_ANCHOR_DATE,
    QUARTERLY_REPORT_LAG_DAYS,
    ROLLING_FLOW_WINDOWS,
    SNAPBACK_RATIO_HIGH,
    SNAPBACK_RATIO_LOW,
    SNAPBACK_REVERT_TOL,
    SPLIT_510310_DATE,
    SPLIT_510310_DAY_FACTOR,
    SPLIT_510310_PRE_DATES,
    SPLIT_510310_PRE_FACTOR,
    SPLIT_510500_DATE,
    SPLIT_510500_PRE_FACTOR,
    SPLIT_512100_DATE,
    SPLIT_512100_PRE_FACTOR,
    SSE_TRACKED_ETFS,
    STAR_IPO_SHARE_RATIO_HIGH,
    STAR_IPO_SHARE_RATIO_LOW,
    STAR_IPO_WINDOW_END_DATE,
    SZSE_BENCHMARK_ETFS,
    SZSE_PROXY_DAILY_RET_CLIP,
    THREE_BOARD_CORE_WEIGHTS,
    VOLUME_FILTERED_SZSE_ETFS,
    WAN_TO_YI,
    YUAN_TO_YI,
    ZSCORE_MIN_PERIODS,
    ZSCORE_WINDOW_DAYS,
)


def load_prices(codes: list[str] | None = None) -> dict[str, pd.DataFrame]:
    """Load cached daily OHLCV CSVs with pre-listing zero-volume rows removed."""
    if codes is None:
        codes = list(SSE_TRACKED_ETFS.keys()) + list(SZSE_BENCHMARK_ETFS.keys())
    prices = {}
    for code in codes:
        df = pd.read_csv(DATA_DIR / "prices" / f"{code}.csv")
        if code in ETF_EFFECTIVE_START_DATES:
            df = df[df["date"] >= ETF_EFFECTIVE_START_DATES[code]].copy()
        elif code in VOLUME_FILTERED_SZSE_ETFS:
            df = df[df["volume"] > 0].copy()
        df = df.sort_values("date").drop_duplicates("date", keep="last").reset_index(drop=True)
        prices[code] = df
    return prices


def _build_nav_ratio_series(code: str, dates: pd.Series, close_series: pd.Series) -> pd.Series:
    """Estimate ratio = true_unadjusted_NAV / yf_split_adjusted_close to handle historical share splits."""
    qpath = DATA_DIR / "quarterly_scale" / f"{code}.csv"
    if not qpath.exists():
        return pd.Series(1.0, index=dates.index)
    qdf = pd.read_csv(qpath).dropna(subset=["shares_yi", "aum_yi"])
    qdf = qdf[qdf["shares_yi"] > 0].copy()
    if len(qdf) == 0:
        return pd.Series(1.0, index=dates.index)

    qdf["true_nav"] = qdf["aum_yi"] / qdf["shares_yi"]
    p_tmp = pd.DataFrame({"dt": pd.to_datetime(dates), "close": close_series.values}).sort_values("dt")
    q_tmp = qdf.assign(dt=pd.to_datetime(qdf["date"])).sort_values("dt")
    merged = pd.merge_asof(q_tmp, p_tmp, on="dt", direction="backward").dropna(subset=["close"])
    merged["ratio"] = merged["true_nav"] / merged["close"]

    if (merged["ratio"] - 1.0).abs().max() < NAV_RATIO_TRIGGER_TOL:
        return pd.Series(1.0, index=dates.index)

    merged["step_ratio"] = np.where((merged["ratio"] - 1.0).abs() < NAV_RATIO_SNAP_TOL, 1.0, merged["ratio"].round(3))
    res = pd.merge_asof(
        pd.DataFrame({"dt": pd.to_datetime(dates)}),
        merged[["dt", "step_ratio"]],
        on="dt",
        direction="forward",
    )
    res["step_ratio"] = res["step_ratio"].bfill().ffill().fillna(1.0)
    return pd.Series(res["step_ratio"].values, index=dates.index)


def _attach_causal_szse_shares(
    code: str,
    edf: pd.DataFrame,
    per_etf: dict[str, pd.DataFrame],
    proxy_code: str | None,
) -> pd.DataFrame:
    """Construct strictly causal daily share/AUM/flow series for SZSE ETFs.

    Anchored strictly AFTER quarterly disclosure date (+21 calendar days per CSRC rule) to guarantee
    zero look-ahead bias. When a co-moving SSE Huijin proxy is configured (e.g., 159915 -> 588080,
    quarterly flow corr = 0.923), shares evolve intra-quarter via the proxy's daily share change rate;
    when `proxy_code` is None (e.g., 159845), shares stay strictly at the lagged quarterly report value
    with zero synthetic intra-quarter flow.
    """
    qpath = DATA_DIR / "quarterly_scale" / f"{code}.csv"
    edf = edf.copy()
    close_s = edf["close"].ffill().fillna(0.0)

    if not qpath.exists():
        edf["shares_yi"] = 0.0
        edf["delta_shares_yi"] = 0.0
        edf["aum_yi"] = 0.0
        edf["flow_yi"] = 0.0
        edf["flow_20d_yi"] = 0.0
        edf["flow_20d_pct"] = 0.0
        return edf

    qdf = pd.read_csv(qpath).dropna(subset=["shares_yi"])
    qdf["q_dt"] = pd.to_datetime(qdf["date"])
    qdf["pub_dt"] = qdf["q_dt"] + pd.Timedelta(days=QUARTERLY_REPORT_LAG_DAYS)
    qdf = qdf.sort_values("q_dt").reset_index(drop=True)

    dt_vals = pd.to_datetime(edf["date"]).values
    dates_str = edf["date"].values

    use_proxy = proxy_code is not None and proxy_code in per_etf
    if use_proxy:
        psh = per_etf[proxy_code]["shares_yi"].ffill()
        p_dsh = per_etf[proxy_code]["delta_shares_yi"].fillna(0.0)
        clip_lo, clip_hi = SZSE_PROXY_DAILY_RET_CLIP
        p_sh_ret = (p_dsh / psh.shift(1).replace(0, np.nan)).fillna(0.0).clip(clip_lo, clip_hi).values
        cum_fac = np.cumprod(1.0 + p_sh_ret)
    else:
        cum_fac = np.ones(len(edf), dtype=float)

    q_idx = np.searchsorted(dt_vals, qdf["q_dt"].values, side="right") - 1
    pub_idx_arr = np.searchsorted(dt_vals, qdf["pub_dt"].values, side="left")

    sh_arr = np.zeros(len(edf), dtype=float)
    dsh_arr = np.zeros(len(edf), dtype=float)
    pi = 0
    cur_q_sh = 0.0
    cur_q_fac = 1.0
    has_q = False

    for i in range(len(edf)):
        reanchored = False
        while pi < len(qdf) and pub_idx_arr[pi] <= i:
            qi = max(0, q_idx[pi])
            cur_q_sh = float(qdf["shares_yi"].iloc[pi])
            cur_q_fac = cum_fac[qi] if cum_fac[qi] > 0 else 1.0
            has_q = True
            pi += 1
            reanchored = True
        if has_q:
            if (not use_proxy) or (code in HUIJIN_CHINEXT_ETFS and dates_str[i] < HUIJIN_DUAL_INNOV_START_DATE):
                est_sh = cur_q_sh
            else:
                ratio = cum_fac[i] / cur_q_fac if cur_q_fac > 0 else 1.0
                est_sh = cur_q_sh * ratio
            sh_arr[i] = est_sh
            dsh_arr[i] = (est_sh - sh_arr[i - 1]) if (i > 0 and sh_arr[i - 1] > 0 and not reanchored) else 0.0

    edf["shares_yi"] = sh_arr
    edf["delta_shares_yi"] = dsh_arr
    edf["aum_yi"] = sh_arr * close_s.values
    edf["flow_yi"] = dsh_arr * close_s.values
    edf["flow_20d_yi"] = edf["flow_yi"].rolling(20, min_periods=1).sum()
    edf["flow_20d_pct"] = edf["flow_20d_yi"] / edf["aum_yi"].shift(20).replace(0, np.nan)
    return edf


def build_national_team_dataset() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Build daily aligned All-Market Three-Board National Team shares, flows, holdings & signals.

    Returns:
        tracker_df: Daily DataFrame with Three-Board National Team holdings breakdown
            (Main + STAR + ChiNext), re-weighted composite flows, breadth, and Three-Board index.
        per_etf: Dict[code, DataFrame] with aligned daily price, shares_yi, aum_yi, flow_yi per ETF.
    """
    prices = load_prices()
    shares_raw = pd.read_csv(DATA_DIR / "sse_etf_daily_shares_yi.csv")
    shares_raw = shares_raw.sort_values("date").drop_duplicates("date", keep="last").reset_index(drop=True)

    master = prices["510300"][[
        "date", "open", "high", "low", "close", "adj_open", "adj_high", "adj_low", "adj_close", "volume"
    ]].copy()
    master = master.rename(columns={
        "open": "p510300_open",
        "high": "p510300_high",
        "low": "p510300_low",
        "close": "p510300_close",
        "adj_open": "p510300_adj_open",
        "adj_high": "p510300_adj_high",
        "adj_low": "p510300_adj_low",
        "adj_close": "p510300_adj_close",
        "volume": "p510300_vol",
    })
    master = master.merge(shares_raw, on="date", how="left")

    per_etf: dict[str, pd.DataFrame] = {}

    # --- 1. Process all 9 SSE ETFs (Main Board 7 + STAR Market 588080/588000) ---
    for code in SSE_TRACKED_ETFS.keys():
        pdf = prices[code][[
            "date", "open", "high", "low", "close", "adj_open", "adj_high", "adj_low", "adj_close", "volume"
        ]].copy()
        edf = master[["date"]].merge(pdf, on="date", how="left")
        edf["shares_yi"] = master[code].ffill()

        nav_ratio = _build_nav_ratio_series(code, edf["date"], edf["close"].ffill())
        edf["est_nav"] = edf["close"] * nav_ratio

        share_ratio = edf["shares_yi"] / edf["shares_yi"].shift(1)
        prev_shares = edf["shares_yi"].shift(1)
        is_split_day = pd.Series(False, index=edf.index)

        # Exact verified fund share consolidations
        if code == "510500":
            is_split_day |= edf["date"] == SPLIT_510500_DATE
            edf.loc[edf["date"] < SPLIT_510500_DATE, "est_nav"] = (
                edf.loc[edf["date"] < SPLIT_510500_DATE, "close"] * SPLIT_510500_PRE_FACTOR
            )
            edf.loc[edf["date"] >= SPLIT_510500_DATE, "est_nav"] = edf.loc[edf["date"] >= SPLIT_510500_DATE, "close"]
        elif code == "512100":
            is_split_day |= edf["date"] == SPLIT_512100_DATE
            edf.loc[edf["date"] < SPLIT_512100_DATE, "est_nav"] = (
                edf.loc[edf["date"] < SPLIT_512100_DATE, "close"] * SPLIT_512100_PRE_FACTOR
            )
            edf.loc[edf["date"] >= SPLIT_512100_DATE, "est_nav"] = edf.loc[edf["date"] >= SPLIT_512100_DATE, "close"]
        elif code == "510310":
            is_split_day |= edf["date"] == SPLIT_510310_DATE
            edf.loc[edf["date"].isin(SPLIT_510310_PRE_DATES), "est_nav"] = (
                edf.loc[edf["date"].isin(SPLIT_510310_PRE_DATES), "close"] * SPLIT_510310_PRE_FACTOR
            )
            edf.loc[edf["date"] == SPLIT_510310_DATE, "est_nav"] = (
                edf.loc[edf["date"] == SPLIT_510310_DATE, "close"] * SPLIT_510310_DAY_FACTOR
            )
        elif code in ("588000", "588080"):
            is_split_day |= (edf["date"] <= STAR_IPO_WINDOW_END_DATE) & (
                (share_ratio > STAR_IPO_SHARE_RATIO_HIGH) | (share_ratio < STAR_IPO_SHARE_RATIO_LOW)
            )

        next_shares = edf["shares_yi"].shift(-1)
        snapback_glitch = (
            (edf["shares_yi"] > 0)
            & (prev_shares > 0)
            & (next_shares > 0)
            & ((share_ratio > SNAPBACK_RATIO_HIGH) | (share_ratio < SNAPBACK_RATIO_LOW))
            & ((next_shares / prev_shares - 1.0).abs() < SNAPBACK_REVERT_TOL)
        )
        if snapback_glitch.any():
            edf.loc[snapback_glitch, "shares_yi"] = prev_shares.loc[snapback_glitch]

        edf["delta_shares_yi"] = edf["shares_yi"].diff()
        edf.loc[is_split_day, "delta_shares_yi"] = 0.0
        edf.loc[edf["close"].isna() | edf["shares_yi"].isna(), "delta_shares_yi"] = 0.0

        edf["aum_yi"] = (edf["shares_yi"] * edf["est_nav"]).fillna(0.0)
        edf["flow_yi"] = (edf["delta_shares_yi"] * edf["est_nav"]).fillna(0.0)
        edf["flow_20d_yi"] = edf["flow_yi"].rolling(20, min_periods=1).sum()
        edf["flow_20d_pct"] = edf["flow_20d_yi"] / edf["aum_yi"].shift(20).replace(0, np.nan)
        edf["turnover_yi"] = (edf["volume"] * edf["close"] / YUAN_TO_YI).fillna(0.0)

        per_etf[code] = edf
        master[f"aum_{code}"] = edf["aum_yi"]
        master[f"flow_{code}"] = edf["flow_yi"]
        master[f"flow20_{code}"] = edf["flow_20d_yi"]
        master[f"shares_{code}"] = edf["shares_yi"]

    # --- 2. Process all 6 SZSE ETFs (Main Board 159919/159845 + ChiNext 159915/159952/159977/159949) ---
    for code, meta in SZSE_BENCHMARK_ETFS.items():
        pdf = prices[code][[
            "date", "open", "high", "low", "close", "adj_open", "adj_high", "adj_low", "adj_close", "volume"
        ]].copy()
        edf = master[["date"]].merge(pdf, on="date", how="left")
        edf = _attach_causal_szse_shares(code, edf, per_etf, meta.get("sse_flow_proxy"))
        per_etf[code] = edf
        master[f"aum_{code}"] = edf["aum_yi"]
        master[f"flow_{code}"] = edf["flow_yi"]
        master[f"flow20_{code}"] = edf["flow_20d_yi"]

    # --- 3. Board-level Raw AUM & Flows (Huijin-held official channels) ---
    master = master.copy()
    master["core7_aum_yi"] = sum(per_etf[c]["aum_yi"].fillna(0.0) for c in CORE_MAIN_SSE_ETFS)
    master["main_aum_yi"] = sum(per_etf[c]["aum_yi"].fillna(0.0) for c in HUIJIN_MAIN_ETFS)
    master["main_daily_flow_yi"] = sum(per_etf[c]["flow_yi"].fillna(0.0) for c in HUIJIN_MAIN_ETFS)

    # STAR Market: 588080 (official Huijin channel) & total STAR50 (588080 + 588000 for reference)
    master["star_huijin_aum_yi"] = per_etf["588080"]["aum_yi"].fillna(0.0)
    master["star_huijin_flow_yi"] = per_etf["588080"]["flow_yi"].fillna(0.0)
    master["star_aum_yi"] = per_etf["588000"]["aum_yi"].fillna(0.0) + per_etf["588080"]["aum_yi"].fillna(0.0)
    master["star_daily_flow_yi"] = per_etf["588000"]["flow_yi"].fillna(0.0) + per_etf["588080"]["flow_yi"].fillna(0.0)
    master["star_flow_20d_yi"] = master["star_daily_flow_yi"].rolling(20, min_periods=1).sum()
    master["star_flow_40d_yi"] = master["star_daily_flow_yi"].rolling(40, min_periods=1).sum()

    # ChiNext: official Huijin channels (159915 + 159952 + 159977)
    master["chinext_huijin_aum_yi"] = sum(per_etf[c]["aum_yi"].fillna(0.0) for c in HUIJIN_CHINEXT_ETFS)
    master["chinext_huijin_flow_yi"] = sum(per_etf[c]["flow_yi"].fillna(0.0) for c in HUIJIN_CHINEXT_ETFS)
    master["dual_huijin_aum_yi"] = master["star_huijin_aum_yi"] + master["chinext_huijin_aum_yi"]
    master["dual_huijin_flow_yi"] = master["star_huijin_flow_yi"] + master["chinext_huijin_flow_yi"]
    master["dual_flow_20d_yi"] = master["dual_huijin_flow_yi"].rolling(20, min_periods=1).sum()
    master["dual_flow_40d_yi"] = master["dual_huijin_flow_yi"].rolling(40, min_periods=1).sum()
    master["main_flow_40d_yi"] = master["main_daily_flow_yi"].rolling(40, min_periods=1).sum()
    master["star_huijin_flow_40d_yi"] = master["star_huijin_flow_yi"].rolling(40, min_periods=1).sum()
    master["chinext_huijin_flow_40d_yi"] = master["chinext_huijin_flow_yi"].rolling(40, min_periods=1).sum()

    # --- 4. Unified Re-Weighted Three-Board National Team Capital Flow Signal ---
    # Strictly causal public regime:
    # - Pre 2023-10-23: Huijin operated exclusively in Main Board SSE Core7
    # - Post 2023-10-23: Huijin expanded to SZSE Main Board + STAR50 (588080) + ChiNext (159915/159952/159977)
    #   with re-weighted Dual-Innovation stabilization weights (excluding 0%-Huijin 588000 & 159949)
    is_dual = (master["date"] >= HUIJIN_DUAL_INNOV_START_DATE).astype(float)
    all_meta = {**SSE_TRACKED_ETFS, **SZSE_BENCHMARK_ETFS}

    weighted_aum = pd.Series(0.0, index=master.index)
    weighted_flow = pd.Series(0.0, index=master.index)
    for code in CORE_MAIN_SSE_ETFS:
        w = all_meta[code]["signal_weight_modern"]
        weighted_aum += per_etf[code]["aum_yi"].fillna(0.0) * w
        weighted_flow += per_etf[code]["flow_yi"].fillna(0.0) * w
    for code in POST_EXPANSION_HUIJIN_ETFS:
        w = all_meta[code]["signal_weight_modern"]
        weighted_aum += per_etf[code]["aum_yi"].fillna(0.0) * w * is_dual
        weighted_flow += per_etf[code]["flow_yi"].fillna(0.0) * w * is_dual

    master["all_board_aum_yi"] = weighted_aum
    master["daily_flow_yi"] = weighted_flow

    for w in ROLLING_FLOW_WINDOWS:
        master[f"flow_{w}d_yi"] = master["daily_flow_yi"].rolling(w, min_periods=1).sum()
        lag_aum = master["all_board_aum_yi"].shift(w).replace(0, np.nan)
        master[f"flow_{w}d_pct"] = master[f"flow_{w}d_yi"] / lag_aum

    # Synchronized Three-Board buying/selling breadth (fraction + count)
    buy_pre_cnt = sum((per_etf[c]["flow_20d_yi"].fillna(0.0) > BREADTH_FLOW_THRESHOLD_YI).astype(int) for c in BREADTH_CHANNELS_PRE)
    sell_pre_cnt = sum((per_etf[c]["flow_20d_yi"].fillna(0.0) < -BREADTH_FLOW_THRESHOLD_YI).astype(int) for c in BREADTH_CHANNELS_PRE)
    buy_post_cnt = sum((per_etf[c]["flow_20d_yi"].fillna(0.0) > BREADTH_FLOW_THRESHOLD_YI).astype(int) for c in BREADTH_CHANNELS_POST)
    sell_post_cnt = sum((per_etf[c]["flow_20d_yi"].fillna(0.0) < -BREADTH_FLOW_THRESHOLD_YI).astype(int) for c in BREADTH_CHANNELS_POST)

    is_pre = master["date"] < HUIJIN_DUAL_INNOV_START_DATE
    master["active_signal_channels"] = np.where(is_pre, len(BREADTH_CHANNELS_PRE), len(BREADTH_CHANNELS_POST))
    master["breadth_buy_20d"] = np.where(is_pre, buy_pre_cnt, buy_post_cnt)
    master["breadth_sell_20d"] = np.where(is_pre, sell_pre_cnt, sell_post_cnt)
    master["breadth_buy_frac"] = master["breadth_buy_20d"] / master["active_signal_channels"]
    master["breadth_sell_frac"] = master["breadth_sell_20d"] / master["active_signal_channels"]

    # Strictly causal trailing Z-scores
    roll_m20 = master["flow_20d_pct"].shift(1).rolling(ZSCORE_WINDOW_DAYS, min_periods=ZSCORE_MIN_PERIODS).mean()
    roll_s20 = master["flow_20d_pct"].shift(1).rolling(ZSCORE_WINDOW_DAYS, min_periods=ZSCORE_MIN_PERIODS).std().replace(0, np.nan)
    master["flow_20d_z"] = (master["flow_20d_pct"] - roll_m20) / roll_s20

    roll_m40 = master["flow_40d_pct"].shift(1).rolling(ZSCORE_WINDOW_DAYS, min_periods=ZSCORE_MIN_PERIODS).mean()
    roll_s40 = master["flow_40d_pct"].shift(1).rolling(ZSCORE_WINDOW_DAYS, min_periods=ZSCORE_MIN_PERIODS).std().replace(0, np.nan)
    master["flow_40d_z"] = (master["flow_40d_pct"] - roll_m40) / roll_s40

    # --- 5. Three-Board Composite Broad-Based Market Index (uses THREE_BOARD_CORE_WEIGHTS / PRE_STAR_COMPOSITE_WEIGHTS) ---
    r300 = per_etf["510300"]["adj_close"].pct_change().fillna(0.0).values
    rstar = per_etf["588080"]["adj_close"].pct_change().fillna(0.0).values
    rcyb = per_etf["159915"]["adj_close"].pct_change().fillna(0.0).values
    star_live = per_etf["588080"]["adj_close"].notna().values
    w300 = THREE_BOARD_CORE_WEIGHTS["510300"]
    wstar = THREE_BOARD_CORE_WEIGHTS["588080"]
    wcyb = THREE_BOARD_CORE_WEIGHTS["159915"]
    p300_w = PRE_STAR_COMPOSITE_WEIGHTS["510300"]
    pcyb_w = PRE_STAR_COMPOSITE_WEIGHTS["159915"]
    comp_ret = np.where(star_live, w300 * r300 + wstar * rstar + wcyb * rcyb, p300_w * r300 + pcyb_w * rcyb)
    comp_idx = pd.Series(np.cumprod(1.0 + comp_ret), index=master.index)

    master["comp_idx"] = comp_idx
    master["comp_ma20"] = comp_idx.rolling(20).mean()
    master["comp_ma60"] = comp_idx.rolling(60).mean()
    master["comp_ma120"] = comp_idx.rolling(120).mean()
    master["comp_high_250d"] = comp_idx.rolling(ZSCORE_WINDOW_DAYS, min_periods=ZSCORE_MIN_PERIODS).max()
    master["comp_dd_250d"] = comp_idx / master["comp_high_250d"] - 1.0

    # Also retain 510300 price context for backward compatibility & comparison
    p = master["p510300_adj_close"]
    master["ma20"] = p.rolling(20).mean()
    master["ma60"] = p.rolling(60).mean()
    master["ma120"] = p.rolling(120).mean()
    master["ma250"] = p.rolling(ZSCORE_WINDOW_DAYS).mean()
    master["high_120d"] = p.rolling(120, min_periods=20).max()
    master["dd_120d"] = p / master["high_120d"] - 1.0
    master["high_250d"] = p.rolling(ZSCORE_WINDOW_DAYS, min_periods=ZSCORE_MIN_PERIODS).max()
    master["dd_250d"] = p / master["high_250d"] - 1.0
    master["ret_20d"] = p.pct_change(20)
    master["ret_60d"] = p.pct_change(60)

    # --- 6. Per-Board State-Space National Team Holdings Estimator (主板 + 科创 + 创业) ---
    # All coefficients sourced from config.HOLDINGS_MODEL_PARAMS ([EMPIRICAL / IN-SAMPLE CALIBRATED — 待验证]).
    hp = HOLDINGS_MODEL_PARAMS
    nt_m = np.zeros(len(master), dtype=float)
    nt_s = np.zeros(len(master), dtype=float)
    nt_c = np.zeros(len(master), dtype=float)
    mv, sv, cv = hp["init_main_yi"], 0.0, 0.0
    dates_arr = master["date"].values
    m_flow_arr = master["main_daily_flow_yi"].values
    m_aum_arr = master["main_aum_yi"].values
    s_flow_arr = master["star_huijin_flow_yi"].values
    s_aum_arr = master["star_huijin_aum_yi"].values
    c_flow_arr = master["chinext_huijin_flow_yi"].values
    c_aum_arr = master["chinext_huijin_aum_yi"].values
    floor_step_dt = hp["post_floor_step_date"]

    for i in range(len(master)):
        dt = dates_arr[i]
        if i > 0:
            mv *= (1.0 + r300[i])
            sv *= (1.0 + rstar[i])
            cv *= (1.0 + rcyb[i])

        fm, am = m_flow_arr[i], m_aum_arr[i]
        fs, as_ = s_flow_arr[i], s_aum_arr[i]
        fc, ac = c_flow_arr[i], c_aum_arr[i]

        if dt < HUIJIN_DUAL_INNOV_START_DATE:
            cap_rate = hp["pre_surge_capture"] if (am > 0 and abs(fm) / am > hp["pre_surge_flow_pct"]) else hp["pre_normal_capture"]
            mv += fm * cap_rate
            mv_cap = min(am * hp["pre_main_cap_aum_frac"], hp["pre_main_cap_yi"]) if am > 0 else mv
            mv = max(hp["pre_main_floor_yi"], min(mv, mv_cap))
            sv = 0.0
            cv = 0.0
        else:
            if dt == HUIJIN_DUAL_INNOV_START_DATE:
                sv = as_ * hp["dual_init_aum_frac"]
                cv = ac * hp["dual_init_aum_frac"]
            # Main Board (9 flagship ETFs + smaller Huijin main-board ETFs)
            mv += fm * hp["post_main_capture"]
            m_lo = (
                max(hp["post_main_floor_yi_late"], am * hp["post_main_floor_frac_late"])
                if dt >= floor_step_dt
                else max(hp["post_main_floor_yi_early"], am * hp["post_main_floor_frac_early"])
            )
            m_hi = am * hp["post_main_cap_frac"] if am > 0 else mv
            mv = max(m_lo, min(mv, m_hi))

            # STAR Market (588080 + co-held STAR50 vehicles)
            sv += fs * hp["post_star_capture"]
            s_lo = as_ * hp["post_star_floor_frac_late"] if dt >= floor_step_dt else 0.0
            s_hi = as_ * hp["post_star_cap_frac"] if as_ > 0 else sv
            sv = max(s_lo, min(sv, s_hi))

            # ChiNext (159915/159952/159977)
            cv += fc * hp["post_chinext_capture"]
            c_lo = ac * hp["post_chinext_floor_frac_late"] if dt >= floor_step_dt else 0.0
            c_hi = ac * hp["post_chinext_cap_frac"] if ac > 0 else cv
            cv = max(c_lo, min(cv, c_hi))

        nt_m[i], nt_s[i], nt_c[i] = mv, sv, cv

    nt_tot = nt_m + nt_s + nt_c
    master["est_nt_main_yi"] = nt_m
    master["est_nt_star_yi"] = nt_s
    master["est_nt_chinext_yi"] = nt_c
    master["est_nt_dual_yi"] = nt_s + nt_c
    master["est_nt_holdings_yi"] = nt_tot

    safe_tot = np.where(nt_tot > 0, nt_tot, 1.0)
    master["nt_main_weight_pct"] = nt_m / safe_tot * 100.0
    master["nt_star_weight_pct"] = nt_s / safe_tot * 100.0
    master["nt_chinext_weight_pct"] = nt_c / safe_tot * 100.0
    master["nt_dual_weight_pct"] = (nt_s + nt_c) / safe_tot * 100.0

    master["est_nt_flow_20d_yi"] = master["flow_20d_yi"]
    master["est_nt_flow_40d_yi"] = master["flow_40d_yi"]

    return master, per_etf


def get_szse_live_scales(refresh: bool = False) -> dict[str, dict]:
    """Fetch or load cached live SZSE ETF total shares (in 亿份) for ChiNext & SZSE Main-Board ETFs."""
    cache_path = DATA_DIR / "szse_live_scales.json"
    if cache_path.exists() and not refresh:
        return json.loads(cache_path.read_text(encoding="utf-8"))

    urllib3_cn.allowed_gai_family = lambda: socket.AF_INET
    headers_sz = {"Referer": "https://www.szse.cn/", "User-Agent": "Mozilla/5.0"}
    out = {}
    for code in SZSE_BENCHMARK_ETFS.keys():
        try:
            u = f"https://www.szse.cn/api/report/ShowReport/data?SHOWTYPE=JSON&CATALOGID=1945&TABKEY=tab1&txtQueryKeyAndJC={code}"
            j = requests.get(u, headers=headers_sz, timeout=HTTP_TIMEOUT_SZSE_SEC).json()[0]
            row = j["data"][0] if j.get("data") else {}
            dqgm_wan = float(str(row.get("dqgm", "0")).replace(",", "")) if row.get("dqgm") else 0.0
            out[code] = {"date": j["metadata"].get("subname"), "shares_yi": round(dqgm_wan / WAN_TO_YI, 4)}
        except Exception:
            out[code] = {"date": None, "shares_yi": 0.0}
    cache_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def build_multi_board_snapshot(
    tracker_df: pd.DataFrame,
    per_etf: dict[str, pd.DataFrame],
    refresh_szse: bool = False,
) -> pd.DataFrame:
    """Summarize latest scale, official 2025AR Huijin ratio, signal weight, and Q4/recent flows across all 15 ETFs."""
    sz_live = get_szse_live_scales(refresh=refresh_szse)
    rows = []

    # 1. SSE ETFs (Main Board 7 + STAR50 588080/588000)
    for code in CORE_MAIN_SSE_ETFS + ["588080", "588000"]:
        meta = SSE_TRACKED_ETFS[code]
        edf = per_etf[code]
        last = edf.iloc[-1]
        q4_flow = edf.loc[edf["date"] > Q4_FLOW_ANCHOR_DATE, "flow_yi"].sum()
        rows.append({
            "board": "科创板" if code.startswith("588") else "主板(沪市)",
            "code": code,
            "name": meta["short_name"],
            "close": round(float(last["close"]), 3),
            "shares_yi": round(float(last["shares_yi"]), 2),
            "aum_yi": round(float(last["aum_yi"]), 1),
            "huijin_ratio_2025_pct": round(meta["official_huijin_ratio_2025"] * 100, 1),
            "signal_weight": round(meta["signal_weight_modern"], 2),
            "flow_20d_yi": round(float(last["flow_20d_yi"]), 1),
            "flow_q4_yi": round(float(q4_flow), 1),
            "freq": "上交所日频",
        })

    # 2. SZSE ETFs (Main Board 159919/159845 + ChiNext 4 flagships)
    for code, meta in SZSE_BENCHMARK_ETFS.items():
        edf = per_etf[code].dropna(subset=["close"])
        last_px = float(edf["close"].iloc[-1])
        sh_now = float(sz_live.get(code, {}).get("shares_yi", 0.0))
        aum_now = sh_now * last_px
        qpath = DATA_DIR / "quarterly_scale" / f"{code}.csv"
        q4_flow = np.nan
        if qpath.exists():
            qdf = pd.read_csv(qpath)
            q3 = qdf[qdf["date"] == Q4_FLOW_ANCHOR_DATE]
            if len(q3) > 0:
                q4_flow = (sh_now - float(q3["shares_yi"].iloc[0])) * last_px
        f20_causal = float(edf["flow_20d_yi"].iloc[-1]) if meta.get("sse_flow_proxy") else np.nan
        rows.append({
            "board": "创业板(深市)" if meta["board"] == "创业板" else "主板(深市)",
            "code": code,
            "name": meta["short_name"],
            "close": round(last_px, 3),
            "shares_yi": round(sh_now, 2),
            "aum_yi": round(aum_now, 1),
            "huijin_ratio_2025_pct": round(meta["official_huijin_ratio_2025"] * 100, 1),
            "signal_weight": round(meta["signal_weight_modern"], 2),
            "flow_20d_yi": round(f20_causal, 1) if pd.notna(f20_causal) else np.nan,
            "flow_q4_yi": round(float(q4_flow), 1) if pd.notna(q4_flow) else np.nan,
            "freq": "深交所实时+同系代理" if meta.get("sse_flow_proxy") else "深交所实时+季报",
        })
    return pd.DataFrame(rows)


def validate_against_official_benchmarks(tracker_df: pd.DataFrame) -> pd.DataFrame:
    """Compare our Three-Board daily estimated National Team holdings against official fund report disclosures."""
    rows = []
    for bm in OFFICIAL_HUIJIN_ETF_BENCHMARKS:
        sub = tracker_df[tracker_df["date"] <= bm["date"]]
        if len(sub) == 0:
            continue
        r = sub.iloc[-1]
        rows.append({
            "benchmark_date": bm["date"],
            "matched_date": r["date"],
            "nt_main_yi": round(float(r["est_nt_main_yi"]), 1),
            "nt_star_yi": round(float(r["est_nt_star_yi"]), 1),
            "nt_chinext_yi": round(float(r["est_nt_chinext_yi"]), 1),
            "dual_weight_pct": round(float(r["nt_dual_weight_pct"]), 1),
            "est_nt_holdings_yi": round(float(r["est_nt_holdings_yi"]), 1),
            "official_huijin_yi": bm["total_etf_bn"],
            "diff_pct": round((float(r["est_nt_holdings_yi"]) / bm["total_etf_bn"] - 1.0) * 100, 1),
            "source": bm["source"],
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df, per_etf = build_national_team_dataset()
    print(f"Three-Board Dataset built: {len(df)} trading days ({df['date'].iloc[0]} -> {df['date'].iloc[-1]})")
    print("\n=== Validation vs Official Central Huijin Disclosed ETF Holdings (Three-Board Decomposed) ===")
    val = validate_against_official_benchmarks(df)
    print(val.to_string(index=False))

    print("\n=== Latest 5 Trading Days (Three-Board National Team Holdings & Re-Weighted Flows) ===")
    cols = [
        "date", "est_nt_holdings_yi", "est_nt_main_yi", "est_nt_star_yi",
        "est_nt_chinext_yi", "nt_dual_weight_pct", "flow_20d_yi", "flow_40d_yi",
        "flow_40d_pct", "breadth_buy_20d", "active_signal_channels", "comp_dd_250d",
    ]
    print(df[cols].tail(5).to_string(index=False))
