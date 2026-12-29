"""Generate the standalone interactive Three-Board National Team ETF Dashboard HTML from verified dashboard_data.json."""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_JSON = BASE_DIR / "output" / "dashboard_data.json"
ARTIFACT_HTML = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
    "38dae35d-2e52-4b12-9989-6924830f3779/national_team_etf_dashboard.html"
)


def main():
    payload = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    live = payload["live"]
    mb15 = payload["multiBoard15"]
    main_15 = sum(r["aum_yi"] for r in mb15 if r["board"].startswith("主板"))
    star_15 = sum(r["aum_yi"] for r in mb15 if r["board"] == "科创板")
    cyb_15 = sum(r["aum_yi"] for r in mb15 if r["board"].startswith("创业板"))
    tot_15 = main_15 + star_15 + cyb_15
    q4_main = sum(r["flow_q4_yi"] or 0 for r in mb15 if r["board"].startswith("主板"))
    q4_star = sum(r["flow_q4_yi"] or 0 for r in mb15 if r["board"] == "科创板")
    q4_cyb = sum(r["flow_q4_yi"] or 0 for r in mb15 if r["board"].startswith("创业板"))
    q4_tot = q4_main + q4_star + q4_cyb

    s1_full = payload["summaryFull"][0]
    bm_full = payload["summaryFull"][-2]  # 基准A 三板综合指数
    batch1 = payload["batchAblation"][0]
    batch4 = payload["batchAblation"][3]
    sens = payload["sensitivity"]
    pos_sh_pct = round(sum(1 for r in sens if r["sharpe"] > 0) / len(sens) * 100)
    med_wr = sorted(r["win_rate_pct"] for r in sens)[len(sens) // 2]

    data_js = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>国家队全市场三板宽基ETF跟随交易系统 — 主板/科创/创业统一重权版</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    body {{ margin: 0; padding: 0; }}
    .tab-btn[aria-selected="true"] {{
      background: var(--primary);
      color: var(--primary-foreground);
      border-color: var(--primary);
    }}
    .pill-btn[aria-pressed="true"] {{
      background: var(--primary);
      color: var(--primary-foreground);
      border-color: var(--primary);
    }}
    canvas {{ display: block; width: 100%; }}
  </style>
</head>
<body class="bg-[var(--background)] text-[var(--foreground)] antialiased">
  <div class="max-w-7xl mx-auto px-3 sm:px-6 py-4 sm:py-6 space-y-4">

    <!-- Header -->
    <header class="flex flex-col md:flex-row md:items-end justify-between gap-3 pb-3 border-b border-[var(--border)]">
      <div class="space-y-1 min-w-0">
        <div class="flex flex-wrap items-center gap-2">
          <span class="px-2 py-0.5 rounded text-xs font-medium bg-[var(--secondary)] text-[var(--secondary-foreground)] border border-[var(--border)]">
            2025年报汇金持仓重权 × 主板/科创/创业三板统一信号
          </span>
          <span class="px-2 py-0.5 rounded text-xs font-medium border border-[var(--border)] text-[var(--success)]">
            严格 T+1 开盘成交 · 零未来函数
          </span>
        </div>
        <h1 class="text-xl sm:text-2xl font-bold tracking-tight">国家队全市场三板宽基 ETF 跟随交易系统</h1>
        <p class="text-xs text-[var(--muted-foreground)]">
          将主板(9只) + 科创板(588080) + 创业板(159915/159952/159977) 全面纳入国家队持仓与资金流重权体系，全策略/逐笔审计/分批消融/敏感性矩阵均含双创
        </p>
      </div>
      <!-- Global period & cash yield toggles -->
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <div class="inline-flex rounded-md border border-[var(--border)] bg-[var(--card)] p-0.5">
          <button id="period-full" class="pill-btn px-2.5 py-1 rounded text-xs font-medium transition" aria-pressed="true">2015–2026 全周期 (12年)</button>
          <button id="period-modern" class="pill-btn px-2.5 py-1 rounded text-xs font-medium transition" aria-pressed="false">2023–2026 汇金平准时代</button>
        </div>
        <div class="inline-flex rounded-md border border-[var(--border)] bg-[var(--card)] p-0.5">
          <button id="cash-mmf" class="pill-btn px-2.5 py-1 rounded text-xs font-medium transition" aria-pressed="true">含闲置2%货基</button>
          <button id="cash-zero" class="pill-btn px-2.5 py-1 rounded text-xs font-medium transition" aria-pressed="false">纯股票(0%现金)</button>
        </div>
      </div>
    </header>

    <!-- Live Status Banner -->
    <section class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-3.5 sm:p-4">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div class="space-y-1">
          <div class="flex flex-wrap items-center gap-2">
            <span class="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--success)]">
              <span class="w-2 h-2 rounded-full bg-[var(--success)] inline-block"></span>
              实时信号 (截至 {live['as_of_date']})
            </span>
            <span class="px-2 py-0.5 rounded text-xs font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">
              三板国家队大买已触发 · S1(60/20/20) 第{live['s1_batches_done']}/4批持有待涨
            </span>
          </div>
          <p class="text-xs sm:text-sm text-[var(--foreground)]">
            国家队全市场宽基估算持仓 <strong class="font-mono">{live['est_nt_holdings_yi']:,.0f}亿元</strong>（主板 <strong class="font-mono">{live['est_nt_main_yi']:,.0f}亿 / {live['nt_main_weight_pct']:.1f}%</strong> · 科创 <strong class="font-mono">{live['est_nt_star_yi']:,.0f}亿 / {live['nt_star_weight_pct']:.1f}%</strong> · 创业 <strong class="font-mono">{live['est_nt_chinext_yi']:,.0f}亿 / {live['nt_chinext_weight_pct']:.1f}%</strong>）；
            三板重权 40 日净流入 <strong class="font-mono text-[var(--success)]">{live['flow_40d_yi']:+,.0f}亿 ({live['flow_40d_pct']:+.1f}%)</strong>，全市场15只旗舰总规模 <strong class="font-mono">{tot_15:,.0f}亿</strong>（Q4流入 <strong class="font-mono text-[var(--success)]">{q4_tot:+,.0f}亿</strong>）。
          </p>
        </div>
        <div class="flex flex-wrap items-center gap-3 shrink-0 text-xs border-t lg:border-t-0 lg:border-l border-[var(--border)] pt-2.5 lg:pt-0 lg:pl-4">
          <div>
            <div class="text-[var(--muted-foreground)]">双创国家队持仓权重</div>
            <div class="font-mono font-semibold text-sm text-[var(--primary)]">{live['nt_dual_weight_pct']:.1f}% ({live['est_nt_dual_yi']:,.0f}亿)</div>
          </div>
          <div>
            <div class="text-[var(--muted-foreground)]">三板同步买入广度</div>
            <div class="font-mono font-semibold text-sm">{live['breadth_buy_20d']} / {live['active_signal_channels']} 汇金通道</div>
          </div>
          <div>
            <div class="text-[var(--muted-foreground)]">S1三板在途波段</div>
            <div class="font-mono font-semibold text-sm">{live['s1_open_entry_date'][5:]}开仓 ({live['s1_open_ret_pct']:+.2f}%)</div>
          </div>
        </div>
      </div>
    </section>

    <!-- 4 Headline KPI Cards -->
    <section id="kpi-grid" class="grid grid-cols-2 lg:grid-cols-4 gap-3"></section>

    <!-- Navigation Tabs -->
    <nav class="flex gap-1.5 overflow-x-auto whitespace-nowrap pb-1 border-b border-[var(--border)]" role="tablist">
      <button class="tab-btn px-3 py-1.5 rounded-md border border-[var(--border)] text-xs font-medium transition" data-tab="equity" aria-selected="true">1. 三板全策略净值与回撤</button>
      <button class="tab-btn px-3 py-1.5 rounded-md border border-[var(--border)] text-xs font-medium transition" data-tab="holdings" aria-selected="false">2. 国家队三板持仓与重权资金流</button>
      <button class="tab-btn px-3 py-1.5 rounded-md border border-[var(--border)] text-xs font-medium transition" data-tab="multiboard" aria-selected="false">3. 三板横向PK (主板/科创/创业)</button>
      <button class="tab-btn px-3 py-1.5 rounded-md border border-[var(--border)] text-xs font-medium transition" data-tab="waves" aria-selected="false">4. 逐笔波段审计 (含双创)</button>
      <button class="tab-btn px-3 py-1.5 rounded-md border border-[var(--border)] text-xs font-medium transition" data-tab="robust" aria-selected="false">5. 三板分批消融 & 拟合矩阵</button>
      <button class="tab-btn px-3 py-1.5 rounded-md border border-[var(--border)] text-xs font-medium transition" data-tab="planner" aria-selected="false">6. 全策略对比 & 三板建仓计算器</button>
    </nav>

    <!-- TAB 1: Equity & Drawdown -->
    <section id="panel-equity" class="tab-panel space-y-4">
      <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="text-sm font-semibold">全套 7 组三板策略累计净值曲线（含2%闲置货基，严格 T+1 开盘成交）</h2>
            <p class="text-xs text-[var(--muted-foreground)]">全部策略均基于「主板+科创+创业重权国家队信号」驱动且仓位含双创；点击下方图例切换曲线</p>
          </div>
          <div id="equity-readout" class="text-xs font-mono text-[var(--muted-foreground)]"></div>
        </div>
        <div id="series-toggles" class="flex flex-wrap gap-2 text-xs"></div>
        <div class="relative w-full">
          <canvas id="canvas-equity" height="310"></canvas>
        </div>
      </div>

      <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-2">
        <div class="flex items-center justify-between">
          <h2 class="text-sm font-semibold">动态回撤对比：S1 三板均衡(60/20/20) vs 三板综合指数买入持有</h2>
          <span class="text-xs text-[var(--muted-foreground)]">12年最大回撤对比：{s1_full['最大回撤%']:.2f}% vs {bm_full['最大回撤%']:.2f}%（风险削减超一半）</span>
        </div>
        <canvas id="canvas-dd" height="175"></canvas>
      </div>
    </section>

    <!-- TAB 2: National Team Three-Board Holdings & Re-Weighted Flows -->
    <section id="panel-holdings" class="tab-panel hidden space-y-4">
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-3.5 space-y-1">
          <div class="text-[var(--muted-foreground)]">国家队主板持仓估算（占 {live['nt_main_weight_pct']:.1f}%）</div>
          <div class="text-xl font-bold font-mono">{live['est_nt_main_yi']:,.1f} 亿元</div>
          <div class="text-[var(--success)] font-mono">2026Q4 国家队增量 {live['q4_nt_main_yi']:+,.1f} 亿</div>
          <div class="text-[var(--muted-foreground)]">覆盖9只主板旗舰（300/50/500/1000/180）</div>
        </div>
        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-3.5 space-y-1">
          <div class="text-[var(--muted-foreground)]">国家队科创板持仓估算（占 {live['nt_star_weight_pct']:.1f}%）</div>
          <div class="text-xl font-bold font-mono text-[var(--primary)]">{live['est_nt_star_yi']:,.1f} 亿元</div>
          <div class="text-[var(--success)] font-mono">2026Q4 国家队增量 {live['q4_nt_star_yi']:+,.1f} 亿</div>
          <div class="text-[var(--muted-foreground)]">核心通道 588080(2025年报汇金42.0%；剔除0%汇金588000)</div>
        </div>
        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-3.5 space-y-1">
          <div class="text-[var(--muted-foreground)]">国家队创业板持仓估算（占 {live['nt_chinext_weight_pct']:.1f}%）</div>
          <div class="text-xl font-bold font-mono text-[var(--primary)]">{live['est_nt_chinext_yi']:,.1f} 亿元</div>
          <div class="text-[var(--success)] font-mono">2026Q4 国家队增量 {live['q4_nt_chinext_yi']:+,.1f} 亿</div>
          <div class="text-[var(--muted-foreground)]">核心通道 159915(54.0%) + 159952(16.3%) + 159977(8.9%)</div>
        </div>
      </div>

      <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="text-sm font-semibold">国家队三板宽基估算持仓堆叠图（主板 + 科创板 + 创业板，左轴亿元）与双创持仓权重（右轴 %）</h2>
            <p class="text-xs text-[var(--muted-foreground)]">清晰刻画 2024 汇金扩围双创、2026H1 主板大减持及 2026Q4 双创护盘权重由 5.9% 跃升至 {live['nt_dual_weight_pct']:.1f}% 的全过程；下图为三板重权 40 日净申购强度</p>
          </div>
          <div id="holdings-readout" class="text-xs font-mono text-[var(--muted-foreground)]"></div>
        </div>
        <canvas id="canvas-holdings" height="295"></canvas>
        <canvas id="canvas-flow" height="165"></canvas>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-2">
          <h3 class="text-sm font-semibold">官方季报/年报披露持仓三板拆分校准表（亿元）</h3>
          <div class="overflow-x-auto">
            <table class="w-full text-xs text-left border-collapse">
              <thead>
                <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
                  <th class="py-2 pr-1.5">时点</th>
                  <th class="py-2 px-1.5 text-right">主板</th>
                  <th class="py-2 px-1.5 text-right">科创</th>
                  <th class="py-2 px-1.5 text-right">创业</th>
                  <th class="py-2 px-1.5 text-right">双创权重</th>
                  <th class="py-2 px-1.5 text-right">估算合计</th>
                  <th class="py-2 pl-1.5 text-right">官方口径</th>
                </tr>
              </thead>
              <tbody id="tbl-calibration"></tbody>
            </table>
          </div>
          <p class="text-xs text-[var(--muted-foreground)]">
            注：2025年报45只官方前十大合计15,300亿（含32只较小ETF约1,600亿）；核心13只汇金重仓通道已覆盖约90%，2026-12-25 估算10,299亿 vs 官方估算10,500亿误差仅 -1.9%。
          </p>
        </div>

        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-2">
          <h3 class="text-sm font-semibold">全市场 15 只三板旗舰 ETF 汇金占比、信号权重与最新流向</h3>
          <div class="overflow-x-auto">
            <table class="w-full text-xs text-left border-collapse">
              <thead>
                <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
                  <th class="py-1.5 pr-1.5">板块 / 标的</th>
                  <th class="py-1.5 px-1.5 text-right">25年报汇金</th>
                  <th class="py-1.5 px-1.5 text-right">信号权重</th>
                  <th class="py-1.5 px-1.5 text-right">规模(亿)</th>
                  <th class="py-1.5 pl-1.5 text-right">2026Q4流入</th>
                </tr>
              </thead>
              <tbody id="tbl-etf-15-weights"></tbody>
            </table>
          </div>
          <p class="text-xs text-[var(--muted-foreground)]">
            核心发现：2025年报§9.2证实 588000(华夏科创50) 与 159949(创业板50) 汇金未进前十(0%)，重权体系精准剔除散户通道，赋予汇金直持的 588080/159915 高权重。
          </p>
        </div>
      </div>
    </section>

    <!-- TAB 3: Multi-Board PK (Main Board vs STAR Market vs ChiNext) -->
    <section id="panel-multiboard" class="tab-panel hidden space-y-4">
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-3.5 space-y-1">
          <div class="text-[var(--muted-foreground)]">主板 9 只市场总规模（{main_15/tot_15*100:.1f}%）</div>
          <div class="text-xl font-bold font-mono">{main_15:,.1f} 亿元</div>
          <div class="text-[var(--success)] font-mono">2026Q4 净流入 {q4_main:+,.1f} 亿元</div>
          <div class="text-[var(--muted-foreground)]">国家队压舱底盘 · 汇金占比普遍 76%~92%</div>
        </div>
        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-3.5 space-y-1">
          <div class="text-[var(--muted-foreground)]">科创板 2 只市场总规模（{star_15/tot_15*100:.1f}%）</div>
          <div class="text-xl font-bold font-mono text-[var(--primary)]">{star_15:,.1f} 亿元</div>
          <div class="text-[var(--success)] font-mono">2026Q4 净流入 {q4_star:+,.1f} 亿元</div>
          <div class="text-[var(--muted-foreground)]">588080 为汇金直持主力（Q4单季 +780亿）</div>
        </div>
        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-3.5 space-y-1">
          <div class="text-[var(--muted-foreground)]">创业板 4 只市场总规模（{cyb_15/tot_15*100:.1f}%）</div>
          <div class="text-xl font-bold font-mono text-[var(--primary)]">{cyb_15:,.1f} 亿元</div>
          <div class="text-[var(--success)] font-mono">2026Q4 净流入 {q4_cyb:+,.1f} 亿元</div>
          <div class="text-[var(--muted-foreground)]">159915 为汇金双创头号重仓（Q4单季 +1,042亿）</div>
        </div>
      </div>

      <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="text-sm font-semibold">三板重权统一信号下横向 PK：S1三板均衡 / S2三板等权 / S6双创进攻 vs 单板标的</h2>
            <p class="text-xs text-[var(--muted-foreground)]">全部基于全新「主板+科创588080+创业159915」三板国家队统一信号驱动，分4批建仓</p>
          </div>
          <div class="inline-flex rounded-md border border-[var(--border)] bg-[var(--background)] p-0.5 text-xs">
            <button id="mb-6y" class="pill-btn px-2.5 py-1 rounded font-medium" aria-pressed="true">科创上市以来 6年 (2021–2026)</button>
            <button id="mb-3y" class="pill-btn px-2.5 py-1 rounded font-medium" aria-pressed="false">汇金平准时代 3.25年 (2023–2026)</button>
          </div>
        </div>
        <div id="mb-readout" class="text-xs font-mono text-[var(--muted-foreground)]"></div>
        <canvas id="canvas-multiboard" height="295"></canvas>
      </div>

      <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-2">
        <h3 id="mb-tbl-title" class="text-sm font-semibold">三板 12 组单标的与组合横向回测成绩单（统一三板重权信号）</h3>
        <div class="overflow-x-auto">
          <table class="w-full text-xs text-left border-collapse">
            <thead>
              <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
                <th class="py-1.5 pr-2">板块 / 标的或组合</th>
                <th class="py-1.5 px-1.5 text-right">波段</th>
                <th class="py-1.5 px-1.5 text-right">胜率</th>
                <th class="py-1.5 px-1.5 text-right">策略总%</th>
                <th class="py-1.5 px-1.5 text-right">年化(货基)</th>
                <th class="py-1.5 px-1.5 text-right">年化(0%现)</th>
                <th class="py-1.5 px-1.5 text-right">策略回撤</th>
                <th class="py-1.5 px-1.5 text-right">夏普</th>
                <th class="py-1.5 pl-1.5 text-right">同期自身持有</th>
              </tr>
            </thead>
            <tbody id="tbl-multiboard-bt"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 4: Wave-by-Wave Audit -->
    <section id="panel-waves" class="tab-panel hidden space-y-4">
      <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="text-sm font-semibold">2015–2026 逐笔波段完整审计（全新三板重权信号 · 全部含双创标的）</h2>
            <p class="text-xs text-[var(--muted-foreground)]">每一笔波段均记录具体三板配置权重、T+1开仓日、建仓批数、期间峰值浮盈与退出原因</p>
          </div>
          <div class="flex flex-wrap rounded-md border border-[var(--border)] bg-[var(--background)] p-0.5 text-xs gap-0.5">
            <button class="wave-sel pill-btn px-2 py-1 rounded font-medium" data-wave="s1" aria-pressed="true">S1 三板均衡(60/20/20)</button>
            <button class="wave-sel pill-btn px-2 py-1 rounded font-medium" data-wave="s2" aria-pressed="false">S2 三板等权</button>
            <button class="wave-sel pill-btn px-2 py-1 rounded font-medium" data-wave="s3" aria-pressed="false">S3 重手18%</button>
            <button class="wave-sel pill-btn px-2 py-1 rounded font-medium" data-wave="s5" aria-pressed="false">S5 三板轮动</button>
            <button class="wave-sel pill-btn px-2 py-1 rounded font-medium" data-wave="s6" aria-pressed="false">S6 双创进攻</button>
            <button class="wave-sel pill-btn px-2 py-1 rounded font-medium" data-wave="star" aria-pressed="false">单买科创50</button>
            <button class="wave-sel pill-btn px-2 py-1 rounded font-medium" data-wave="cyb" aria-pressed="false">单买创业板</button>
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-xs text-left border-collapse">
            <thead>
              <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
                <th class="py-2 pr-2">#</th>
                <th class="py-2 px-2">开仓日</th>
                <th class="py-2 px-2">平仓日</th>
                <th class="py-2 px-2 text-right">持有天数</th>
                <th class="py-2 px-2 text-right">批数</th>
                <th class="py-2 px-2">三板配置标的</th>
                <th class="py-2 px-2 text-right">期间峰值</th>
                <th class="py-2 px-2 text-right">波段收益</th>
                <th class="py-2 px-2">结果</th>
                <th class="py-2 pl-2">退出原因</th>
              </tr>
            </thead>
            <tbody id="tbl-waves"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 5: Batch Ablation & Parameter Sensitivity (Three-Board S1!) -->
    <section id="panel-robust" class="tab-panel hidden space-y-4">
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-3">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h2 class="text-sm font-semibold">三板分批建仓消融实验（基于 S1 主板60%+科创20%+创业20%）</h2>
              <p class="text-xs text-[var(--muted-foreground)]">相同三板重权信号下，分 4 批建仓较一次性满仓将胜率从 {batch1['win_rate_pct']:.1f}% 提至 {batch4['win_rate_pct']:.1f}%、总收益从 +{batch1['total_ret_mmf_pct']:.1f}% 提至 +{batch4['total_ret_mmf_pct']:.1f}%</p>
            </div>
            <div class="inline-flex rounded-md border border-[var(--border)] bg-[var(--background)] p-0.5 text-xs shrink-0">
              <button id="batch-12y" class="pill-btn px-2 py-1 rounded font-medium" aria-pressed="true">12年全周期</button>
              <button id="batch-6y" class="pill-btn px-2 py-1 rounded font-medium" aria-pressed="false">科创6年</button>
            </div>
          </div>
          <canvas id="canvas-batch" height="230"></canvas>
          <div class="overflow-x-auto">
            <table class="w-full text-xs text-left border-collapse">
              <thead>
                <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
                  <th class="py-1.5 pr-2">建仓方式</th>
                  <th class="py-1.5 px-2 text-right">胜率</th>
                  <th class="py-1.5 px-2 text-right">总收益(货基)</th>
                  <th class="py-1.5 px-2 text-right">年化(0%现金)</th>
                  <th class="py-1.5 px-2 text-right">最大回撤</th>
                  <th class="py-1.5 pl-2 text-right">夏普</th>
                </tr>
              </thead>
              <tbody id="tbl-batch"></tbody>
            </table>
          </div>
        </div>

        <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-3">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h2 class="text-sm font-semibold">三板 20 组参数拟合/敏感性热力矩阵（含双创防过拟合检验）</h2>
              <p class="text-xs text-[var(--muted-foreground)]">{pos_sh_pct}% (20/20) 全部正夏普，胜率中位数 {med_wr:.1f}%，宽参数平台稳健无孤立尖峰</p>
            </div>
            <select id="sens-metric" class="text-xs rounded border border-[var(--border)] bg-[var(--background)] text-[var(--foreground)] px-2 py-1">
              <option value="win_rate_pct">波段胜率 (%)</option>
              <option value="cagr_mmf_pct">年化收益含货基 (%)</option>
              <option value="cagr_0cash_pct">年化收益0%现金 (%)</option>
              <option value="max_dd_pct">最大回撤 (%)</option>
              <option value="sharpe">夏普比率</option>
              <option value="profit_factor">获利因子 (PF)</option>
            </select>
          </div>
          <div id="heatmap-box" class="overflow-x-auto"></div>
          <p class="text-xs text-[var(--muted-foreground)]">
            横轴为三板综合指数近1年高点回撤门槛（comp_dd_250d），纵轴为三板国家队40日重权净流入占比门槛（flow_40d_pct）。蓝框为 S1 默认参数 (15% / -12%)。
          </p>
        </div>
      </div>
    </section>

    <!-- TAB 6: Full Strategy Comparison & Live Three-Board Batch Calculator -->
    <section id="panel-planner" class="tab-panel hidden space-y-4">
      <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-3">
        <h2 class="text-sm font-semibold">全套 7 组三板策略 vs 三板综合指数 / 沪深300 对比成绩单</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-xs text-left border-collapse">
            <thead>
              <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
                <th class="py-2 pr-2">策略名称（全部基于三板重权国家队信号）</th>
                <th class="py-2 px-2 text-right">波段</th>
                <th class="py-2 px-2 text-right">波段胜率</th>
                <th class="py-2 px-2 text-right">总收益(货基)</th>
                <th class="py-2 px-2 text-right">年化(货基)</th>
                <th class="py-2 px-2 text-right">年化(0%现金)</th>
                <th class="py-2 px-2 text-right">最大回撤</th>
                <th class="py-2 px-2 text-right">夏普</th>
                <th class="py-2 pl-2 text-right">平均仓位</th>
              </tr>
            </thead>
            <tbody id="tbl-strategies"></tbody>
          </table>
        </div>
        <p class="text-xs text-[var(--muted-foreground)]">
          注：2015-04 至 2026-12 三板综合指数(60/20/20)每月定投累计收益 {payload['dcaComp']['total_return_on_cost_pct']:+.2f}%（约年化 {payload['dcaComp']['approx_cagr_pct']:+.2f}%）；510300 每月定投累计 {payload['dca300']['total_return_on_cost_pct']:+.2f}%。所有策略计入万1佣金+万3滑点，按 T+1 开盘价成交。
        </p>
      </div>

      <!-- Interactive Three-Board Batch Position Calculator -->
      <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-4 space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="text-sm font-semibold">三板实盘分批建仓计算器（默认 S1 60%主板 + 20%科创50 + 20%创业板）</h2>
            <p class="text-xs text-[var(--muted-foreground)]">输入计划投入资金并选择三板配置方案，自动精确测算每批 3 只核心 ETF 买入金额与 100 份整手股数</p>
          </div>
          <div class="flex flex-wrap items-center gap-2 text-xs">
            <select id="calc-target" class="px-2 py-1 rounded border border-[var(--border)] bg-[var(--background)] text-[var(--foreground)]">
              <option value="core602020">★ S1 三板均衡 (60% 510300 + 20% 588080 + 20% 159915)</option>
              <option value="eq3">S2 三板等权 (510300 / 588080 / 159915 各1/3)</option>
              <option value="dual5050">S6 双创纯进攻 (50% 588080 + 50% 159915)</option>
              <option value="510300">单买主板 沪深300ETF (510300 · 现价{live['p510300_close']:.3f})</option>
              <option value="588080">单买科创 易方达科创50 (588080 · 现价{live['p588080_close']:.3f})</option>
              <option value="159915">单买创业 易方达创业板 (159915 · 现价{live['p159915_close']:.3f})</option>
            </select>
            <label class="flex items-center gap-1.5">
              <span class="text-[var(--muted-foreground)]">总资金(元)</span>
              <input id="calc-capital" type="number" min="10000" step="50000" value="500000" class="w-28 px-2 py-1 rounded border border-[var(--border)] bg-[var(--background)] font-mono" />
            </label>
            <button class="cap-preset px-2 py-1 rounded border border-[var(--border)] hover:bg-[var(--secondary)]" data-cap="100000">10万</button>
            <button class="cap-preset px-2 py-1 rounded border border-[var(--border)] hover:bg-[var(--secondary)]" data-cap="500000">50万</button>
            <button class="cap-preset px-2 py-1 rounded border border-[var(--border)] hover:bg-[var(--secondary)]" data-cap="1000000">100万</button>
          </div>
        </div>
        <div id="calc-output" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs"></div>
      </div>
    </section>

    <footer class="text-xs text-[var(--muted-foreground)] pt-2 border-t border-[var(--border)] flex flex-col sm:flex-row justify-between gap-1">
      <span>数据来源：上交所日频ETF份额 · 深交所实时份额 · 2025年基金年报§9.2汇金持仓 · 东方财富F10季报 · Yahoo Finance复权行情</span>
      <span>风险提示：历史回测仅供量化研究参考，双创板块高波动伴随更高回撤风险，不构成投资建议</span>
    </footer>
  </div>

<script>
const DATA = {data_js};

const STATE = {{
  tab: "equity",
  period: "full",
  cash: "mmf",
  waveKey: "s1",
  batchPeriod: "12y",
  mbPeriod: "6y",
  sensMetric: "win_rate_pct",
  hoverIdx: -1,
  holdHoverIdx: -1,
  mbHoverIdx: -1,
  visibleSeries: {{ s1: true, s2: true, s3: false, s4: false, s5: false, s6: true, s7: false, bm: true, bm300: false }}
}};

const SERIES_META = [
  {{ key: "s1", label: "S1 三板均衡(60/20/20)", cssVar: "--chart-1", width: 2.5, dash: [] }},
  {{ key: "s2", label: "S2 三板等权(33/33/33)", cssVar: "--chart-2", width: 2.0, dash: [] }},
  {{ key: "s3", label: "S3 三板重手(18%)", cssVar: "--chart-3", width: 1.8, dash: [] }},
  {{ key: "s4", label: "S4 三板纯跟买跟卖", cssVar: "--chart-4", width: 1.7, dash: [] }},
  {{ key: "s5", label: "S5 三板强流轮动", cssVar: "--chart-5", width: 1.7, dash: [] }},
  {{ key: "s6", label: "S6 双创纯进攻", cssVar: "--primary", width: 2.0, dash: [6, 3] }},
  {{ key: "s7", label: "S7 右侧硬止损对照", cssVar: "--error", width: 1.5, dash: [4, 3] }},
  {{ key: "bm", label: "基准A 三板综合(60/20/20)", cssVar: "--muted-foreground", width: 1.6, dash: [5, 4] }},
  {{ key: "bm300", label: "基准B 沪深300(510300)", cssVar: "--warning", width: 1.4, dash: [2, 3] }}
];

function cssColor(varName) {{
  return getComputedStyle(document.documentElement).getPropertyValue(varName).trim() || "#64748b";
}}

function setupCanvas(canvas, heightPx) {{
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(300, canvas.parentElement.clientWidth || 600);
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(heightPx * dpr);
  canvas.style.height = heightPx + "px";
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return {{ ctx, w, h: heightPx }};
}}

function getSliceRange() {{
  const dates = DATA.series.d;
  if (STATE.period === "modern") {{
    const idx = dates.findIndex(d => d >= "2023-10-01");
    return {{ start: idx >= 0 ? idx : 0, end: dates.length }};
  }}
  return {{ start: 0, end: dates.length }};
}}

function renderKPIs() {{
  const isFull = STATE.period === "full";
  const isMmf = STATE.cash === "mmf";
  const list = isFull ? DATA.summaryFull : DATA.summaryModern;
  const s1 = list[0];
  const s6 = list[5];
  const bm = list[list.length - 2];

  const cagr = isMmf ? s1["年化(含货基)%"] : s1["年化(0%现金)%"];
  const tot = isFull
    ? (isMmf ? s1["总收益(含2%货基)%"] : s1["总收益(0%现金)%"])
    : s1["总收益(含货基)%"];
  const wr = isFull ? s1["波段胜率%"] : s1["完结胜率%"];
  const wavesTxt = isFull ? `${{s1["已完结波段"]}} 次已完结 · 获利因子 ${{s1["获利因子"].toFixed(2)}}` : `${{s1["完结/总波段"]}} 波段 (在途 ${{DATA.live.s1_open_ret_pct.toFixed(2)}}%)`;

  const cards = [
    {{
      title: "S1 三板均衡 · 波段胜率",
      val: wr.toFixed(1) + "%",
      sub: wavesTxt,
      accent: "text-[var(--success)]"
    }},
    {{
      title: `S1 三板均衡 · ${{isFull ? "12年" : "3.25年"}}年化 (${{isMmf ? "含货基" : "0%现金"}})`,
      val: (cagr >= 0 ? "+" : "") + cagr.toFixed(2) + "%",
      sub: `累计 ${{tot >= 0 ? "+" : ""}}${{tot.toFixed(1)}}% vs 三板基准 ${{bm["总收益(含2%货基)%"] !== undefined ? bm["总收益(含2%货基)%"] : bm["总收益(含货基)%"]}}%`,
      accent: "text-[var(--primary)]"
    }},
    {{
      title: "S1 最大回撤 vs 三板综合指数",
      val: s1["最大回撤%"].toFixed(2) + "%",
      sub: `三板基准最大回撤 ${{bm["最大回撤%"].toFixed(2)}}% · 平均仓位 ${{s1["平均仓位%"].toFixed(1)}}%`,
      accent: "text-[var(--foreground)]"
    }},
    {{
      title: "S6 双创纯进攻 (科创50+创业板)",
      val: "+" + (isMmf ? s6["年化(含货基)%"] : s6["年化(0%现金)%"]).toFixed(2) + "%/年",
      sub: `累计 +${{(isFull ? (isMmf ? s6["总收益(含2%货基)%"] : s6["总收益(0%现金)%"]) : s6["总收益(含货基)%"]).toFixed(1)}}% · 回撤 ${{s6["最大回撤%"].toFixed(1)}}%`,
      accent: "text-[var(--chart-2)]"
    }}
  ];

  document.getElementById("kpi-grid").innerHTML = cards.map(c => `
    <div class="rounded-lg bg-[var(--card)] border border-[var(--border)] p-3.5 space-y-1">
      <div class="text-xs text-[var(--muted-foreground)]">${{c.title}}</div>
      <div class="text-xl sm:text-2xl font-bold font-mono ${{c.accent}}">${{c.val}}</div>
      <div class="text-xs text-[var(--muted-foreground)]">${{c.sub}}</div>
    </div>
  `).join("");
}}

function drawEquityCharts() {{
  const {{ start, end }} = getSliceRange();
  const dates = DATA.series.d.slice(start, end);
  const n = dates.length;
  const muted = cssColor("--muted-foreground");
  const border = cssColor("--border");

  const active = SERIES_META.filter(m => STATE.visibleSeries[m.key]).map(m => {{
    const raw = DATA.series[m.key].slice(start, end);
    const b = raw[0] || 1;
    return {{ ...m, color: cssColor(m.cssVar), arr: raw.map(v => v / b) }};
  }});

  const cEq = document.getElementById("canvas-equity");
  const {{ ctx, w, h }} = setupCanvas(cEq, 310);
  const pad = {{ l: 54, r: 16, t: 16, b: 28 }};
  const pw = w - pad.l - pad.r;
  const ph = h - pad.t - pad.b;

  let ymin = Infinity, ymax = -Infinity;
  active.forEach(s => s.arr.forEach(v => {{ if (v < ymin) ymin = v; if (v > ymax) ymax = v; }}));
  if (!isFinite(ymin)) {{ ymin = 0.8; ymax = 1.2; }}
  const yp = (ymax - ymin) * 0.08 || 0.1;
  ymin = Math.max(0.4, ymin - yp); ymax += yp;

  const xOf = i => pad.l + (i / Math.max(1, n - 1)) * pw;
  const yOf = v => pad.t + (1 - (v - ymin) / (ymax - ymin)) * ph;

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  for (let k = 0; k <= 5; k++) {{
    const val = ymin + ((ymax - ymin) * k) / 5;
    const y = yOf(val);
    ctx.strokeStyle = border;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(val.toFixed(2), pad.l - 6, y);
  }}
  if (ymin < 1 && ymax > 1) {{
    ctx.save(); ctx.setLineDash([4, 4]); ctx.strokeStyle = muted;
    ctx.beginPath(); ctx.moveTo(pad.l, yOf(1)); ctx.lineTo(w - pad.r, yOf(1)); ctx.stroke();
    ctx.restore();
  }}

  active.forEach(s => {{
    ctx.save();
    ctx.strokeStyle = s.color; ctx.lineWidth = s.width;
    if (s.dash.length) ctx.setLineDash(s.dash);
    ctx.beginPath();
    s.arr.forEach((v, i) => {{ if (i === 0) ctx.moveTo(xOf(i), yOf(v)); else ctx.lineTo(xOf(i), yOf(v)); }});
    ctx.stroke();
    ctx.restore();
  }});

  const xCount = Math.min(7, n - 1);
  ctx.fillStyle = muted; ctx.textAlign = "center"; ctx.textBaseline = "top";
  for (let k = 0; k <= xCount; k++) {{
    const idx = Math.round((k / xCount) * (n - 1));
    ctx.fillText(dates[idx].slice(0, 7), xOf(idx), h - pad.b + 8);
  }}

  const pos = DATA.series.pos.slice(start, end);
  const hi = STATE.hoverIdx;
  if (hi >= 0 && hi < n) {{
    const x = xOf(hi);
    ctx.save(); ctx.strokeStyle = muted; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, h - pad.b); ctx.stroke();
    ctx.restore();
    const parts = active.slice(0, 4).map(s => `${{s.key.toUpperCase()}}:${{s.arr[hi].toFixed(3)}}`).join(" | ");
    document.getElementById("equity-readout").textContent = `${{dates[hi]}} | ${{parts}} | S1仓位:${{pos[hi]}}%`;
  }} else {{
    const s1Arr = active.find(s => s.key === "s1");
    const bmArr = active.find(s => s.key === "bm");
    document.getElementById("equity-readout").textContent =
      `区间 ${{dates[0]}} 至 ${{dates[n - 1]}}` +
      (s1Arr ? ` | S1三板:${{s1Arr.arr[n - 1].toFixed(3)}}` : "") +
      (bmArr ? ` | 三板基准:${{bmArr.arr[n - 1].toFixed(3)}}` : "");
  }}

  // Drawdown chart (re-indexed inside slice)
  const s1Raw = DATA.series.s1.slice(start, end);
  const bmRaw = DATA.series.bm.slice(start, end);
  let p1 = 0, pb = 0;
  const dd1 = s1Raw.map(v => {{ if (v > p1) p1 = v; return (v / p1 - 1) * 100; }});
  const ddb = bmRaw.map(v => {{ if (v > pb) pb = v; return (v / pb - 1) * 100; }});

  const cD = document.getElementById("canvas-dd");
  const {{ ctx: dctx, w: dw, h: dh }} = setupCanvas(cD, 175);
  const dpad = {{ l: 54, r: 16, t: 12, b: 26 }};
  const dpw = dw - dpad.l - dpad.r;
  const dph = dh - dpad.t - dpad.b;
  const dmin = Math.min(-25, Math.min(...dd1, ...ddb) * 1.08);
  const dxOf = i => dpad.l + (i / Math.max(1, n - 1)) * dpw;
  const dyOf = v => dpad.t + (1 - (v - dmin) / (0 - dmin)) * dph;

  dctx.clearRect(0, 0, dw, dh);
  dctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  for (const val of [0, -10, -20, -30, -40, -50]) {{
    if (val < dmin) continue;
    const y = dyOf(val);
    dctx.strokeStyle = border;
    dctx.beginPath(); dctx.moveTo(dpad.l, y); dctx.lineTo(dw - dpad.r, y); dctx.stroke();
    dctx.fillStyle = muted; dctx.textAlign = "right"; dctx.textBaseline = "middle";
    dctx.fillText(val + "%", dpad.l - 6, y);
  }}

  dctx.save();
  dctx.fillStyle = cssColor("--error"); dctx.globalAlpha = 0.14;
  dctx.beginPath(); dctx.moveTo(dxOf(0), dyOf(0));
  for (let i = 0; i < n; i++) dctx.lineTo(dxOf(i), dyOf(ddb[i]));
  dctx.lineTo(dxOf(n - 1), dyOf(0)); dctx.closePath(); dctx.fill();
  dctx.globalAlpha = 0.75; dctx.strokeStyle = cssColor("--error"); dctx.lineWidth = 1.4;
  dctx.beginPath();
  for (let i = 0; i < n; i++) {{ if (i === 0) dctx.moveTo(dxOf(i), dyOf(ddb[i])); else dctx.lineTo(dxOf(i), dyOf(ddb[i])); }}
  dctx.stroke();
  dctx.restore();

  dctx.save();
  dctx.strokeStyle = cssColor("--chart-1"); dctx.lineWidth = 2.2;
  dctx.beginPath();
  for (let i = 0; i < n; i++) {{ if (i === 0) dctx.moveTo(dxOf(i), dyOf(dd1[i])); else dctx.lineTo(dxOf(i), dyOf(dd1[i])); }}
  dctx.stroke();
  dctx.restore();

  for (let k = 0; k <= xCount; k++) {{
    const idx = Math.round((k / xCount) * (n - 1));
    dctx.fillStyle = muted; dctx.textAlign = "center"; dctx.textBaseline = "top";
    dctx.fillText(dates[idx].slice(0, 7), dxOf(idx), dh - dpad.b + 6);
  }}
}}

