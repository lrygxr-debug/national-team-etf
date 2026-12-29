"""Real market data fetcher for broad-based ETFs and official SSE daily ETF shares."""

import datetime
import json
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import urllib3.util.connection as urllib3_cn

from config import (
    CHINA_UTC_OFFSET_HOURS,
    DATA_DIR,
    DEFAULT_FETCH_END_DATE,
    DEFAULT_FETCH_START_DATE,
    EM_NAV_PAGE_SIZE,
    HTTP_TIMEOUT_EASTMONEY_SEC,
    HTTP_TIMEOUT_SSE_SEC,
    HTTP_TIMEOUT_YAHOO_SEC,
    SSE_CHECKPOINT_INTERVAL,
    SSE_DEFAULT_WORKERS,
    SSE_MAX_RETRIES,
    SSE_RETRY_BACKOFF_SEC,
    SSE_TRACKED_ETFS,
    SZSE_BENCHMARK_ETFS,
    WAN_TO_YI,
)

# Force IPv4 to avoid unreachable IPv6 routes on Chinese exchange endpoints
urllib3_cn.allowed_gai_family = lambda: socket.AF_INET

DATA_DIR.mkdir(parents=True, exist_ok=True)


def fetch_yahoo_ohlcv(
    yf_symbol: str,
    start_date: str = DEFAULT_FETCH_START_DATE,
    end_date: str = DEFAULT_FETCH_END_DATE,
) -> pd.DataFrame:
    """Fetch daily OHLCV + adjusted close from Yahoo Finance."""
    p1 = int(datetime.datetime.strptime(start_date, "%Y-%m-%d").timestamp())
    p2 = int(datetime.datetime.strptime(end_date, "%Y-%m-%d").timestamp())
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yf_symbol}?period1={p1}&period2={p2}&interval=1d"
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(url, headers=headers, timeout=HTTP_TIMEOUT_YAHOO_SEC)
    resp.raise_for_status()
    payload = resp.json()["chart"]["result"][0]
    ts = payload.get("timestamp", [])
    quote = payload["indicators"]["quote"][0]
    adjclose = payload["indicators"].get("adjclose", [{}])[0].get("adjclose", quote["close"])

    # Convert timestamps using Asia/Shanghai date so trading dates align with SSE calendar
    tz_cn = datetime.timezone(datetime.timedelta(hours=CHINA_UTC_OFFSET_HOURS))
    dates = [datetime.datetime.fromtimestamp(t, tz=tz_cn).strftime("%Y-%m-%d") for t in ts]

    df = pd.DataFrame({
        "date": dates,
        "open": quote["open"],
        "high": quote["high"],
        "low": quote["low"],
        "close": quote["close"],
        "adj_close": adjclose,
        "volume": quote["volume"],
    })
    df = df.dropna(subset=["close"]).drop_duplicates(subset=["date"], keep="last").sort_values("date")
    # Adjust open/high/low by adj_factor so backtest uses dividend- and split-adjusted total return prices
    df["adj_factor"] = df["adj_close"] / df["close"]
    df["adj_open"] = df["open"] * df["adj_factor"]
    df["adj_high"] = df["high"] * df["adj_factor"]
    df["adj_low"] = df["low"] * df["adj_factor"]
    return df.reset_index(drop=True)


def fetch_all_prices(force: bool = False) -> dict[str, pd.DataFrame]:
    """Fetch and cache daily OHLCV for all tracked SSE and SZSE broad-based ETFs."""
    price_dir = DATA_DIR / "prices"
    price_dir.mkdir(parents=True, exist_ok=True)
    all_meta = {**SSE_TRACKED_ETFS, **SZSE_BENCHMARK_ETFS}
    dfs = {}
    for code, meta in all_meta.items():
        fpath = price_dir / f"{code}.csv"
        if fpath.exists() and not force:
            dfs[code] = pd.read_csv(fpath)
            continue
        df = fetch_yahoo_ohlcv(meta["yf_symbol"])
        df.to_csv(fpath, index=False)
        dfs[code] = df
        print(f"[PRICE] {code} ({meta['name']}): {len(df)} rows, {df['date'].iloc[0]} -> {df['date'].iloc[-1]}")
    return dfs


