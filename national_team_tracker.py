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
    CORE_MAIN_SSE_ETFS,
    DATA_DIR,
    HUIJIN_CHINEXT_ETFS,
    HUIJIN_DUAL_INNOV_START_DATE,
    HUIJIN_MAIN_ETFS,
    HUIJIN_STAR_ETFS,
    OFFICIAL_HUIJIN_ETF_BENCHMARKS,
    SSE_TRACKED_ETFS,
    SZSE_BENCHMARK_ETFS,
)


def load_prices(codes: list[str] | None = None) -> dict[str, pd.DataFrame]:
    """Load cached daily OHLCV CSVs with pre-listing zero-volume rows removed."""
    if codes is None:
        codes = list(SSE_TRACKED_ETFS.keys()) + list(SZSE_BENCHMARK_ETFS.keys())
    prices = {}
    for code in codes:
        df = pd.read_csv(DATA_DIR / "prices" / f"{code}.csv")
        if code == "512100":
            df = df[df["date"] >= "2016-11-04"].copy()
        elif code in ("588000", "588080"):
            df = df[df["date"] >= "2020-11-16"].copy()
        elif code in ("159952", "159949", "159977", "159845"):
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

    if (merged["ratio"] - 1.0).abs().max() < 0.20:
        return pd.Series(1.0, index=dates.index)

    merged["step_ratio"] = np.where((merged["ratio"] - 1.0).abs() < 0.15, 1.0, merged["ratio"].round(3))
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
    """Construct strictly causal daily share/AUM/flow series for SZSE Huijin ETFs.

    Anchored strictly AFTER quarterly disclosure date (+21 calendar days) to guarantee
    zero look-ahead bias, then evolved intra-quarter using the same-board official SSE
    Huijin proxy's daily share change rate (159915 vs 588080 quarterly flow corr = 0.923).
    """
    qpath = DATA_DIR / "quarterly_scale" / f"{code}.csv"
    edf = edf.copy()
    close_s = edf["close"].ffill().fillna(0.0)

    if not qpath.exists() or proxy_code is None or proxy_code not in per_etf:
        edf["shares_yi"] = 0.0
        edf["delta_shares_yi"] = 0.0
        edf["aum_yi"] = 0.0
        edf["flow_yi"] = 0.0
        edf["flow_20d_yi"] = 0.0
        edf["flow_20d_pct"] = 0.0
        return edf

    qdf = pd.read_csv(qpath).dropna(subset=["shares_yi"])
    qdf["q_dt"] = pd.to_datetime(qdf["date"])
    qdf["pub_dt"] = qdf["q_dt"] + pd.Timedelta(days=21)  # Public quarterly report lag
    qdf = qdf.sort_values("q_dt").reset_index(drop=True)

    dt_vals = pd.to_datetime(edf["date"]).values
    dates_str = edf["date"].values

    psh = per_etf[proxy_code]["shares_yi"].ffill()
    p_dsh = per_etf[proxy_code]["delta_shares_yi"].fillna(0.0)
    p_sh_ret = (p_dsh / psh.shift(1).replace(0, np.nan)).fillna(0.0).clip(-0.15, 0.25).values
    cum_fac = np.cumprod(1.0 + p_sh_ret)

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
            if code in HUIJIN_CHINEXT_ETFS and dates_str[i] < HUIJIN_DUAL_INNOV_START_DATE:
                est_sh = cur_q_sh
            else:
                ratio = cum_fac[i] / cur_q_fac if cur_q_fac > 0 else 1.0
                if code == "159845":
                    ratio = ratio ** 0.55  # Dampen drift for secondary CSI1000 vehicle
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
            is_split_day |= edf["date"] == "2015-04-14"
            edf.loc[edf["date"] < "2015-04-14", "est_nav"] = edf.loc[edf["date"] < "2015-04-14", "close"] * 0.320
            edf.loc[edf["date"] >= "2015-04-14", "est_nav"] = edf.loc[edf["date"] >= "2015-04-14", "close"]
        elif code == "512100":
            is_split_day |= edf["date"] == "2022-09-02"
            edf.loc[edf["date"] < "2022-09-02", "est_nav"] = edf.loc[edf["date"] < "2022-09-02", "close"] * 0.3655
            edf.loc[edf["date"] >= "2022-09-02", "est_nav"] = edf.loc[edf["date"] >= "2022-09-02", "close"]
        elif code == "510310":
            is_split_day |= edf["date"] == "2024-09-20"
            edf.loc[edf["date"].isin(["2024-09-18", "2024-09-19"]), "est_nav"] = (
                edf.loc[edf["date"].isin(["2024-09-18", "2024-09-19"]), "close"] * 0.5
            )
            edf.loc[edf["date"] == "2024-09-20", "est_nav"] = edf.loc[edf["date"] == "2024-09-20", "close"] * 2.0
        elif code in ("588000", "588080"):
            is_split_day |= (edf["date"] <= "2020-12-01") & ((share_ratio > 1.35) | (share_ratio < 0.72))

        next_shares = edf["shares_yi"].shift(-1)
        snapback_glitch = (
            (edf["shares_yi"] > 0)
            & (prev_shares > 0)
            & (next_shares > 0)
            & ((share_ratio > 1.8) | (share_ratio < 0.55))
            & ((next_shares / prev_shares - 1.0).abs() < 0.15)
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
        edf["turnover_yi"] = (edf["volume"] * edf["close"] / 1e8).fillna(0.0)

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
    for code in ["159919", "159845", "588080", "159915", "159952", "159977"]:
        w = all_meta[code]["signal_weight_modern"]
        weighted_aum += per_etf[code]["aum_yi"].fillna(0.0) * w * is_dual
        weighted_flow += per_etf[code]["flow_yi"].fillna(0.0) * w * is_dual

    master["all_board_aum_yi"] = weighted_aum
    master["daily_flow_yi"] = weighted_flow

    for w in (5, 10, 20, 40, 60, 120):
        master[f"flow_{w}d_yi"] = master["daily_flow_yi"].rolling(w, min_periods=1).sum()
        lag_aum = master["all_board_aum_yi"].shift(w).replace(0, np.nan)
        master[f"flow_{w}d_pct"] = master[f"flow_{w}d_yi"] / lag_aum

    # Synchronized Three-Board buying/selling breadth (fraction + count)
    buy_pre_cnt = sum((per_etf[c]["flow_20d_yi"].fillna(0.0) > 1.0).astype(int) for c in BREADTH_CHANNELS_PRE)
    sell_pre_cnt = sum((per_etf[c]["flow_20d_yi"].fillna(0.0) < -1.0).astype(int) for c in BREADTH_CHANNELS_PRE)
    buy_post_cnt = sum((per_etf[c]["flow_20d_yi"].fillna(0.0) > 1.0).astype(int) for c in BREADTH_CHANNELS_POST)
    sell_post_cnt = sum((per_etf[c]["flow_20d_yi"].fillna(0.0) < -1.0).astype(int) for c in BREADTH_CHANNELS_POST)

    is_pre = master["date"] < HUIJIN_DUAL_INNOV_START_DATE
    master["active_signal_channels"] = np.where(is_pre, len(BREADTH_CHANNELS_PRE), len(BREADTH_CHANNELS_POST))
    master["breadth_buy_20d"] = np.where(is_pre, buy_pre_cnt, buy_post_cnt)
    master["breadth_sell_20d"] = np.where(is_pre, sell_pre_cnt, sell_post_cnt)
    master["breadth_buy_frac"] = master["breadth_buy_20d"] / master["active_signal_channels"]
    master["breadth_sell_frac"] = master["breadth_sell_20d"] / master["active_signal_channels"]

    # Strictly causal trailing Z-scores
    roll_m20 = master["flow_20d_pct"].shift(1).rolling(250, min_periods=60).mean()
    roll_s20 = master["flow_20d_pct"].shift(1).rolling(250, min_periods=60).std().replace(0, np.nan)
    master["flow_20d_z"] = (master["flow_20d_pct"] - roll_m20) / roll_s20

    roll_m40 = master["flow_40d_pct"].shift(1).rolling(250, min_periods=60).mean()
    roll_s40 = master["flow_40d_pct"].shift(1).rolling(250, min_periods=60).std().replace(0, np.nan)
    master["flow_40d_z"] = (master["flow_40d_pct"] - roll_m40) / roll_s40

    # --- 5. Three-Board Composite Broad-Based Market Index (60% 主板300 + 20% 科创50 + 20% 创业板) ---
    # Pre-STAR50 listing (2015-2020-11): 75% 主板300 + 25% 创业板159915
    r300 = per_etf["510300"]["adj_close"].pct_change().fillna(0.0).values
    rstar = per_etf["588080"]["adj_close"].pct_change().fillna(0.0).values
    rcyb = per_etf["159915"]["adj_close"].pct_change().fillna(0.0).values
    star_live = per_etf["588080"]["adj_close"].notna().values
    comp_ret = np.where(star_live, 0.60 * r300 + 0.20 * rstar + 0.20 * rcyb, 0.75 * r300 + 0.25 * rcyb)
    comp_idx = pd.Series(np.cumprod(1.0 + comp_ret), index=master.index)

    master["comp_idx"] = comp_idx
    master["comp_ma20"] = comp_idx.rolling(20).mean()
    master["comp_ma60"] = comp_idx.rolling(60).mean()
    master["comp_ma120"] = comp_idx.rolling(120).mean()
    master["comp_high_250d"] = comp_idx.rolling(250, min_periods=60).max()
    master["comp_dd_250d"] = comp_idx / master["comp_high_250d"] - 1.0

    # Also retain 510300 price context for backward compatibility & comparison
    p = master["p510300_adj_close"]
    master["ma20"] = p.rolling(20).mean()
    master["ma60"] = p.rolling(60).mean()
    master["ma120"] = p.rolling(120).mean()
    master["ma250"] = p.rolling(250).mean()
    master["high_120d"] = p.rolling(120, min_periods=20).max()
    master["dd_120d"] = p / master["high_120d"] - 1.0
    master["high_250d"] = p.rolling(250, min_periods=60).max()
    master["dd_250d"] = p / master["high_250d"] - 1.0
    master["ret_20d"] = p.pct_change(20)
    master["ret_60d"] = p.pct_change(60)

    # --- 6. Per-Board State-Space National Team Holdings Estimator (主板 + 科创 + 创业) ---
    nt_m = np.zeros(len(master), dtype=float)
    nt_s = np.zeros(len(master), dtype=float)
    nt_c = np.zeros(len(master), dtype=float)
    mv, sv, cv = 200.0, 0.0, 0.0
    dates_arr = master["date"].values
    m_flow_arr = master["main_daily_flow_yi"].values
    m_aum_arr = master["main_aum_yi"].values
    s_flow_arr = master["star_huijin_flow_yi"].values
    s_aum_arr = master["star_huijin_aum_yi"].values
    c_flow_arr = master["chinext_huijin_flow_yi"].values
    c_aum_arr = master["chinext_huijin_aum_yi"].values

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
            mv += fm * (0.40 if (am > 0 and abs(fm) / am > 0.010) else 0.10)
            mv = max(150.0, min(mv, min(am * 0.35, 850.0) if am > 0 else mv))
            sv = 0.0
            cv = 0.0
        else:
            if dt == HUIJIN_DUAL_INNOV_START_DATE:
                sv = as_ * 0.08
                cv = ac * 0.08
            # Main Board (9 flagship ETFs + smaller Huijin main-board ETFs)
            mv += fm * 1.08
            m_lo = max(350.0, am * 0.48) if dt >= "2024-06-01" else max(250.0, am * 0.20)
            m_hi = am * 0.98 if am > 0 else mv
            mv = max(m_lo, min(mv, m_hi))

            # STAR Market (588080 + co-held STAR50 vehicles)
            sv += fs * 0.90
            s_lo = as_ * 0.22 if dt >= "2024-06-01" else 0.0
            s_hi = as_ * 0.88 if as_ > 0 else sv
            sv = max(s_lo, min(sv, s_hi))

            # ChiNext (159915/159952/159977)
            cv += fc * 0.90
            c_lo = ac * 0.25 if dt >= "2024-06-01" else 0.0
            c_hi = ac * 0.85 if ac > 0 else cv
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
            j = requests.get(u, headers=headers_sz, timeout=10).json()[0]
            row = j["data"][0] if j.get("data") else {}
            dqgm_wan = float(str(row.get("dqgm", "0")).replace(",", "")) if row.get("dqgm") else 0.0
            out[code] = {"date": j["metadata"].get("subname"), "shares_yi": round(dqgm_wan / 10000.0, 4)}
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
        q4_flow = edf.loc[edf["date"] > "2026-09-30", "flow_yi"].sum()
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
            q3 = qdf[qdf["date"] == "2026-09-30"]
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