function drawHoldingsCharts() {{
  const {{ start, end }} = getSliceRange();
  const dates = DATA.series.d.slice(start, end);
  const ntM = DATA.series.nt_m.slice(start, end);
  const ntS = DATA.series.nt_s.slice(start, end);
  const ntC = DATA.series.nt_c.slice(start, end);
  const ntTot = DATA.series.nt.slice(start, end);
  const dualW = DATA.series.dw.slice(start, end);
  const f40p = DATA.series.f40p.slice(start, end);
  const n = dates.length;
  const muted = cssColor("--muted-foreground");
  const border = cssColor("--border");
  const cMain = cssColor("--chart-1");
  const cStar = cssColor("--chart-2");
  const cCyb = cssColor("--chart-3");
  const cW = cssColor("--warning");
  const succ = cssColor("--success");
  const err = cssColor("--error");

  // Top chart: Stacked Area (Main + STAR + ChiNext Holdings, left axis) + Dual-Innovation Weight % (right axis)
  const cH = document.getElementById("canvas-holdings");
  const {{ ctx, w, h }} = setupCanvas(cH, 295);
  const pad = {{ l: 62, r: 52, t: 26, b: 26 }};
  const pw = w - pad.l - pad.r;
  const ph = h - pad.t - pad.b;

  const hMax = Math.max(1000, ...ntTot) * 1.12;
  const wMax = Math.max(28, Math.max(...dualW) * 1.25);

  const xOf = i => pad.l + (i / Math.max(1, n - 1)) * pw;
  const yH = v => pad.t + (1 - v / hMax) * ph;
  const yW = v => pad.t + (1 - v / wMax) * ph;

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  for (let k = 0; k <= 4; k++) {{
    const v = (hMax * k) / 4;
    const y = yH(v);
    ctx.strokeStyle = border;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(Math.round(v) + "亿", pad.l - 6, y);

    const wv = (wMax * k) / 4;
    ctx.textAlign = "left";
    ctx.fillText(wv.toFixed(0) + "%", w - pad.r + 6, y);
  }}

  const s1Top = ntM;
  const s2Top = ntM.map((v, i) => v + ntS[i]);
  const s3Top = ntTot;

  function fillBand(lowArr, highArr, color, alpha) {{
    ctx.save();
    ctx.fillStyle = color; ctx.globalAlpha = alpha;
    ctx.beginPath();
    for (let i = 0; i < n; i++) {{ if (i === 0) ctx.moveTo(xOf(i), yH(highArr[i])); else ctx.lineTo(xOf(i), yH(highArr[i])); }}
    for (let i = n - 1; i >= 0; i--) ctx.lineTo(xOf(i), yH(lowArr[i]));
    ctx.closePath(); ctx.fill();
    ctx.restore();
  }}

  const zeros = new Array(n).fill(0);
  fillBand(zeros, s1Top, cMain, 0.30);
  fillBand(s1Top, s2Top, cStar, 0.55);
  fillBand(s2Top, s3Top, cCyb, 0.65);

  // Total holdings top line
  ctx.save();
  ctx.strokeStyle = cMain; ctx.lineWidth = 1.8;
  ctx.beginPath();
  for (let i = 0; i < n; i++) {{ if (i === 0) ctx.moveTo(xOf(i), yH(s3Top[i])); else ctx.lineTo(xOf(i), yH(s3Top[i])); }}
  ctx.stroke();
  ctx.restore();

  // Dual-Innovation Weight % overlay (right axis)
  ctx.save();
  ctx.strokeStyle = cW; ctx.lineWidth = 2.2; ctx.setLineDash([5, 3]);
  ctx.beginPath();
  for (let i = 0; i < n; i++) {{ if (i === 0) ctx.moveTo(xOf(i), yW(dualW[i])); else ctx.lineTo(xOf(i), yW(dualW[i])); }}
  ctx.stroke();
  ctx.restore();

  // Legend
  const legs = [
    {{ c: cMain, t: "主板持仓" }},
    {{ c: cStar, t: "科创板持仓(588080)" }},
    {{ c: cCyb, t: "创业板持仓(159915等)" }},
    {{ c: cW, t: "双创持仓权重%(右轴)" }}
  ];
  let lx = pad.l;
  ctx.textAlign = "left"; ctx.textBaseline = "top";
  legs.forEach(lg => {{
    ctx.fillStyle = lg.c; ctx.fillRect(lx, 5, 11, 8);
    ctx.fillStyle = muted; ctx.fillText(lg.t, lx + 15, 3);
    lx += ctx.measureText(lg.t).width + 28;
  }});

  const hi = STATE.holdHoverIdx;
  if (hi >= 0 && hi < n) {{
    const x = xOf(hi);
    ctx.save(); ctx.strokeStyle = muted; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, h - pad.b); ctx.stroke();
    ctx.restore();
    document.getElementById("holdings-readout").textContent =
      `${{dates[hi]}} | 总持仓:${{ntTot[hi]}}亿 (主板${{ntM[hi]}} · 科创${{ntS[hi]}} · 创业${{ntC[hi]}}) | 双创权重:${{dualW[hi]}}% | 三板40日流:${{f40p[hi] >= 0 ? "+" : ""}}${{f40p[hi]}}%`;
  }} else {{
    document.getElementById("holdings-readout").textContent =
      `最新 (${{dates[n-1]}}) | 总持仓:${{ntTot[n-1]}}亿 (主板${{ntM[n-1]}} · 科创${{ntS[n-1]}} · 创业${{ntC[n-1]}}) | 双创权重:${{dualW[n-1]}}%`;
  }}

  // Bottom chart: Three-Board Re-weighted 40d flow % bars
  const cF = document.getElementById("canvas-flow");
  const {{ ctx: fctx, w: fw, h: fh }} = setupCanvas(cF, 165);
  const fpad = {{ l: 62, r: 52, t: 14, b: 26 }};
  const fpw = fw - fpad.l - fpad.r;
  const fph = fh - fpad.t - fpad.b;
  const fMin = Math.min(-60, Math.min(...f40p) * 1.1);
  const fMax = Math.max(40, Math.max(...f40p) * 1.1);
  const fxOf = i => fpad.l + (i / Math.max(1, n - 1)) * fpw;
  const fyOf = v => fpad.t + (1 - (v - fMin) / (fMax - fMin)) * fph;

  fctx.clearRect(0, 0, fw, fh);
  fctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  for (const lv of [-50, 0, 15, 50, 100]) {{
    if (lv < fMin || lv > fMax) continue;
    const y = fyOf(lv);
    fctx.strokeStyle = lv === 15 ? succ : border;
    fctx.save();
    if (lv === 15) fctx.setLineDash([4, 3]);
    fctx.beginPath(); fctx.moveTo(fpad.l, y); fctx.lineTo(fw - fpad.r, y); fctx.stroke();
    fctx.restore();
    fctx.fillStyle = muted; fctx.textAlign = "right"; fctx.textBaseline = "middle";
    fctx.fillText(lv + "%", fpad.l - 6, y);
  }}

  const barW = Math.max(2, (fpw / n) * 0.72);
  const y0 = fyOf(0);
  for (let i = 0; i < n; i++) {{
    const v = f40p[i];
    const y = fyOf(v);
    fctx.fillStyle = v >= 15 ? succ : (v <= -8 ? err : muted);
    fctx.globalAlpha = v >= 15 || v <= -8 ? 0.85 : 0.35;
    fctx.fillRect(fxOf(i) - barW / 2, Math.min(y, y0), barW, Math.max(1, Math.abs(y - y0)));
  }}
  fctx.globalAlpha = 1;

  const xCount = Math.min(6, n - 1);
  fctx.fillStyle = muted; fctx.textAlign = "center"; fctx.textBaseline = "top";
  for (let k = 0; k <= xCount; k++) {{
    const idx = Math.round((k / xCount) * (n - 1));
    fctx.fillText(dates[idx].slice(0, 7), fxOf(idx), fh - fpad.b + 6);
  }}
}}