def fetch_eastmoney_nav(code: str, pages: int = 3) -> pd.DataFrame:
    """Fetch recent daily unit NAV (单位净值) from Eastmoney for cross-validation."""
    headers = {"Referer": "https://fundf10.eastmoney.com/", "User-Agent": "Mozilla/5.0"}
    rows = []
    for p in range(1, pages + 1):
        u = f"https://api.fund.eastmoney.com/f10/lsjz?fundCode={code}&pageIndex={p}&pageSize={EM_NAV_PAGE_SIZE}"
        r = requests.get(u, headers=headers, timeout=HTTP_TIMEOUT_EASTMONEY_SEC).json()
        for item in r.get("Data", {}).get("LSJZList", []):
            rows.append({
                "date": item["FSRQ"],
                "nav": float(item["DWJZ"]) if item["DWJZ"] else np.nan,
                "acc_nav": float(item["LJJZ"]) if item["LJJZ"] else np.nan,
            })
    return pd.DataFrame(rows).drop_duplicates("date").sort_values("date")


def fetch_eastmoney_quarterly_scale(code: str) -> pd.DataFrame:
    """Fetch quarterly fund share & AUM table from Eastmoney F10 gmbd."""
    headers = {"Referer": "https://fundf10.eastmoney.com/", "User-Agent": "Mozilla/5.0"}
    u = f"https://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=gmbd&code={code}"
    r = requests.get(u, headers=headers, timeout=HTTP_TIMEOUT_EASTMONEY_SEC)
    r.raise_for_status()
    rows = re.findall(
        r"<tr><td>(\d{4}-\d{2}-\d{2})</td><td[^>]*>([^<]*)</td><td[^>]*>([^<]*)</td>"
        r"<td[^>]*>([^<]*)</td><td[^>]*>([^<]*)</td><td[^>]*>([^<]*)</td></tr>",
        r.text,
    )
    parsed = []
    def _num(s):
        s = s.replace(",", "").replace("%", "").strip()
        if s in ("", "---", "--"):
            return np.nan
        return float(s)
    for dt, sub, red, end_sh, end_aum, chg in rows:
        parsed.append({
            "date": dt,
            "sub_yi": _num(sub),
            "red_yi": _num(red),
            "shares_yi": _num(end_sh),
            "aum_yi": _num(end_aum),
        })
    df = pd.DataFrame(parsed).sort_values("date").reset_index(drop=True)
    return df


import threading
_thread_local = threading.local()


def _get_sse_session() -> requests.Session:
    if not hasattr(_thread_local, "session"):
        s = requests.Session()
        s.headers.update({
            "Referer": "https://www.sse.com.cn/",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
            "Connection": "keep-alive",
        })
        _thread_local.session = s
    return _thread_local.session


def _fetch_sse_day(date_str: str, tracked_codes: set[str]) -> tuple[str, dict[str, float]]:
    """Fetch official SSE ETF total shares (in 万份) for one trading day with retries."""
    url = (
        "https://query.sse.com.cn/commonQuery.do"
        f"?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE={date_str}"
    )
    sess = _get_sse_session()
    for attempt in range(SSE_MAX_RETRIES):
        try:
            r = sess.get(url, timeout=HTTP_TIMEOUT_SSE_SEC)
            if r.status_code == 200:
                data = r.json().get("result", [])
                out = {}
                for row in data:
                    code = row.get("SEC_CODE")
                    if code in tracked_codes:
                        vol_str = str(row.get("TOT_VOL", "")).replace(",", "").strip()
                        if vol_str:
                            out[code] = float(vol_str)  # unit: 万份 (10,000 shares)
                return date_str, out
        except Exception:
            time.sleep(SSE_RETRY_BACKOFF_SEC * (attempt + 1))
    return date_str, {}