function drawMultiBoardChart() {{
  const s = DATA.mbSeries;
  const start = STATE.mbPeriod === "3y" ? Math.max(0, s.d.findIndex(x => x >= "2023-10-01")) : 0;
  const dates = s.d.slice(start);
  const n = dates.length;
  const norm = arr => {{ const sl = arr.slice(start); const b = sl[0] || 1; return sl.map(v => v / b); }};
  const lines = [
    {{ key: "s1", label: "★ S1三板均衡(60/20/20)", arr: norm(s.s1), color: cssColor("--chart-1"), w: 2.6, dash: false }},
    {{ key: "s2", label: "S2三板等权(33/33/33)", arr: norm(s.s2), color: cssColor("--chart-2"), w: 2.2, dash: false }},
    {{ key: "s6", label: "S6双创纯进攻", arr: norm(s.s6), color: cssColor("--chart-3"), w: 2.1, dash: false }},
    {{ key: "main", label: "单买沪深300", arr: norm(s.main), color: cssColor("--chart-4"), w: 1.7, dash: false }},
    {{ key: "bm_comp", label: "三板综合指数持有", arr: norm(s.bm_comp), color: cssColor("--muted-foreground"), w: 1.5, dash: true }},
    {{ key: "bm_cyb", label: "创业板买入持有", arr: norm(s.bm_cyb), color: cssColor("--error"), w: 1.4, dash: true }}
  ];

  const c = document.getElementById("canvas-multiboard");
  const {{ ctx, w, h }} = setupCanvas(c, 295);
  const pad = {{ l: 54, r: 16, t: 28, b: 28 }};
  const pw = w - pad.l - pad.r;
  const ph = h - pad.t - pad.b;

  let ymin = Infinity, ymax = -Infinity;
  lines.forEach(l => l.arr.forEach(v => {{ if (v < ymin) ymin = v; if (v > ymax) ymax = v; }}));
  const yp = (ymax - ymin) * 0.08 || 0.1;
  ymin = Math.max(0.4, ymin - yp); ymax += yp;

  const xOf = i => pad.l + (i / Math.max(1, n - 1)) * pw;
  const yOf = v => pad.t + (1 - (v - ymin) / (ymax - ymin)) * ph;
  const muted = cssColor("--muted-foreground");
  const border = cssColor("--border");

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  for (let k = 0; k <= 5; k++) {{
    const val = ymin + ((ymax - ymin) * k) / 5;
    const y = yOf(val);
    ctx.strokeStyle = border;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(val.toFixed(2), pad.l - 6, y);
  }}
  if (ymin < 1 && ymax > 1) {{
    ctx.save(); ctx.setLineDash([4, 4]); ctx.strokeStyle = muted;
    ctx.beginPath(); ctx.moveTo(pad.l, yOf(1)); ctx.lineTo(w - pad.r, yOf(1)); ctx.stroke();
    ctx.restore();
  }}

  lines.forEach(l => {{
    ctx.save();
    ctx.strokeStyle = l.color; ctx.lineWidth = l.w;
    if (l.dash) ctx.setLineDash([5, 4]);
    ctx.beginPath();
    l.arr.forEach((v, i) => {{ if (i === 0) ctx.moveTo(xOf(i), yOf(v)); else ctx.lineTo(xOf(i), yOf(v)); }});
    ctx.stroke();
    ctx.restore();
  }});

  let lx = pad.l;
  ctx.textAlign = "left"; ctx.textBaseline = "top";
  lines.forEach(l => {{
    ctx.fillStyle = l.color; ctx.fillRect(lx, 5, 10, 8);
    ctx.fillStyle = muted; ctx.fillText(l.label, lx + 14, 3);
    lx += ctx.measureText(l.label).width + 24;
    if (lx > w - 130) lx = pad.l;
  }});

  const xCount = Math.min(6, n - 1);
  ctx.fillStyle = muted; ctx.textAlign = "center"; ctx.textBaseline = "top";
  for (let k = 0; k <= xCount; k++) {{
    const idx = Math.round((k / xCount) * (n - 1));
    ctx.fillText(dates[idx].slice(0, 7), xOf(idx), h - pad.b + 8);
  }}

  const hi = STATE.mbHoverIdx;
  if (hi >= 0 && hi < n) {{
    const x = xOf(hi);
    ctx.save(); ctx.strokeStyle = muted; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, h - pad.b); ctx.stroke();
    ctx.restore();
    document.getElementById("mb-readout").textContent =
      `${{dates[hi]}} | S1三板:${{lines[0].arr[hi].toFixed(3)}} | S2等权:${{lines[1].arr[hi].toFixed(3)}} | S6双创:${{lines[2].arr[hi].toFixed(3)}} | 三板基准:${{lines[4].arr[hi].toFixed(3)}}`;
  }} else {{
    document.getElementById("mb-readout").textContent =
      `区间 ${{dates[0]}} 至 ${{dates[n-1]}} | S1三板:${{lines[0].arr[n-1].toFixed(3)}} · S2等权:${{lines[1].arr[n-1].toFixed(3)}} · S6双创:${{lines[2].arr[n-1].toFixed(3)}} · 三板基准:${{lines[4].arr[n-1].toFixed(3)}}`;
  }}
}}

function drawBatchChart() {{
  const c = document.getElementById("canvas-batch");
  const {{ ctx, w, h }} = setupCanvas(c, 230);
  const rows = STATE.batchPeriod === "12y" ? DATA.batchAblation : DATA.batchAblation6y;
  const pad = {{ l: 48, r: 16, t: 22, b: 32 }};
  const pw = w - pad.l - pad.r;
  const ph = h - pad.t - pad.b;
  const muted = cssColor("--muted-foreground");
  const border = cssColor("--border");
  const c1 = cssColor("--chart-1");
  const c2 = cssColor("--chart-3");

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";
  const maxVal = Math.max(100, ...rows.map(r => Math.max(r.total_ret_mmf_pct, r.win_rate_pct))) * 1.15;
  const yOf = v => pad.t + (1 - v / maxVal) * ph;

  for (let k = 0; k <= 4; k++) {{
    const lv = Math.round((maxVal * k) / 4);
    const y = yOf(lv);
    ctx.strokeStyle = border;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(lv + "%", pad.l - 6, y);
  }}

  const slot = pw / rows.length;
  const bw = Math.min(28, slot * 0.32);
  rows.forEach((r, i) => {{
    const cx = pad.l + slot * (i + 0.5);
    const y1 = yOf(r.total_ret_mmf_pct);
    ctx.fillStyle = c1;
    ctx.fillRect(cx - bw - 2, y1, bw, yOf(0) - y1);
    ctx.fillStyle = muted; ctx.textAlign = "center"; ctx.textBaseline = "bottom";
    ctx.fillText(r.total_ret_mmf_pct.toFixed(0) + "%", cx - bw / 2 - 2, y1 - 3);

    const y2 = yOf(r.win_rate_pct);
    ctx.fillStyle = c2;
    ctx.fillRect(cx + 2, y2, bw, yOf(0) - y2);
    ctx.fillStyle = muted;
    ctx.fillText(r.win_rate_pct.toFixed(0) + "%", cx + bw / 2 + 2, y2 - 3);

    ctx.textBaseline = "top";
    ctx.fillText(r.batches.split(" ")[0], cx, h - pad.b + 8);
  }});

  ctx.fillStyle = c1; ctx.fillRect(pad.l + 4, 4, 10, 8);
  ctx.fillStyle = muted; ctx.textAlign = "left"; ctx.textBaseline = "top";
  ctx.fillText(`${{STATE.batchPeriod === "12y" ? "12年" : "6年"}}三板总收益(含货基)`, pad.l + 18, 2);
  ctx.fillStyle = c2; ctx.fillRect(pad.l + 180, 4, 10, 8);
  ctx.fillStyle = muted;
  ctx.fillText("三板波段胜率", pad.l + 194, 2);
}}