def fetch_sse_daily_shares(
    trading_dates: list[str],
    force: bool = False,
    max_workers: int = SSE_DEFAULT_WORKERS,
) -> pd.DataFrame:
    """Fetch official daily SSE ETF total shares (in 亿份) for all trading dates with caching."""
    fpath = DATA_DIR / "sse_etf_daily_shares_yi.csv"
    tracked_codes = set(SSE_TRACKED_ETFS.keys())

    existing_df = None
    done_dates = set()
    if fpath.exists() and not force:
        existing_df = pd.read_csv(fpath)
        done_dates = set(existing_df["date"].tolist())

    missing_dates = [d for d in trading_dates if d not in done_dates]
    print(f"[SSE SHARES] Total trading dates: {len(trading_dates)}, cached: {len(done_dates)}, to fetch: {len(missing_dates)}")

    records = []
    if existing_df is not None and len(existing_df) > 0:
        records = existing_df.to_dict("records")

    if missing_dates:
        t0 = time.time()
        completed = 0
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(_fetch_sse_day, dt, tracked_codes): dt for dt in missing_dates}
            for fut in as_completed(futures):
                dt, vals = fut.result()
                completed += 1
                if vals:
                    row = {"date": dt}
                    for c in sorted(tracked_codes):
                        # Convert 万份 -> 亿份 (divide by 10,000)
                        row[c] = round(vals[c] / WAN_TO_YI, 6) if c in vals else np.nan
                    records.append(row)
                if completed % SSE_CHECKPOINT_INTERVAL == 0 or completed == len(missing_dates):
                    elapsed = time.time() - t0
                    rate = completed / max(elapsed, 0.1)
                    print(f"[SSE SHARES] Progress {completed}/{len(missing_dates)} ({rate:.1f} days/s, {elapsed:.1f}s)")
                    # Checkpoint save
                    tmp_df = pd.DataFrame(records).drop_duplicates("date").sort_values("date")
                    tmp_df.to_csv(fpath, index=False)

    df = pd.DataFrame(records).drop_duplicates("date").sort_values("date").reset_index(drop=True)
    df.to_csv(fpath, index=False)
    return df


def main():
    print("=== Step 1: Fetching Yahoo Finance OHLCV (2015-2026) ===")
    prices = fetch_all_prices()

    # Use 510300 trading calendar as master A-share trading calendar
    trading_dates = prices["510300"]["date"].tolist()

    print("\n=== Step 2: Fetching Eastmoney quarterly scale for cross-validation ===")
    q_dir = DATA_DIR / "quarterly_scale"
    q_dir.mkdir(parents=True, exist_ok=True)
    for code in list(SSE_TRACKED_ETFS.keys()) + list(SZSE_BENCHMARK_ETFS.keys()):
        try:
            qdf = fetch_eastmoney_quarterly_scale(code)
            qdf.to_csv(q_dir / f"{code}.csv", index=False)
            print(f"[EM QUARTERLY] {code}: {len(qdf)} quarters, latest={qdf['date'].iloc[-1] if len(qdf) else None}")
        except Exception as e:
            print(f"[EM QUARTERLY] {code} failed: {e}")

    print("\n=== Step 3: Fetching Official SSE Daily ETF Shares (2015-2026) ===")
    shares_df = fetch_sse_daily_shares(trading_dates, max_workers=SSE_DEFAULT_WORKERS)
    print(f"\n[DONE] Saved SSE daily shares: {len(shares_df)} days, {shares_df['date'].iloc[0]} -> {shares_df['date'].iloc[-1]}")
    print(shares_df.tail(5).to_string(index=False))


if __name__ == "__main__":
    main()