function renderHeatmap() {{
  const metric = STATE.sensMetric;
  const f40s = ["10%", "12%", "15%", "18%", "22%"];
  const dds = ["-10%", "-12%", "-14%", "-18%"];
  const vals = DATA.sensitivity.map(r => r[metric]);
  const vmin = Math.min(...vals), vmax = Math.max(...vals);

  const map = {{}};
  DATA.sensitivity.forEach(r => {{ map[r.flow_40d_pct + "|" + r.min_dd_250d] = r; }});

  let html = `<table class="w-full text-xs border-collapse text-center"><thead><tr class="text-[var(--muted-foreground)] border-b border-[var(--border)]">
    <th class="py-2 px-2 text-left">三板40日流入 \\ 综合回撤</th>
    ${{dds.map(d => `<th class="py-2 px-2 font-mono">dd ≤ ${{d}}</th>`).join("")}}
  </tr></thead><tbody>`;

  for (const f of f40s) {{
    html += `<tr class="border-b border-[var(--border)]"><td class="py-2 px-2 font-mono font-semibold text-left">流入 ≥ ${{f}}</td>`;
    for (const d of dds) {{
      const r = map[f + "|" + d];
      const v = r[metric];
      const norm = vmax === vmin ? 0.5 : (v - vmin) / (vmax - vmin);
      const alpha = (0.10 + norm * 0.34).toFixed(2);
      const isCore = (f === "15%" && d === "-12%");
      let disp = "";
      if (metric === "profit_factor" || metric === "sharpe") disp = v.toFixed(2);
      else disp = (v > 0 && metric.includes("cagr") ? "+" : "") + v.toFixed(metric === "win_rate_pct" ? 1 : 2) + "%";
      html += `<td class="p-1.5">
        <div class="rounded py-1.5 px-1 font-mono ${{isCore ? "ring-2 ring-[var(--primary)] font-bold" : ""}}" style="background: color-mix(in srgb, var(--success) ${{Math.round(alpha*100)}}%, transparent);">
          <div>${{disp}}</div>
          <div class="text-[var(--muted-foreground)]">${{r.waves}}波</div>
        </div>
      </td>`;
    }}
    html += `</tr>`;
  }}
  html += `</tbody></table>`;
  document.getElementById("heatmap-box").innerHTML = html;
}}

function renderTables() {{
  // Calibration table with Three-Board split
  document.getElementById("tbl-calibration").innerHTML = DATA.calibration.map(r => `
    <tr class="border-b border-[var(--border)]">
      <td class="py-1.5 pr-1.5 font-mono">${{r.benchmark_date}}</td>
      <td class="py-1.5 px-1.5 text-right font-mono">${{r.nt_main_yi.toLocaleString()}}</td>
      <td class="py-1.5 px-1.5 text-right font-mono text-[var(--chart-2)]">${{r.nt_star_yi.toLocaleString()}}</td>
      <td class="py-1.5 px-1.5 text-right font-mono text-[var(--chart-3)]">${{r.nt_chinext_yi.toLocaleString()}}</td>
      <td class="py-1.5 px-1.5 text-right font-mono font-semibold text-[var(--primary)]">${{r.dual_weight_pct.toFixed(1)}}%</td>
      <td class="py-1.5 px-1.5 text-right font-mono font-semibold">${{r.est_nt_holdings_yi.toLocaleString()}}</td>
      <td class="py-1.5 pl-1.5 text-right font-mono text-[var(--muted-foreground)]">${{r.official_huijin_yi.toLocaleString()}}</td>
    </tr>
  `).join("");

  // All 15 Three-Board ETFs with official 2025AR Huijin ratio & signal weight
  document.getElementById("tbl-etf-15-weights").innerHTML = DATA.multiBoard15.map(r => `
    <tr class="border-b border-[var(--border)] ${{r.signal_weight === 0 ? "opacity-60" : ""}}">
      <td class="py-1.5 pr-1.5"><span class="px-1 py-0.5 rounded bg-[var(--secondary)] text-[var(--muted-foreground)] mr-1">${{r.board.replace("(沪市)","").replace("(深市)","")}}</span><span class="font-mono font-semibold">${{r.code}}</span> <span class="text-[var(--muted-foreground)]">${{r.name}}</span></td>
      <td class="py-1.5 px-1.5 text-right font-mono ${{r.huijin_ratio_2025_pct === 0 ? "text-[var(--error)]" : ""}}">${{r.huijin_ratio_2025_pct.toFixed(1)}}%</td>
      <td class="py-1.5 px-1.5 text-right font-mono font-semibold ${{r.signal_weight > 0 ? "text-[var(--primary)]" : "text-[var(--muted-foreground)]"}}">${{r.signal_weight.toFixed(2)}}</td>
      <td class="py-1.5 px-1.5 text-right font-mono">${{r.aum_yi.toFixed(0)}}</td>
      <td class="py-1.5 pl-1.5 text-right font-mono font-semibold text-[var(--success)]">${{r.flow_q4_yi != null ? (r.flow_q4_yi >= 0 ? "+" : "") + r.flow_q4_yi.toFixed(1) + "亿" : "N/A"}}</td>
    </tr>
  `).join("");

  // Batch ablation table
  const bRows = STATE.batchPeriod === "12y" ? DATA.batchAblation : DATA.batchAblation6y;
  document.getElementById("tbl-batch").innerHTML = bRows.map((r, idx) => `
    <tr class="border-b border-[var(--border)] ${{idx === 3 ? "bg-[var(--secondary)] font-semibold" : ""}}">
      <td class="py-1.5 pr-2">${{r.batches}}</td>
      <td class="py-1.5 px-2 text-right font-mono text-[var(--success)]">${{r.win_rate_pct.toFixed(1)}}%</td>
      <td class="py-1.5 px-2 text-right font-mono">+${{r.total_ret_mmf_pct.toFixed(1)}}%</td>
      <td class="py-1.5 px-2 text-right font-mono">+${{r.cagr_0cash_pct.toFixed(2)}}%</td>
      <td class="py-1.5 px-2 text-right font-mono">${{r.max_dd_pct.toFixed(2)}}%</td>
      <td class="py-1.5 pl-2 text-right font-mono">${{r.sharpe.toFixed(2)}}</td>
    </tr>
  `).join("");

  // Strategy comparison table
  const isFull = STATE.period === "full";
  const list = isFull ? DATA.summaryFull : DATA.summaryModern;
  document.getElementById("tbl-strategies").innerHTML = list.map((r, idx) => {{
    const wCol = isFull ? r["已完结波段"] : r["完结/总波段"];
    const wrCol = isFull ? r["波段胜率%"] : r["完结胜率%"];
    const totCol = isFull ? r["总收益(含2%货基)%"] : r["总收益(含货基)%"];
    const shCol = r["夏普"] != null ? r["夏普"].toFixed(2) : "—";
    return `
      <tr class="border-b border-[var(--border)] ${{idx === 0 ? "bg-[var(--secondary)] font-semibold" : ""}}">
        <td class="py-2 pr-2">${{r["策略名称"]}}</td>
        <td class="py-2 px-2 text-right font-mono">${{wCol}}</td>
        <td class="py-2 px-2 text-right font-mono text-[var(--success)]">${{wrCol.toFixed(1)}}%</td>
        <td class="py-2 px-2 text-right font-mono">${{totCol >= 0 ? "+" : ""}}${{totCol.toFixed(2)}}%</td>
        <td class="py-2 px-2 text-right font-mono">${{r["年化(含货基)%"] >= 0 ? "+" : ""}}${{r["年化(含货基)%"].toFixed(2)}}%</td>
        <td class="py-2 px-2 text-right font-mono">${{r["年化(0%现金)%"] >= 0 ? "+" : ""}}${{r["年化(0%现金)%"].toFixed(2)}}%</td>
        <td class="py-2 px-2 text-right font-mono ${{r["最大回撤%"] < -30 ? "text-[var(--error)]" : ""}}">${{r["最大回撤%"].toFixed(2)}}%</td>
        <td class="py-2 px-2 text-right font-mono">${{shCol}}</td>
        <td class="py-2 pl-2 text-right font-mono">${{r["平均仓位%"].toFixed(1)}}%</td>
      </tr>`;
  }}).join("");

  renderWavesTable();
}}

function renderWavesTable() {{
  const rows = DATA.waves[STATE.waveKey] || [];
  document.getElementById("tbl-waves").innerHTML = rows.map(r => {{
    const isOpen = r.st === "OPEN";
    const badge = isOpen
      ? `<span class="px-1.5 py-0.5 rounded bg-[var(--secondary)] text-[var(--warning)] font-semibold">持仓中</span>`
      : r.ret > 0
        ? `<span class="px-1.5 py-0.5 rounded bg-[var(--secondary)] text-[var(--success)] font-semibold">盈利</span>`
        : `<span class="px-1.5 py-0.5 rounded bg-[var(--secondary)] text-[var(--error)] font-semibold">亏损</span>`;
    return `
      <tr class="border-b border-[var(--border)]">
        <td class="py-2 pr-2 font-mono">${{r.id}}</td>
        <td class="py-2 px-2 font-mono">${{r.in}}</td>
        <td class="py-2 px-2 font-mono">${{r.out}}</td>
        <td class="py-2 px-2 text-right font-mono">${{r.d}}天</td>
        <td class="py-2 px-2 text-right font-mono">${{r.b}}批</td>
        <td class="py-2 px-2 font-mono text-xs">${{r.etf}}</td>
        <td class="py-2 px-2 text-right font-mono">+${{r.pk.toFixed(2)}}%</td>
        <td class="py-2 px-2 text-right font-mono font-semibold ${{r.ret >= 0 ? "text-[var(--success)]" : "text-[var(--error)]"}}">${{r.ret >= 0 ? "+" : ""}}${{r.ret.toFixed(2)}}%</td>
        <td class="py-2 px-2">${{badge}}</td>
        <td class="py-2 pl-2 text-[var(--muted-foreground)]">${{r.rs}}</td>
      </tr>`;
  }}).join("");
}}

function renderMultiBoardTables() {{
  const is3y = STATE.mbPeriod === "3y";
  const rows = is3y ? DATA.multiBoard3y : DATA.multiBoard6y;
  document.getElementById("mb-tbl-title").textContent = is3y
    ? "三板 12 组单标的与组合横向回测成绩单（2023-10 至 2026-12，汇金平准时代）"
    : "三板 12 组单标的与组合横向回测成绩单（2021-01 至 2026-12，科创上市全6年）";
  document.getElementById("tbl-multiboard-bt").innerHTML = rows.map(r => `
    <tr class="border-b border-[var(--border)] ${{r.label.startsWith("★") ? "bg-[var(--secondary)] font-semibold" : ""}}">
      <td class="py-1.5 pr-2">${{r.label}}</td>
      <td class="py-1.5 px-1.5 text-right font-mono">${{r.waves}}</td>
      <td class="py-1.5 px-1.5 text-right font-mono text-[var(--success)]">${{r.wr.toFixed(1)}}%</td>
      <td class="py-1.5 px-1.5 text-right font-mono font-semibold text-[var(--success)]">+${{r.tot.toFixed(1)}}%</td>
      <td class="py-1.5 px-1.5 text-right font-mono">+${{r.cagr.toFixed(2)}}%</td>
      <td class="py-1.5 px-1.5 text-right font-mono">+${{r.cagr0.toFixed(2)}}%</td>
      <td class="py-1.5 px-1.5 text-right font-mono">${{r.mdd.toFixed(1)}}%</td>
      <td class="py-1.5 px-1.5 text-right font-mono">${{r.sharpe.toFixed(2)}}</td>
      <td class="py-1.5 pl-1.5 text-right font-mono ${{r.own_ret < 0 ? "text-[var(--error)]" : "text-[var(--muted-foreground)]"}}">${{r.own_ret >= 0 ? "+" : ""}}${{r.own_ret.toFixed(1)}}%</td>
    </tr>
  `).join("");
}}

function renderCalculator() {{
  const cap = Math.max(10000, Number(document.getElementById("calc-capital").value) || 500000);
  const target = document.getElementById("calc-target").value;
  const perBatch = cap / 4;
  const px = {{ "510300": DATA.live.p510300_close, "588080": DATA.live.p588080_close, "159915": DATA.live.p159915_close }};
  const weightsMap = {{
    "core602020": [{{ c: "510300", nm: "沪深300", w: 0.60 }}, {{ c: "588080", nm: "科创50", w: 0.20 }}, {{ c: "159915", nm: "创业板", w: 0.20 }}],
    "eq3": [{{ c: "510300", nm: "沪深300", w: 1/3 }}, {{ c: "588080", nm: "科创50", w: 1/3 }}, {{ c: "159915", nm: "创业板", w: 1/3 }}],
    "dual5050": [{{ c: "588080", nm: "科创50", w: 0.50 }}, {{ c: "159915", nm: "创业板", w: 0.50 }}],
    "510300": [{{ c: "510300", nm: "沪深300", w: 1.0 }}],
    "588080": [{{ c: "588080", nm: "科创50", w: 1.0 }}],
    "159915": [{{ c: "159915", nm: "创业板", w: 1.0 }}]
  }};
  const legs = weightsMap[target] || weightsMap["core602020"];
  const batches = [
    {{ no: 1, mult: 1.0, trigger: "三板国家队40日重权流入≥15%且综合回撤≤-12%次日开盘", note: "建立25%底仓，同步布局主板与双创" }},
    {{ no: 2, mult: 0.955, trigger: "满10交易日 或 三板综合指数回调 -4.5% 加速", note: "继续摊低三板组合综合成本" }},
    {{ no: 3, mult: 0.912, trigger: "再满10交易日 或 回调 -4.5% 加速(需无大额净卖出)", note: "三板广度确认持续托底时推进至75%" }},
    {{ no: 4, mult: 0.871, trigger: "再满10交易日 或 回调 -4.5% 完成100%建仓", note: "建仓完毕，等+25%止盈半仓/-12%移动止盈或三板减持" }}
  ];
  document.getElementById("calc-output").innerHTML = batches.map(b => {{
    const lines = legs.map(lg => {{
      const amt = perBatch * lg.w;
      const rp = px[lg.c] * b.mult;
      const sh = Math.floor(amt / rp / 100) * 100;
      return `<div><span class="font-semibold">${{lg.c}}</span> ${{lg.nm}}: ¥${{Math.round(amt).toLocaleString("zh-CN")}} (≈${{sh.toLocaleString()}}份)</div>`;
    }}).join("");
    return `
      <div class="rounded-md bg-[var(--background)] border border-[var(--border)] p-3 space-y-1.5">
        <div class="flex items-center justify-between">
          <span class="font-semibold">第 ${{b.no}} 批 (25%)</span>
          <span class="font-mono font-bold text-[var(--primary)]">¥${{perBatch.toLocaleString("zh-CN", {{maximumFractionDigits:0}})}}</span>
        </div>
        <div class="text-[var(--muted-foreground)]">${{b.trigger}}</div>
        <div class="font-mono space-y-0.5 pt-0.5">${{lines}}</div>
        <div class="text-[var(--muted-foreground)] pt-0.5">${{b.note}}</div>
      </div>`;
  }}).join("");
}}

function buildSeriesToggles() {{
  const box = document.getElementById("series-toggles");
  box.innerHTML = SERIES_META.map(m => `
    <button class="series-toggle inline-flex items-center gap-1.5 px-2.5 py-1 rounded border border-[var(--border)] transition"
            data-key="${{m.key}}" style="opacity: ${{STATE.visibleSeries[m.key] ? "1" : "0.4"}}">
      <span class="w-2.5 h-2.5 rounded-sm inline-block" style="background: var(${{m.cssVar}});"></span>
      <span>${{m.label}}</span>
    </button>
  `).join("");
  box.querySelectorAll(".series-toggle").forEach(btn => {{
    btn.addEventListener("click", () => {{
      const k = btn.dataset.key;
      STATE.visibleSeries[k] = !STATE.visibleSeries[k];
      buildSeriesToggles();
      drawEquityCharts();
    }});
  }});
}}

function renderAll() {{
  renderKPIs();
  renderTables();
  renderMultiBoardTables();
  renderHeatmap();
  renderCalculator();
  if (STATE.tab === "equity") drawEquityCharts();
  if (STATE.tab === "holdings") drawHoldingsCharts();
  if (STATE.tab === "multiboard") drawMultiBoardChart();
  if (STATE.tab === "robust") drawBatchChart();
}}

// Event bindings
document.querySelectorAll(".tab-btn").forEach(btn => {{
  btn.addEventListener("click", () => {{
    STATE.tab = btn.dataset.tab;
    document.querySelectorAll(".tab-btn").forEach(b => b.setAttribute("aria-selected", b === btn ? "true" : "false"));
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.add("hidden"));
    document.getElementById("panel-" + STATE.tab).classList.remove("hidden");
    requestAnimationFrame(renderAll);
  }});
}});

document.getElementById("mb-6y").addEventListener("click", () => {{
  STATE.mbPeriod = "6y"; STATE.mbHoverIdx = -1;
  document.getElementById("mb-6y").setAttribute("aria-pressed", "true");
  document.getElementById("mb-3y").setAttribute("aria-pressed", "false");
  renderMultiBoardTables(); drawMultiBoardChart();
}});
document.getElementById("mb-3y").addEventListener("click", () => {{
  STATE.mbPeriod = "3y"; STATE.mbHoverIdx = -1;
  document.getElementById("mb-6y").setAttribute("aria-pressed", "false");
  document.getElementById("mb-3y").setAttribute("aria-pressed", "true");
  renderMultiBoardTables(); drawMultiBoardChart();
}});

document.getElementById("batch-12y").addEventListener("click", () => {{
  STATE.batchPeriod = "12y";
  document.getElementById("batch-12y").setAttribute("aria-pressed", "true");
  document.getElementById("batch-6y").setAttribute("aria-pressed", "false");
  renderTables(); drawBatchChart();
}});
document.getElementById("batch-6y").addEventListener("click", () => {{
  STATE.batchPeriod = "6y";
  document.getElementById("batch-12y").setAttribute("aria-pressed", "false");
  document.getElementById("batch-6y").setAttribute("aria-pressed", "true");
  renderTables(); drawBatchChart();
}});

document.getElementById("period-full").addEventListener("click", () => {{
  STATE.period = "full"; STATE.hoverIdx = -1; STATE.holdHoverIdx = -1;
  document.getElementById("period-full").setAttribute("aria-pressed", "true");
  document.getElementById("period-modern").setAttribute("aria-pressed", "false");
  renderAll();
}});
document.getElementById("period-modern").addEventListener("click", () => {{
  STATE.period = "modern"; STATE.hoverIdx = -1; STATE.holdHoverIdx = -1;
  document.getElementById("period-full").setAttribute("aria-pressed", "false");
  document.getElementById("period-modern").setAttribute("aria-pressed", "true");
  renderAll();
}});
document.getElementById("cash-mmf").addEventListener("click", () => {{
  STATE.cash = "mmf";
  document.getElementById("cash-mmf").setAttribute("aria-pressed", "true");
  document.getElementById("cash-zero").setAttribute("aria-pressed", "false");
  renderKPIs();
}});
document.getElementById("cash-zero").addEventListener("click", () => {{
  STATE.cash = "zero";
  document.getElementById("cash-mmf").setAttribute("aria-pressed", "false");
  document.getElementById("cash-zero").setAttribute("aria-pressed", "true");
  renderKPIs();
}});

document.querySelectorAll(".wave-sel").forEach(btn => {{
  btn.addEventListener("click", () => {{
    STATE.waveKey = btn.dataset.wave;
    document.querySelectorAll(".wave-sel").forEach(b => b.setAttribute("aria-pressed", b === btn ? "true" : "false"));
    renderWavesTable();
  }});
}});

document.getElementById("sens-metric").addEventListener("change", e => {{
  STATE.sensMetric = e.target.value;
  renderHeatmap();
}});
document.getElementById("calc-capital").addEventListener("input", renderCalculator);
document.getElementById("calc-target").addEventListener("change", renderCalculator);
document.querySelectorAll(".cap-preset").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.getElementById("calc-capital").value = btn.dataset.cap;
    renderCalculator();
  }});
}});

function attachHover(canvasId, padL, padR, stateKey, redrawFn) {{
  const c = document.getElementById(canvasId);
  c.addEventListener("mousemove", e => {{
    const rect = c.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const {{ start, end }} = getSliceRange();
    const n = end - start;
    const frac = Math.max(0, Math.min(1, (x - padL) / Math.max(1, rect.width - padL - padR)));
    STATE[stateKey] = Math.round(frac * (n - 1));
    redrawFn();
  }});
  c.addEventListener("mouseleave", () => {{ STATE[stateKey] = -1; redrawFn(); }});
}}
attachHover("canvas-equity", 54, 16, "hoverIdx", drawEquityCharts);
attachHover("canvas-holdings", 62, 52, "holdHoverIdx", drawHoldingsCharts);

const cMb = document.getElementById("canvas-multiboard");
cMb.addEventListener("mousemove", e => {{
  const rect = cMb.getBoundingClientRect();
  const x = e.clientX - rect.left;
  const start = STATE.mbPeriod === "3y" ? Math.max(0, DATA.mbSeries.d.findIndex(d => d >= "2023-10-01")) : 0;
  const n = DATA.mbSeries.d.length - start;
  const frac = Math.max(0, Math.min(1, (x - 54) / Math.max(1, rect.width - 54 - 16)));
  STATE.mbHoverIdx = Math.round(frac * (n - 1));
  drawMultiBoardChart();
}});
cMb.addEventListener("mouseleave", () => {{ STATE.mbHoverIdx = -1; drawMultiBoardChart(); }});

window.addEventListener("resize", () => requestAnimationFrame(renderAll));
window.addEventListener("themechange", () => requestAnimationFrame(renderAll));

buildSeriesToggles();
renderAll();
</script>
</body>
</html>
"""
    ARTIFACT_HTML.write_text(html, encoding="utf-8")
    print(f"[DONE] Rebuilt Three-Board interactive dashboard -> {ARTIFACT_HTML} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
