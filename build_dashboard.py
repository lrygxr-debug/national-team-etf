"""Build the minimalist, interaction-first Three-Board National Team ETF web app.

Generates:
1. docs/index.html — Zero-CDN standalone web app for GitHub Pages & offline browsers (with light/dark toggle).
2. Artifact national_team_etf_dashboard.html — Synced Antigravity side-pane dashboard.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_JSON = BASE_DIR / "output" / "dashboard_data.json"
DOCS_HTML = BASE_DIR / "docs" / "index.html"
ARTIFACT_HTML = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
    "38dae35d-2e52-4b12-9989-6924830f3779/national_team_etf_dashboard.html"
)


def build_html(payload: dict, for_artifact: bool = False) -> str:
    data_js = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    live = payload["live"]

    # Standalone zero-CDN theme tokens vs Antigravity host-injected theme tokens
    if for_artifact:
        theme_tokens = """
    :root {
      --bg: var(--background);
      --surface: var(--card);
      --surface-2: var(--secondary);
      --ink: var(--foreground);
      --ink-2: var(--muted-foreground);
      --ink-3: var(--muted-foreground);
      --line: var(--border);
      --accent: var(--primary);
      --accent-fg: var(--primary-foreground);
      --pos: var(--success);
      --neg: var(--error);
      --warn: var(--warning);
      --c-main: var(--chart-1);
      --c-star: var(--chart-2);
      --c-cyb: var(--chart-3);
      --c-alt: var(--chart-4);
      --c-pink: var(--chart-5);
      --shadow-sm: 0 1px 2px rgba(0,0,0,.05);
      --shadow-float: 0 10px 28px rgba(0,0,0,.18);
      --glass: color-mix(in srgb, var(--card) 88%, transparent);
    }"""
        theme_btn_html = ""
    else:
        theme_tokens = """
    :root {
      --bg: #f6f7f9;
      --surface: #ffffff;
      --surface-2: #f1f3f6;
      --ink: #0f172a;
      --ink-2: #475569;
      --ink-3: #94a3b8;
      --line: rgba(15, 23, 42, 0.08);
      --accent: #2563eb;
      --accent-fg: #ffffff;
      --pos: #059669;
      --neg: #e11d48;
      --warn: #d97706;
      --c-main: #2563eb;
      --c-star: #0d9488;
      --c-cyb: #d97706;
      --c-alt: #6366f1;
      --c-pink: #db2777;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
      --shadow-float: 0 12px 32px rgba(15, 23, 42, 0.12);
      --glass: rgba(255, 255, 255, 0.88);
    }
    html.dark {
      --bg: #090d16;
      --surface: #111827;
      --surface-2: #1a2333;
      --ink: #f8fafc;
      --ink-2: #94a3b8;
      --ink-3: #64748b;
      --line: rgba(255, 255, 255, 0.08);
      --accent: #3b82f6;
      --accent-fg: #ffffff;
      --pos: #10b981;
      --neg: #f43f5e;
      --warn: #f59e0b;
      --c-main: #3b82f6;
      --c-star: #14b8a6;
      --c-cyb: #f59e0b;
      --c-alt: #818cf8;
      --c-pink: #f472b6;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.28);
      --shadow-float: 0 14px 36px rgba(0, 0, 0, 0.45);
      --glass: rgba(17, 24, 39, 0.88);
    }"""
        theme_btn_html = """<button id="btn-theme" class="icon-btn" title="切换主题" aria-label="切换深浅色主题">
            <svg id="ic-sun" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/></svg>
            <svg id="ic-moon" class="hidden" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
          </button>"""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>国家队三板宽基 · ETF 追踪系统</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%232563eb'/%3E%3Ctext x='16' y='21' text-anchor='middle' font-family='system-ui,sans-serif' font-size='14' font-weight='700' fill='%23fff'%3ENT%3C/text%3E%3C/svg%3E" />
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    {theme_tokens}
    html, body {{
      margin: 0; padding: 0;
      background: var(--bg); color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      font-size: 14px; line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }}
    button, input, select {{ font: inherit; color: inherit; background: none; border: 0; outline: none; }}
    button {{ cursor: pointer; }}
    .hidden {{ display: none !important; }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; }}
    .pos {{ color: var(--pos); }}
    .neg {{ color: var(--neg); }}
    .warn {{ color: var(--warn); }}
    .accent {{ color: var(--accent); }}
    .muted {{ color: var(--ink-2); }}

    /* Sticky frosted topbar */
    .topbar {{
      position: sticky; top: 0; z-index: 40;
      background: var(--glass);
      backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
      border-bottom: 1px solid var(--line);
    }}
    .topbar-inner {{
      max-width: 1180px; margin: 0 auto; padding: 10px 20px;
      display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; min-width: 0; }}
    .logo-mark {{
      width: 28px; height: 28px; border-radius: 8px;
      background: var(--accent); color: var(--accent-fg);
      display: grid; place-items: center; font-weight: 700; font-size: 12px; letter-spacing: -0.02em;
      flex-shrink: 0;
    }}
    .brand-title {{ font-weight: 600; font-size: 15px; letter-spacing: -0.02em; white-space: nowrap; }}
    .live-pill {{
      display: inline-flex; align-items: center; gap: 6px;
      padding: 4px 10px; border-radius: 999px;
      background: var(--surface-2); border: 1px solid var(--line);
      font-size: 12px; font-weight: 500; transition: background .15s, border-color .15s;
      white-space: nowrap;
    }}
    .live-pill:hover {{ border-color: var(--accent); }}
    .dot-live {{ width: 7px; height: 7px; border-radius: 50%; background: var(--pos); flex-shrink: 0; }}

    /* Segmented controls */
    .seg {{
      display: inline-flex; align-items: center; gap: 2px;
      background: var(--surface-2); padding: 3px; border-radius: 10px;
      border: 1px solid var(--line);
    }}
    .seg-btn {{
      padding: 5px 12px; border-radius: 7px; font-size: 12px; font-weight: 500;
      color: var(--ink-2); transition: all .15s ease; white-space: nowrap;
    }}
    .seg-btn:hover {{ color: var(--ink); }}
    .seg-btn[aria-selected="true"], .seg-btn[aria-pressed="true"] {{
      background: var(--surface); color: var(--ink);
      box-shadow: var(--shadow-sm); font-weight: 600;
    }}
    .seg-primary[aria-selected="true"], .seg-primary[aria-pressed="true"] {{
      background: var(--accent); color: var(--accent-fg);
    }}
    .controls-right {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .icon-btn {{
      width: 32px; height: 32px; border-radius: 8px;
      display: grid; place-items: center;
      background: var(--surface-2); border: 1px solid var(--line);
      color: var(--ink-2); transition: all .15s;
    }}
    .icon-btn:hover {{ color: var(--ink); border-color: var(--accent); }}

    /* Page layout */
    .page {{ max-width: 1180px; margin: 0 auto; padding: 20px 20px 44px; display: flex; flex-direction: column; gap: 18px; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }}
    .grid-sim {{ display: grid; grid-template-columns: 340px minmax(0, 1fr); gap: 20px; align-items: stretch; }}

    /* Cards */
    .card {{
      background: var(--surface); border: 1px solid var(--line);
      border-radius: 14px; padding: 18px 20px; box-shadow: var(--shadow-sm);
    }}
    .kpi-card {{
      background: var(--surface); border: 1px solid var(--line);
      border-radius: 14px; padding: 16px 18px; box-shadow: var(--shadow-sm);
      display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
      transition: transform .15s ease, border-color .15s ease;
    }}
    .kpi-card:hover {{ border-color: rgba(37, 99, 235, 0.28); transform: translateY(-1px); }}
    .kpi-label {{ font-size: 12px; color: var(--ink-2); font-weight: 500; display: flex; justify-content: space-between; align-items: center; }}
    .kpi-val {{ font-size: 26px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.15; }}
    .kpi-sub {{ font-size: 12px; color: var(--ink-2); }}

    /* Section headers */
    .card-head {{
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      flex-wrap: wrap; margin-bottom: 14px;
    }}
    .card-title {{ font-size: 14px; font-weight: 600; letter-spacing: -0.01em; }}

    /* Chips & legend toggles */
    .chip-row {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
    .chip {{
      display: inline-flex; align-items: center; gap: 6px;
      padding: 4px 10px; border-radius: 999px;
      font-size: 12px; font-weight: 500;
      background: var(--surface-2); border: 1px solid transparent;
      color: var(--ink); transition: all .15s;
    }}
    .chip:hover {{ border-color: var(--line); }}
    .chip.off {{ opacity: 0.50; }}
    .chip-dot {{ width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }}
    .pill-tag {{
      display: inline-flex; align-items: center; padding: 2px 7px; border-radius: 6px;
      font-size: 11px; font-weight: 600; background: var(--surface-2); color: var(--ink-2);
    }}
    .pill-pos {{ background: color-mix(in srgb, var(--pos) 13%, transparent); color: var(--pos); }}
    .pill-neg {{ background: color-mix(in srgb, var(--neg) 13%, transparent); color: var(--neg); }}
    .pill-warn {{ background: color-mix(in srgb, var(--warn) 15%, transparent); color: var(--warn); }}

    /* Canvas container + floating glassmorphic tooltip */
    .chart-wrap {{ position: relative; width: 100%; user-select: none; touch-action: pan-y; }}
    canvas {{ display: block; width: 100%; }}
    .tooltip {{
      position: absolute; top: 10px; left: 10px; pointer-events: none; z-index: 20;
      background: var(--glass); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
      border: 1px solid var(--line); border-radius: 10px;
      padding: 9px 12px; box-shadow: var(--shadow-float);
      font-size: 12px; min-width: 170px; opacity: 0;
      transition: opacity .1s ease;
    }}
    .tooltip.show {{ opacity: 1; }}
    .tt-date {{ font-weight: 600; margin-bottom: 5px; font-size: 12px; color: var(--ink); }}
    .tt-row {{ display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 1.5px 0; }}
    .tt-k {{ display: inline-flex; align-items: center; gap: 6px; color: var(--ink-2); }}
    .tt-v {{ font-weight: 600; }}

    /* Proportional bars & mini meters */
    .prop-bar {{
      height: 8px; border-radius: 999px; overflow: hidden;
      display: flex; background: var(--surface-2); width: 100%;
    }}
    .prop-seg {{ height: 100%; transition: width .22s ease; }}
    .wave-dots {{ display: flex; gap: 5px; align-items: center; flex-wrap: wrap; }}
    .wdot {{
      width: 10px; height: 10px; border-radius: 50%; cursor: pointer;
      transition: transform .15s;
    }}
    .wdot:hover {{ transform: scale(1.35); }}

    /* Range sliders */
    .slider-group {{ display: flex; flex-direction: column; gap: 12px; }}
    .slider-head {{ display: flex; justify-content: space-between; align-items: center; font-size: 12px; margin-bottom: 4px; }}
    input[type="range"] {{
      -webkit-appearance: none; appearance: none; width: 100%; height: 6px;
      border-radius: 999px; background: var(--surface-2); cursor: pointer;
    }}
    input[type="range"]::-webkit-slider-thumb {{
      -webkit-appearance: none; width: 16px; height: 16px; border-radius: 50%;
      background: var(--accent); border: 2px solid var(--surface);
      box-shadow: 0 1px 4px rgba(0,0,0,.25); transition: transform .12s;
    }}
    input[type="range"]::-webkit-slider-thumb:hover {{ transform: scale(1.15); }}

    /* Clean tables */
    .tbl-wrap {{ width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
    thead th {{
      padding: 8px 10px; text-align: right; color: var(--ink-2); font-weight: 500;
      border-bottom: 1px solid var(--line); white-space: nowrap;
    }}
    thead th:first-child {{ text-align: left; padding-left: 6px; }}
    thead th.sortable {{ cursor: pointer; user-select: none; }}
    thead th.sortable:hover {{ color: var(--ink); }}
    tbody td {{
      padding: 10px 10px; text-align: right; border-bottom: 1px solid var(--line);
      white-space: nowrap;
    }}
    tbody td:first-child {{ text-align: left; padding-left: 6px; }}
    tbody tr {{ transition: background .12s; }}
    tbody tr:hover, tbody tr.hi {{ background: var(--surface-2); }}
    tbody tr.hl {{ background: color-mix(in srgb, var(--accent) 8%, transparent); }}
    .bar-cell {{ position: relative; }}
    .bar-bg {{
      position: absolute; top: 50%; right: 8px; transform: translateY(-50%);
      height: 18px; border-radius: 4px; opacity: 0.14; pointer-events: none;
    }}

    /* Heatmap */
    .hm-grid {{ display: grid; grid-template-columns: 74px repeat(4, minmax(0, 1fr)); gap: 6px; align-items: center; }}
    .hm-head {{ font-size: 12px; color: var(--ink-2); text-align: center; padding: 4px 0; }}
    .hm-row-lbl {{ font-size: 12px; color: var(--ink-2); font-weight: 500; }}
    .hm-cell {{
      border-radius: 9px; padding: 10px 6px; text-align: center; cursor: pointer;
      transition: transform .12s, box-shadow .12s; border: 1px solid transparent;
    }}
    .hm-cell:hover {{ transform: scale(1.04); border-color: var(--accent); }}
    .hm-cell.core {{ box-shadow: 0 0 0 2px var(--accent); }}
    .hm-detail {{
      margin-top: 12px; padding: 10px 14px; border-radius: 10px;
      background: var(--surface-2); display: flex; flex-wrap: wrap;
      justify-content: space-between; gap: 10px; font-size: 12px;
    }}

    /* Batch Planner Stepper Cards */
    .step-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
    .step-card {{
      background: var(--surface-2); border: 1px solid var(--line);
      border-radius: 12px; padding: 14px 15px; display: flex; flex-direction: column; gap: 10px;
      transition: all .15s;
    }}
    .step-card.done {{ border-color: var(--pos); background: color-mix(in srgb, var(--pos) 7%, var(--surface)); }}
    .step-top {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
    .chk-btn {{
      width: 20px; height: 20px; border-radius: 6px; border: 1.5px solid var(--ink-3);
      display: grid; place-items: center; font-size: 12px; transition: all .12s;
    }}
    .step-card.done .chk-btn {{ background: var(--pos); border-color: var(--pos); color: #fff; }}
    .input-box {{
      padding: 6px 10px; border-radius: 8px; background: var(--surface-2);
      border: 1px solid var(--line); font-weight: 600; width: 120px;
    }}
    .input-box:focus {{ border-color: var(--accent); }}
    .btn-primary {{
      padding: 7px 14px; border-radius: 9px; background: var(--accent); color: var(--accent-fg);
      font-size: 12px; font-weight: 600; transition: opacity .15s;
    }}
    .btn-primary:hover {{ opacity: 0.9; }}

    /* Live Snapshot Popover Modal */
    .modal-backdrop {{
      position: fixed; inset: 0; z-index: 60; background: rgba(0,0,0,.38);
      backdrop-filter: blur(4px); display: grid; place-items: center; padding: 16px;
    }}
    .modal-card {{
      background: var(--surface); border: 1px solid var(--line); border-radius: 16px;
      max-width: 480px; width: 100%; padding: 20px 22px; box-shadow: var(--shadow-float);
      display: flex; flex-direction: column; gap: 14px;
    }}
    .metric-mini-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
    .metric-mini {{ background: var(--surface-2); border-radius: 10px; padding: 10px 12px; }}

    /* Collapsible details */
    details {{ border-top: 1px solid var(--line); padding-top: 12px; margin-top: 12px; }}
    summary {{ cursor: pointer; font-size: 12px; font-weight: 600; color: var(--ink-2); list-style: none; display: flex; align-items: center; gap: 6px; }}
    summary::-webkit-details-marker {{ display: none; }}

    /* Toast */
    .toast {{
      position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%) translateY(16px);
      background: var(--ink); color: var(--bg); padding: 8px 16px; border-radius: 999px;
      font-size: 12px; font-weight: 600; opacity: 0; pointer-events: none; z-index: 80;
      transition: all .2s ease;
    }}
    .toast.show {{ opacity: 1; transform: translateX(-50%) translateY(0); }}

    @media (max-width: 980px) {{
      .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .grid-2, .grid-sim {{ grid-template-columns: 1fr; }}
      .step-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 600px) {{
      .topbar-inner {{ padding: 8px 14px; }}
      .page {{ padding: 14px 14px 36px; gap: 14px; }}
      .grid-3, .step-grid {{ grid-template-columns: 1fr; }}
      .kpi-val {{ font-size: 22px; }}
      .nav-seg {{ width: 100%; overflow-x: auto; justify-content: space-between; }}
    }}
  </style>
</head>
<body>

  <!-- Clean Sticky Topbar -->
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <div class="logo-mark">NT</div>
        <span class="brand-title">国家队三板宽基</span>
        <button id="btn-live-modal" class="live-pill">
          <span class="dot-live"></span>
          <span>持有 {live['s1_batches_done']}/4</span>
          <span class="mono muted">{live['as_of_date'][5:]}</span>
        </button>
      </div>

      <nav class="seg nav-seg" role="tablist">
        <button class="seg-btn seg-primary" data-tab="overview" aria-selected="true">总览</button>
        <button class="seg-btn seg-primary" data-tab="holdings" aria-selected="false">持仓</button>
        <button class="seg-btn seg-primary" data-tab="waves" aria-selected="false">波段</button>
        <button class="seg-btn seg-primary" data-tab="verify" aria-selected="false">验证</button>
        <button class="seg-btn seg-primary" data-tab="planner" aria-selected="false">建仓</button>
      </nav>

      <div class="controls-right">
        <div class="seg">
          <button id="g-12y" class="seg-btn" aria-pressed="true">12年</button>
          <button id="g-3y" class="seg-btn" aria-pressed="false">近3年</button>
        </div>
        <div class="seg">
          <button id="g-mmf" class="seg-btn" aria-pressed="true">含货基</button>
          <button id="g-zero" class="seg-btn" aria-pressed="false">纯股</button>
        </div>
        {theme_btn_html}
      </div>
    </div>
  </header>

  <main class="page">
    <!-- 4 Minimal Visual KPI Cards -->
    <section id="kpi-grid" class="kpi-grid"></section>

    <!-- TAB 1: OVERVIEW (Hero Chart + 60fps Three-Board Weight Simulator) -->
    <section id="panel-overview" class="tab-panel" style="display:flex;flex-direction:column;gap:16px;">
      <div class="card">
        <div class="card-head">
          <div class="seg">
            <button class="seg-btn ov-mode" data-mode="equity" aria-pressed="true">策略净值</button>
            <button class="seg-btn ov-mode" data-mode="dd" aria-pressed="false">动态回撤</button>
            <button class="seg-btn ov-mode" data-mode="pk" aria-pressed="false">三板PK (2021–26)</button>
          </div>
          <div id="legend-chips" class="chip-row"></div>
        </div>
        <div class="chart-wrap">
          <canvas id="cv-hero" height="330"></canvas>
          <div id="tt-hero" class="tooltip"></div>
        </div>
      </div>

      <!-- Interactive Real-Time 60fps Three-Board Allocation Simulator -->
      <div class="card">
        <div class="card-head">
          <div style="display:flex;align-items:center;gap:10px;">
            <span class="card-title">三板权重实时模拟器</span>
            <span class="pill-tag">拖动滑块实时重算</span>
          </div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
            <div class="chip-row">
              <button class="chip sim-preset" data-m="60" data-s="20">60/20/20</button>
              <button class="chip sim-preset" data-m="34" data-s="33">三板等权</button>
              <button class="chip sim-preset" data-m="0" data-s="50">纯双创</button>
              <button class="chip sim-preset" data-m="100" data-s="0">纯主板</button>
            </div>
            <div class="seg">
              <button id="sim-6y" class="seg-btn" aria-pressed="true">6年</button>
              <button id="sim-3y" class="seg-btn" aria-pressed="false">3年</button>
            </div>
          </div>
        </div>

        <div class="grid-sim">
          <div class="slider-group" style="justify-content:space-between;">
            <div class="slider-group">
              <div>
                <div class="slider-head">
                  <span style="display:inline-flex;align-items:center;gap:6px;"><span class="chip-dot" style="background:var(--c-main)"></span>主板 510300</span>
                  <span id="lbl-wm" class="mono" style="font-weight:700;">60%</span>
                </div>
                <input id="sl-main" type="range" min="0" max="100" step="5" value="60" />
              </div>
              <div>
                <div class="slider-head">
                  <span style="display:inline-flex;align-items:center;gap:6px;"><span class="chip-dot" style="background:var(--c-star)"></span>科创 588080</span>
                  <span id="lbl-ws" class="mono" style="font-weight:700;">20%</span>
                </div>
                <input id="sl-star" type="range" min="0" max="100" step="5" value="20" />
              </div>
              <div>
                <div class="slider-head">
                  <span style="display:inline-flex;align-items:center;gap:6px;"><span class="chip-dot" style="background:var(--c-cyb)"></span>创业 159915 (自动补齐)</span>
                  <span id="lbl-wc" class="mono" style="font-weight:700;">20%</span>
                </div>
                <div class="prop-bar" style="height:10px;margin-top:6px;">
                  <div id="bar-wm" class="prop-seg" style="background:var(--c-main);width:60%"></div>
                  <div id="bar-ws" class="prop-seg" style="background:var(--c-star);width:20%"></div>
                  <div id="bar-wc" class="prop-seg" style="background:var(--c-cyb);width:20%"></div>
                </div>
              </div>
            </div>

            <div id="sim-metrics" class="metric-mini-grid"></div>
          </div>

          <div class="chart-wrap">
            <canvas id="cv-sim" height="240"></canvas>
            <div id="tt-sim" class="tooltip"></div>
          </div>
        </div>
      </div>
    </section>

    <!-- TAB 2: HOLDINGS (Three-Board Stacked Chart + Synced Flow + Filterable 15-ETF Table) -->
    <section id="panel-holdings" class="tab-panel hidden" style="display:flex;flex-direction:column;gap:16px;">
      <div class="grid-3">
        <div class="card" style="padding:14px 16px;">
          <div class="kpi-label"><span>主板 · 9只</span><span class="mono">{live['nt_main_weight_pct']:.1f}%</span></div>
          <div class="mono" style="font-size:22px;font-weight:700;margin:4px 0;">{live['est_nt_main_yi']:,.0f}<span class="muted" style="font-size:12px;font-weight:500;"> 亿</span></div>
          <div class="mono pos" style="font-size:12px;">Q4 增量 {live['q4_nt_main_yi']:+,.0f} 亿</div>
        </div>
        <div class="card" style="padding:14px 16px;">
          <div class="kpi-label"><span>科创板 · 588080</span><span class="mono" style="color:var(--c-star)">{live['nt_star_weight_pct']:.1f}%</span></div>
          <div class="mono" style="font-size:22px;font-weight:700;margin:4px 0;">{live['est_nt_star_yi']:,.0f}<span class="muted" style="font-size:12px;font-weight:500;"> 亿</span></div>
          <div class="mono pos" style="font-size:12px;">Q4 增量 {live['q4_nt_star_yi']:+,.0f} 亿</div>
        </div>
        <div class="card" style="padding:14px 16px;">
          <div class="kpi-label"><span>创业板 · 159915等</span><span class="mono" style="color:var(--c-cyb)">{live['nt_chinext_weight_pct']:.1f}%</span></div>
          <div class="mono" style="font-size:22px;font-weight:700;margin:4px 0;">{live['est_nt_chinext_yi']:,.0f}<span class="muted" style="font-size:12px;font-weight:500;"> 亿</span></div>
          <div class="mono pos" style="font-size:12px;">Q4 增量 {live['q4_nt_chinext_yi']:+,.0f} 亿</div>
        </div>
      </div>

      <!-- Dual Synced Charts: Stacked Holdings + 40D Flow -->
      <div class="card">
        <div class="card-head">
          <span class="card-title">国家队三板持仓 & 40日净申购强度</span>
          <div class="chip-row" style="font-size:12px;">
            <span class="tt-k"><span class="chip-dot" style="background:var(--c-main)"></span>主板</span>
            <span class="tt-k"><span class="chip-dot" style="background:var(--c-star)"></span>科创</span>
            <span class="tt-k"><span class="chip-dot" style="background:var(--c-cyb)"></span>创业</span>
            <span class="tt-k"><span class="chip-dot" style="background:var(--warn)"></span>双创权重%</span>
          </div>
        </div>
        <div class="chart-wrap">
          <canvas id="cv-hold" height="250"></canvas>
          <div id="tt-hold" class="tooltip"></div>
        </div>
        <div class="chart-wrap" style="margin-top:8px;">
          <canvas id="cv-flow" height="120"></canvas>
        </div>
        <div class="muted" style="font-size:11.5px;margin-top:8px;">口径说明：三板持仓估算基于 8 个官方披露锚点校准，仅用于持仓展示，不参与交易信号；买卖信号严格按 2025 年报 §9.2 官方汇金占比加权。</div>
      </div>

      <!-- Filterable & Sortable 15-ETF Visual Table -->
      <div class="card">
        <div class="card-head">
          <span class="card-title">15 只宽基 ETF 汇金占比与权重</span>
          <div class="seg" id="etf-filters">
            <button class="seg-btn" data-flt="all" aria-pressed="true">全部 15</button>
            <button class="seg-btn" data-flt="huijin" aria-pressed="false">汇金通道 13</button>
            <button class="seg-btn" data-flt="主板" aria-pressed="false">主板</button>
            <button class="seg-btn" data-flt="科创" aria-pressed="false">科创</button>
            <button class="seg-btn" data-flt="创业" aria-pressed="false">创业</button>
          </div>
        </div>
        <div class="tbl-wrap">
          <table>
            <thead>
              <tr>
                <th>标的</th>
                <th class="sortable" data-esort="huijin_ratio_2025_pct">25年报汇金 ↕</th>
                <th class="sortable" data-esort="signal_weight">信号权重 ↕</th>
                <th class="sortable" data-esort="aum_yi">总规模(亿) ↕</th>
                <th class="sortable" data-esort="flow_q4_yi">2026Q4流入 ↕</th>
              </tr>
            </thead>
            <tbody id="tbl-etf"></tbody>
          </table>
        </div>
        <details>
          <summary>▸ 官方年报 / 季报持仓校准核对 (8 个时点)</summary>
          <div class="tbl-wrap" style="margin-top:10px;">
            <table>
              <thead>
                <tr>
                  <th>时点</th><th>主板</th><th>科创</th><th>创业</th><th>双创%</th><th>估算合计</th><th>官方口径</th>
                </tr>
              </thead>
              <tbody id="tbl-cal"></tbody>
            </table>
          </div>
        </details>
      </div>
    </section>

    <!-- TAB 3: WAVES (Visual Return Bar Chart + Interactive Audit Table) -->
    <section id="panel-waves" class="tab-panel hidden" style="display:flex;flex-direction:column;gap:16px;">
      <div class="card">
        <div class="card-head">
          <span class="card-title">逐笔波段收益图谱</span>
          <div class="seg" style="overflow-x:auto;max-width:100%;">
            <button class="seg-btn w-sel" data-wk="s1" aria-pressed="true">S1 均衡</button>
            <button class="seg-btn w-sel" data-wk="s2" aria-pressed="false">S2 等权</button>
            <button class="seg-btn w-sel" data-wk="s3" aria-pressed="false">S3 重手</button>
            <button class="seg-btn w-sel" data-wk="s5" aria-pressed="false">S5 轮动</button>
            <button class="seg-btn w-sel" data-wk="s6" aria-pressed="false">S6 双创</button>
            <button class="seg-btn w-sel" data-wk="star" aria-pressed="false">科创50</button>
            <button class="seg-btn w-sel" data-wk="cyb" aria-pressed="false">创业板</button>
          </div>
        </div>
        <div class="chart-wrap">
          <canvas id="cv-waves" height="210"></canvas>
          <div id="tt-waves" class="tooltip"></div>
        </div>
        <div class="tbl-wrap" style="margin-top:14px;">
          <table>
            <thead>
              <tr>
                <th>#</th><th>周期</th><th>天数</th><th>批数</th><th>配置标的</th><th>峰值</th><th>收益</th><th>状态</th>
              </tr>
            </thead>
            <tbody id="tbl-waves"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 4: VERIFY (Batch Ablation + 56-Cell Heatmap + Sortable Leaderboard) -->
    <section id="panel-verify" class="tab-panel hidden" style="display:flex;flex-direction:column;gap:16px;">
      <div class="grid-2">
        <!-- Batch Ablation -->
        <div class="card">
          <div class="card-head">
            <span class="card-title">分批消融 · 1批 vs 4批</span>
            <div class="seg">
              <button id="b-12y" class="seg-btn" aria-pressed="true">12年</button>
              <button id="b-6y" class="seg-btn" aria-pressed="false">6年</button>
            </div>
          </div>
          <div class="chart-wrap">
            <canvas id="cv-batch" height="215"></canvas>
            <div id="tt-batch" class="tooltip"></div>
          </div>
          <div class="tbl-wrap" style="margin-top:10px;">
            <table>
              <thead>
                <tr><th>批数</th><th>胜率</th><th>总收益</th><th>回撤</th><th>夏普</th></tr>
              </thead>
              <tbody id="tbl-batch"></tbody>
            </table>
          </div>
        </div>

        <!-- 56-Cell Parameter Sensitivity Heatmap (Entry 20 / TP 20 / Exit-Ctrl 16) -->
        <div class="card">
          <div class="card-head">
            <span class="card-title">参数稳健热力图</span>
            <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
              <div class="seg">
                <button class="seg-btn hm-g" data-g="entry" aria-pressed="true">入场20</button>
                <button class="seg-btn hm-g" data-g="tp" aria-pressed="false">止盈20</button>
                <button class="seg-btn hm-g" data-g="ctrl" aria-pressed="false">离场16</button>
              </div>
              <div class="seg">
                <button class="seg-btn hm-m" data-m="win_rate_pct" aria-pressed="true">胜率</button>
                <button class="seg-btn hm-m" data-m="cagr_mmf_pct" aria-pressed="false">年化</button>
                <button class="seg-btn hm-m" data-m="max_dd_pct" aria-pressed="false">回撤</button>
                <button class="seg-btn hm-m" data-m="sharpe" aria-pressed="false">夏普</button>
              </div>
            </div>
          </div>
          <div id="hm-wrap"></div>
          <div id="hm-detail" class="hm-detail mono"></div>
        </div>
      </div>

      <!-- Sortable Full Strategy Leaderboard -->
      <div class="card">
        <div class="card-head">
          <span class="card-title">全策略排行榜</span>
          <span class="pill-tag">点击表头排序</span>
        </div>
        <div class="tbl-wrap">
          <table>
            <thead>
              <tr>
                <th>策略</th>
                <th>波段</th>
                <th class="sortable" data-ssort="wr">胜率 ↕</th>
                <th class="sortable" data-ssort="tot">总收益 ↕</th>
                <th class="sortable" data-ssort="cagr">年化(货基) ↕</th>
                <th class="sortable" data-ssort="cagr0">年化(纯股) ↕</th>
                <th class="sortable" data-ssort="mdd">最大回撤 ↕</th>
                <th class="sortable" data-ssort="sh">夏普 ↕</th>
                <th class="sortable" data-ssort="pos">仓位 ↕</th>
              </tr>
            </thead>
            <tbody id="tbl-strats"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 5: PLANNER (Interactive Staggered Batch Execution Calculator) -->
    <section id="panel-planner" class="tab-panel hidden" style="display:flex;flex-direction:column;gap:16px;">
      <div class="card">
        <div class="card-head">
          <span class="card-title">三板分批建仓工作台</span>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
            <div class="seg">
              <button class="seg-btn p-mode" data-pm="core" aria-pressed="true">60/20/20</button>
              <button class="seg-btn p-mode" data-pm="eq3" aria-pressed="false">三板等权</button>
              <button class="seg-btn p-mode" data-pm="dual" aria-pressed="false">50/50双创</button>
              <button class="seg-btn p-mode" data-pm="custom" aria-pressed="false">同步模拟器</button>
            </div>
            <div class="seg">
              <button class="seg-btn p-nb" data-nb="3" aria-pressed="false">3批</button>
              <button class="seg-btn p-nb" data-nb="4" aria-pressed="true">4批</button>
              <button class="seg-btn p-nb" data-nb="5" aria-pressed="false">5批</button>
            </div>
            <button id="btn-copy" class="btn-primary">复制计划</button>
          </div>
        </div>

        <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;padding-bottom:16px;border-bottom:1px solid var(--line);margin-bottom:16px;">
          <div style="display:flex;align-items:center;gap:8px;">
            <span class="muted" style="font-size:12px;">投入总额</span>
            <input id="in-cap" class="input-box mono" type="number" min="10000" step="50000" value="500000" />
            <span class="muted" style="font-size:12px;">元</span>
          </div>
          <input id="sl-cap" type="range" min="50000" max="3000000" step="50000" value="500000" style="flex:1;min-width:160px;" />
          <div class="chip-row">
            <button class="chip cap-q" data-v="100000">10万</button>
            <button class="chip cap-q" data-v="500000">50万</button>
            <button class="chip cap-q" data-v="1000000">100万</button>
            <button class="chip cap-q" data-v="2000000">200万</button>
          </div>
        </div>

        <div id="step-grid" class="step-grid"></div>
      </div>
    </section>
  </main>

  <!-- Live Snapshot Modal -->
  <div id="live-modal" class="modal-backdrop hidden">
    <div class="modal-card">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <div style="display:flex;align-items:center;gap:8px;">
          <span class="dot-live"></span>
          <span style="font-weight:700;font-size:15px;">实时监控快照 · {live['as_of_date']}</span>
        </div>
        <button id="btn-close-modal" class="icon-btn" aria-label="关闭">✕</button>
      </div>
      <div class="metric-mini-grid mono">
        <div class="metric-mini"><div class="muted" style="font-size:11px;">国家队总持仓</div><div style="font-size:18px;font-weight:700;">{live['est_nt_holdings_yi']:,.0f} 亿</div></div>
        <div class="metric-mini"><div class="muted" style="font-size:11px;">双创持仓权重</div><div class="accent" style="font-size:18px;font-weight:700;">{live['nt_dual_weight_pct']:.1f}% ({live['est_nt_dual_yi']:,.0f}亿)</div></div>
        <div class="metric-mini"><div class="muted" style="font-size:11px;">三板40日重权流</div><div class="pos" style="font-size:18px;font-weight:700;">{live['flow_40d_yi']:+,.0f} 亿</div></div>
        <div class="metric-mini"><div class="muted" style="font-size:11px;">三板买入广度</div><div style="font-size:18px;font-weight:700;">{live['breadth_buy_20d']} / {live['active_signal_channels']}</div></div>
      </div>
      <div class="metric-mini" style="display:flex;justify-content:space-between;align-items:center;">
        <div>
          <div class="muted" style="font-size:11px;">S1 三板均衡 (60/20/20)</div>
          <div style="font-weight:600;margin-top:2px;">{live['s1_open_entry_date']} 开仓 · 第 {live['s1_batches_done']}/4 批</div>
        </div>
        <span class="mono pill-tag {'pill-pos' if live['s1_open_ret_pct'] >= 0 else 'pill-neg'}" style="font-size:13px;">{live['s1_open_ret_pct']:+.2f}%</span>
      </div>
      <div style="display:flex;justify-content:space-between;font-size:12px;" class="mono muted">
        <span>510300: {live['p510300_close']:.3f}</span>
        <span>588080: {live['p588080_close']:.3f}</span>
        <span>159915: {live['p159915_close']:.3f}</span>
      </div>
    </div>
  </div>

  <div id="toast" class="toast">已复制到剪贴板</div>

<script>
const DATA = {data_js};

const S = {{
  tab: "overview",
  period: "full",      // "full" | "modern"
  cash: "mmf",         // "mmf" | "zero"
  ovMode: "equity",    // "equity" | "dd" | "pk"
  vis: {{ s1: true, s2: true, s3: false, s4: false, s5: false, s6: true, s7: false, bm: true }},
  heroHi: -1,
  simPeriod: "6y",     // "6y" | "3y"
  simM: 60, simS: 20,
  simHi: -1,
  holdHi: -1,
  etfFlt: "all",
  etfSort: {{ col: "aum_yi", asc: false }},
  waveKey: "s1",
  waveHi: -1,
  batchPeriod: "12y",
  batchHi: -1,
  hmGrid: "entry",
  hmMetric: "win_rate_pct",
  hmHoverKey: "15%|-12%",
  stratSort: {{ col: null, asc: false }},
  planMode: "core",
  planBatches: 4,
  planCap: 500000,
  doneBatches: (() => {{ try {{ return JSON.parse(localStorage.getItem("nt_done_batches") || "{{}}"); }} catch {{ return {{}}; }} }})()
}};

const SERIES_CFG = [
  {{ k: "s1", name: "S1 均衡", col: "--c-main", w: 2.5, dash: [] }},
  {{ k: "s2", name: "S2 等权", col: "--c-star", w: 1.9, dash: [] }},
  {{ k: "s3", name: "S3 重手", col: "--c-alt", w: 1.7, dash: [] }},
  {{ k: "s4", name: "S4 纯跟", col: "--c-pink", w: 1.6, dash: [] }},
  {{ k: "s5", name: "S5 轮动", col: "--warn", w: 1.6, dash: [] }},
  {{ k: "s6", name: "S6 双创", col: "--c-cyb", w: 2.0, dash: [5, 3] }},
  {{ k: "s7", name: "S7 硬止损", col: "--neg", w: 1.4, dash: [3, 3] }},
  {{ k: "bm", name: "三板基准", col: "--ink-3", w: 1.5, dash: [5, 4] }}
];

const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || "#64748b";
const $ = id => document.getElementById(id);

function setupCv(cv, h) {{
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(260, cv.parentElement.clientWidth || 600);
  cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
  cv.style.height = h + "px";
  const ctx = cv.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return {{ ctx, w, h }};
}}

function positionTooltip(tt, x, y, wrapW, wrapH) {{
  tt.classList.add("show");
  const tw = tt.offsetWidth || 185, th = tt.offsetHeight || 90;
  const lx = (x + 16 + tw > wrapW) ? Math.max(6, x - tw - 14) : x + 14;
  const ty = Math.max(6, Math.min(wrapH - th - 6, y - th / 2));
  tt.style.left = lx + "px";
  tt.style.top = ty + "px";
}}

function getSlice() {{
  const d = DATA.series.d;
  if (S.period === "modern") {{
    const idx = d.findIndex(x => x >= "2023-10-01");
    return {{ a: idx >= 0 ? idx : 0, b: d.length }};
  }}
  return {{ a: 0, b: d.length }};
}}

/* ===================== 1. HERO KPI CARDS ===================== */
function renderKPIs() {{
  const isFull = S.period === "full", isMmf = S.cash === "mmf";
  const list = isFull ? DATA.summaryFull : DATA.summaryModern;
  const s1 = list[0], bm = list[list.length - 2];
  const wr = isFull ? s1["波段胜率%"] : s1["完结胜率%"];
  const cagr = isMmf ? s1["年化(含货基)%"] : s1["年化(0%现金)%"];
  const tot = isFull ? (isMmf ? s1["总收益(含2%货基)%"] : s1["总收益(0%现金)%"]) : s1["总收益(含货基)%"];
  const bmTot = isFull ? bm["总收益(含2%货基)%"] : bm["总收益(含货基)%"];
  const mdd = s1["最大回撤%"], bmMdd = bm["最大回撤%"];

  // Mini SVG sparkline for S1 vs BM
  const {{ a, b }} = getSlice();
  const s1s = DATA.series.s1.slice(a, b), bms = DATA.series.bm.slice(a, b);
  const step = Math.max(1, Math.floor(s1s.length / 32));
  const pts1 = [], ptsb = [];
  for (let i = 0; i < s1s.length; i += step) {{ pts1.push(s1s[i] / s1s[0]); ptsb.push(bms[i] / bms[0]); }}
  pts1.push(s1s[s1s.length - 1] / s1s[0]); ptsb.push(bms[bms.length - 1] / bms[0]);
  const lo = Math.min(...pts1, ...ptsb), hi = Math.max(...pts1, ...ptsb);
  const toPath = arr => arr.map((v, i) => `${{i ? "L" : "M"}}${{(i / (arr.length - 1) * 100).toFixed(1)}},${{(26 - (v - lo) / (hi - lo || 1) * 22).toFixed(1)}}`).join(" ");

  // Wave dots for S1
  const wList = DATA.waves.s1.filter(w => isFull || w.in >= "2023-08-01");
  const dotsHtml = wList.map(w => {{
    const bg = w.st === "OPEN" ? "var(--warn)" : (w.ret > 0 ? "var(--pos)" : "var(--neg)");
    return `<span class="wdot" title="${{w.in}} → ${{w.out}} (${{w.ret >= 0 ? "+" : ""}}${{w.ret}}%)" style="background:${{bg}}"></span>`;
  }}).join("");

  const lv = DATA.live;
  $("kpi-grid").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label"><span>波段胜率 · S1三板</span><span class="mono">${{isFull ? s1["已完结波段"] + "笔" : s1["完结/总波段"]}}</span></div>
      <div class="kpi-val mono pos">${{wr.toFixed(1)}}%</div>
      <div class="wave-dots">${{dotsHtml}}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label"><span>累计收益 (${{isMmf ? "含货基" : "纯股"}})</span><span class="mono pos">+${{cagr.toFixed(2)}}%/年</span></div>
      <div class="kpi-val mono accent">+${{tot.toFixed(1)}}%</div>
      <svg viewBox="0 0 100 28" preserveAspectRatio="none" style="width:100%;height:26px;overflow:visible;">
        <path d="${{toPath(ptsb)}}" fill="none" stroke="var(--ink-3)" stroke-width="1.2" vector-effect="non-scaling-stroke" stroke-dasharray="2.5 2"/>
        <path d="${{toPath(pts1)}}" fill="none" stroke="var(--c-main)" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linecap="round"/>
      </svg>
    </div>
    <div class="kpi-card">
      <div class="kpi-label"><span>最大回撤</span><span class="mono muted">基准 ${{bmMdd.toFixed(1)}}%</span></div>
      <div class="kpi-val mono">${{mdd.toFixed(1)}}%</div>
      <div style="display:flex;flex-direction:column;gap:4px;">
        <div class="prop-bar" style="height:5px;"><div class="prop-seg" style="background:var(--c-main);width:${{Math.min(100, Math.abs(mdd)/Math.abs(bmMdd)*100).toFixed(0)}}%"></div></div>
        <div class="prop-bar" style="height:5px;"><div class="prop-seg" style="background:var(--neg);opacity:.45;width:100%"></div></div>
      </div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label"><span>国家队双创权重</span><span class="mono muted">${{lv.est_nt_holdings_yi.toLocaleString("zh-CN", {{maximumFractionDigits:0}})}}亿</span></div>
      <div class="kpi-val mono" style="color:var(--c-star)">${{lv.nt_dual_weight_pct.toFixed(1)}}%</div>
      <div class="prop-bar" style="height:7px;" title="主板${{lv.nt_main_weight_pct}}% / 科创${{lv.nt_star_weight_pct}}% / 创业${{lv.nt_chinext_weight_pct}}%">
        <div class="prop-seg" style="background:var(--c-main);width:${{lv.nt_main_weight_pct}}%"></div>
        <div class="prop-seg" style="background:var(--c-star);width:${{lv.nt_star_weight_pct}}%"></div>
        <div class="prop-seg" style="background:var(--c-cyb);width:${{lv.nt_chinext_weight_pct}}%"></div>
      </div>
    </div>
  `;
}}

/* ===================== 2. HERO CHART (EQUITY / DD / PK) ===================== */
function renderLegendChips() {{
  const box = $("legend-chips");
  if (S.ovMode === "equity") {{
    box.innerHTML = SERIES_CFG.map(c => `
      <button class="chip ${{S.vis[c.k] ? "" : "off"}}" data-lk="${{c.k}}">
        <span class="chip-dot" style="background:var(${{c.col}})"></span>${{c.name}}
      </button>
    `).join("");
    box.querySelectorAll(".chip").forEach(b => b.addEventListener("click", () => {{
      const k = b.dataset.lk;
      S.vis[k] = !S.vis[k];
      renderLegendChips();
      drawHero();
    }}));
  }} else if (S.ovMode === "dd") {{
    box.innerHTML = `
      <span class="chip"><span class="chip-dot" style="background:var(--c-main)"></span>S1 三板均衡</span>
      <span class="chip"><span class="chip-dot" style="background:var(--neg)"></span>三板基准持有</span>`;
  }} else {{
    box.innerHTML = `
      <span class="chip"><span class="chip-dot" style="background:var(--c-main)"></span>S1 均衡</span>
      <span class="chip"><span class="chip-dot" style="background:var(--c-star)"></span>S2 等权</span>
      <span class="chip"><span class="chip-dot" style="background:var(--c-cyb)"></span>S6 双创</span>
      <span class="chip"><span class="chip-dot" style="background:var(--c-alt)"></span>沪深300</span>
      <span class="chip"><span class="chip-dot" style="background:var(--ink-3)"></span>三板持有</span>`;
  }}
}}

function drawHero() {{
  const cv = $("cv-hero"), tt = $("tt-hero");
  const {{ ctx, w, h }} = setupCv(cv, 330);
  const pad = {{ l: 50, r: 16, t: 16, b: 28 }};
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
  const muted = css("--ink-2"), lineC = css("--line"), surfC = css("--surface");

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  let dates = [], lines = [], isPct = false;
  if (S.ovMode === "equity") {{
    const {{ a, b }} = getSlice();
    dates = DATA.series.d.slice(a, b);
    lines = SERIES_CFG.filter(c => S.vis[c.k]).map(c => {{
      const sl = DATA.series[c.k].slice(a, b), base = sl[0] || 1;
      return {{ name: c.name, color: css(c.col), w: c.w, dash: c.dash, arr: sl.map(v => v / base) }};
    }});
  }} else if (S.ovMode === "dd") {{
    isPct = true;
    const {{ a, b }} = getSlice();
    dates = DATA.series.d.slice(a, b);
    const toDD = raw => {{ let pk = 0; return raw.map(v => {{ if (v > pk) pk = v; return (v / pk - 1) * 100; }}); }};
    lines = [
      {{ name: "三板基准", color: css("--neg"), w: 1.5, dash: [], fill: true, arr: toDD(DATA.series.bm.slice(a, b)) }},
      {{ name: "S1 三板均衡", color: css("--c-main"), w: 2.4, dash: [], fill: true, arr: toDD(DATA.series.s1.slice(a, b)) }}
    ];
  }} else {{
    const m = DATA.mbSeries;
    const st = S.period === "modern" ? Math.max(0, m.d.findIndex(x => x >= "2023-10-01")) : 0;
    dates = m.d.slice(st);
    const norm = arr => {{ const sl = arr.slice(st), b0 = sl[0] || 1; return sl.map(v => v / b0); }};
    lines = [
      {{ name: "S1 三板均衡", color: css("--c-main"), w: 2.6, dash: [], arr: norm(m.s1) }},
      {{ name: "S2 三板等权", color: css("--c-star"), w: 2.1, dash: [], arr: norm(m.s2) }},
      {{ name: "S6 双创纯进攻", color: css("--c-cyb"), w: 2.1, dash: [5, 3], arr: norm(m.s6) }},
      {{ name: "单买沪深300", color: css("--c-alt"), w: 1.5, dash: [], arr: norm(m.main) }},
      {{ name: "三板基准持有", color: css("--ink-3"), w: 1.5, dash: [5, 4], arr: norm(m.bm_comp) }}
    ];
  }}

  const n = dates.length;
  let ymin = Infinity, ymax = -Infinity;
  lines.forEach(l => l.arr.forEach(v => {{ if (v < ymin) ymin = v; if (v > ymax) ymax = v; }}));
  if (!isFinite(ymin)) {{ ymin = 0; ymax = 1; }}
  if (isPct) {{ ymax = 0; ymin = Math.min(-22, ymin * 1.08); }}
  else {{ const yp = (ymax - ymin) * 0.08 || 0.1; ymin = Math.max(0.35, ymin - yp); ymax += yp; }}

  const xOf = i => pad.l + (i / Math.max(1, n - 1)) * pw;
  const yOf = v => pad.t + (1 - (v - ymin) / (ymax - ymin || 1)) * ph;

  // Grid lines
  for (let k = 0; k <= 4; k++) {{
    const v = ymin + (ymax - ymin) * k / 4, y = yOf(v);
    ctx.strokeStyle = lineC; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(isPct ? v.toFixed(0) + "%" : v.toFixed(2), pad.l - 8, y);
  }}
  if (!isPct && ymin < 1 && ymax > 1) {{
    ctx.save(); ctx.strokeStyle = muted; ctx.globalAlpha = 0.35; ctx.setLineDash([4, 4]);
    ctx.beginPath(); ctx.moveTo(pad.l, yOf(1)); ctx.lineTo(w - pad.r, yOf(1)); ctx.stroke(); ctx.restore();
  }}

  // Draw curves
  lines.forEach(l => {{
    if (l.fill) {{
      ctx.save(); ctx.fillStyle = l.color; ctx.globalAlpha = 0.12;
      ctx.beginPath(); ctx.moveTo(xOf(0), yOf(0));
      l.arr.forEach((v, i) => ctx.lineTo(xOf(i), yOf(v)));
      ctx.lineTo(xOf(n - 1), yOf(0)); ctx.closePath(); ctx.fill(); ctx.restore();
    }}
    ctx.save(); ctx.strokeStyle = l.color; ctx.lineWidth = l.w; ctx.lineJoin = "round";
    if (l.dash.length) ctx.setLineDash(l.dash);
    ctx.beginPath();
    l.arr.forEach((v, i) => i ? ctx.lineTo(xOf(i), yOf(v)) : ctx.moveTo(xOf(i), yOf(v)));
    ctx.stroke(); ctx.restore();
  }});

  // X axis labels (edge-aligned to prevent right-edge clipping)
  const xc = Math.min(6, n - 1);
  ctx.fillStyle = muted; ctx.textBaseline = "top";
  for (let k = 0; k <= xc; k++) {{
    const idx = Math.round(k / xc * (n - 1));
    ctx.textAlign = k === 0 ? "left" : (k === xc ? "right" : "center");
    ctx.fillText(dates[idx].slice(0, 7), xOf(idx), h - pad.b + 8);
  }}

  // Hover crosshair + glowing snapped dots + floating glass tooltip
  if (S.heroHi >= 0 && S.heroHi < n) {{
    const hi = S.heroHi, x = xOf(hi);
    ctx.save(); ctx.strokeStyle = muted; ctx.globalAlpha = 0.5; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, h - pad.b); ctx.stroke(); ctx.restore();
    lines.forEach(l => {{
      const y = yOf(l.arr[hi]);
      ctx.save(); ctx.fillStyle = l.color; ctx.strokeStyle = surfC; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(x, y, 4.5, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.restore();
    }});
    const rows = lines.map(l => {{
      const val = isPct ? l.arr[hi].toFixed(2) + "%" : l.arr[hi].toFixed(3) + ` (${{((l.arr[hi] - 1) * 100 >= 0 ? "+" : "") + ((l.arr[hi] - 1) * 100).toFixed(1)}}%)`;
      return `<div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:${{l.color}}"></span>${{l.name}}</span><span class="tt-v mono">${{val}}</span></div>`;
    }}).join("");
    tt.innerHTML = `<div class="tt-date mono">${{dates[hi]}}</div>` + rows;
    positionTooltip(tt, x, yOf(lines[0].arr[hi]), w, h);
  }} else {{
    tt.classList.remove("show");
  }}
}}

/* ===================== 3. REAL-TIME 60FPS THREE-BOARD SIMULATOR ===================== */
function computeSim() {{
  const raw = DATA.sim6;
  const st = S.simPeriod === "3y" ? Math.max(0, raw.d.findIndex(x => x >= "2023-10-01")) : 0;
  const d = raw.d.slice(st), n = d.length;
  const wm = S.simM / 100, ws = S.simS / 100, wc = Math.max(0, 100 - S.simM - S.simS) / 100;

  const norm = arr => {{ const sl = arr.slice(st), b0 = sl[0] || 1; return sl.map(v => v / b0); }};
  const mN = norm(raw.main), sN = norm(raw.star), cN = norm(raw.cyb);
  const bmM = norm(raw.bm_main), bmS = norm(raw.bm_star), bmC = norm(raw.bm_cyb);

  // Portfolio blended curve (rebalanced across waves approximation from real single-board NAVs)
  const nav = [], bm = [];
  for (let i = 0; i < n; i++) {{
    nav.push(wm * mN[i] + ws * sN[i] + wc * cN[i]);
    bm.push(wm * bmM[i] + ws * bmS[i] + wc * bmC[i]);
  }}
  let pk = 0, mdd = 0;
  for (const v of nav) {{ if (v > pk) pk = v; const dd = v / pk - 1; if (dd < mdd) mdd = dd; }}
  let bpk = 0, bmdd = 0;
  for (const v of bm) {{ if (v > bpk) bpk = v; const dd = v / bpk - 1; if (dd < bmdd) bmdd = dd; }}
  const yrs = S.simPeriod === "3y" ? 3.25 : 6.0;
  const tot = (nav[n - 1] - 1) * 100;
  const cagr = (Math.pow(nav[n - 1], 1 / yrs) - 1) * 100;
  const bmTot = (bm[n - 1] - 1) * 100;
  return {{ d, nav, bm, tot, cagr, mdd: mdd * 100, bmTot, bmdd: bmdd * 100, excess: tot - bmTot }};
}}

function renderSimulator() {{
  const wc = Math.max(0, 100 - S.simM - S.simS);
  $("sl-main").value = S.simM; $("sl-star").value = S.simS;
  $("lbl-wm").textContent = S.simM + "%";
  $("lbl-ws").textContent = S.simS + "%";
  $("lbl-wc").textContent = wc + "%";
  $("bar-wm").style.width = S.simM + "%";
  $("bar-ws").style.width = S.simS + "%";
  $("bar-wc").style.width = wc + "%";

  const sim = computeSim();
  $("sim-metrics").innerHTML = `
    <div class="metric-mini"><div class="muted" style="font-size:11px;">策略总收益</div><div class="mono pos" style="font-size:17px;font-weight:700;">+${{sim.tot.toFixed(1)}}%</div></div>
    <div class="metric-mini"><div class="muted" style="font-size:11px;">年化收益</div><div class="mono accent" style="font-size:17px;font-weight:700;">+${{sim.cagr.toFixed(2)}}%</div></div>
    <div class="metric-mini"><div class="muted" style="font-size:11px;">最大回撤</div><div class="mono" style="font-size:17px;font-weight:700;">${{sim.mdd.toFixed(1)}}%</div></div>
    <div class="metric-mini"><div class="muted" style="font-size:11px;">超额收益(vs持有)</div><div class="mono pos" style="font-size:17px;font-weight:700;">${{sim.excess >= 0 ? "+" : ""}}${{sim.excess.toFixed(1)}}%</div></div>
  `;

  const cv = $("cv-sim"), tt = $("tt-sim");
  const {{ ctx, w, h }} = setupCv(cv, 240);
  const pad = {{ l: 46, r: 14, t: 14, b: 26 }};
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
  const n = sim.d.length;
  const muted = css("--ink-2"), lineC = css("--line"), c1 = css("--c-main"), surfC = css("--surface");

  const ymin = Math.max(0.4, Math.min(...sim.nav, ...sim.bm) * 0.94);
  const ymax = Math.max(...sim.nav, ...sim.bm) * 1.06;
  const xOf = i => pad.l + (i / Math.max(1, n - 1)) * pw;
  const yOf = v => pad.t + (1 - (v - ymin) / (ymax - ymin || 1)) * ph;

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  for (let k = 0; k <= 3; k++) {{
    const v = ymin + (ymax - ymin) * k / 3, y = yOf(v);
    ctx.strokeStyle = lineC; ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(v.toFixed(2), pad.l - 6, y);
  }}

  // Gradient fill under custom strategy
  const grad = ctx.createLinearGradient(0, pad.t, 0, h - pad.b);
  grad.addColorStop(0, css("--c-main")); grad.addColorStop(1, "transparent");
  ctx.save(); ctx.fillStyle = grad; ctx.globalAlpha = 0.14;
  ctx.beginPath(); ctx.moveTo(xOf(0), h - pad.b);
  sim.nav.forEach((v, i) => ctx.lineTo(xOf(i), yOf(v)));
  ctx.lineTo(xOf(n - 1), h - pad.b); ctx.closePath(); ctx.fill(); ctx.restore();

  // Benchmark line
  ctx.save(); ctx.strokeStyle = css("--ink-3"); ctx.lineWidth = 1.4; ctx.setLineDash([4, 4]);
  ctx.beginPath(); sim.bm.forEach((v, i) => i ? ctx.lineTo(xOf(i), yOf(v)) : ctx.moveTo(xOf(i), yOf(v))); ctx.stroke(); ctx.restore();

  // Custom strategy line
  ctx.save(); ctx.strokeStyle = c1; ctx.lineWidth = 2.4; ctx.lineJoin = "round";
  ctx.beginPath(); sim.nav.forEach((v, i) => i ? ctx.lineTo(xOf(i), yOf(v)) : ctx.moveTo(xOf(i), yOf(v))); ctx.stroke(); ctx.restore();

  ctx.fillStyle = muted; ctx.textBaseline = "top";
  for (let k = 0; k <= 4; k++) {{
    const i = Math.round(k / 4 * (n - 1));
    ctx.textAlign = k === 0 ? "left" : (k === 4 ? "right" : "center");
    ctx.fillText(sim.d[i].slice(0, 7), xOf(i), h - pad.b + 6);
  }}

  if (S.simHi >= 0 && S.simHi < n) {{
    const hi = S.simHi, x = xOf(hi);
    ctx.save(); ctx.strokeStyle = muted; ctx.globalAlpha = 0.45; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, h - pad.b); ctx.stroke(); ctx.restore();
    [[sim.nav[hi], c1], [sim.bm[hi], css("--ink-3")]].forEach(([v, col]) => {{
      ctx.save(); ctx.fillStyle = col; ctx.strokeStyle = surfC; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(x, yOf(v), 4, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.restore();
    }});
    tt.innerHTML = `
      <div class="tt-date mono">${{sim.d[hi]}}</div>
      <div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:${{c1}}"></span>自选组合</span><span class="tt-v mono">${{((sim.nav[hi]-1)*100).toFixed(1)}}%</span></div>
      <div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:var(--ink-3)"></span>同权重持有</span><span class="tt-v mono">${{((sim.bm[hi]-1)*100).toFixed(1)}}%</span></div>`;
    positionTooltip(tt, x, yOf(sim.nav[hi]), w, h);
  }} else {{
    tt.classList.remove("show");
  }}
}}

/* ===================== 4. HOLDINGS & SYNCED FLOW CHARTS ===================== */
function drawHoldings() {{
  const {{ a, b }} = getSlice();
  const d = DATA.series.d.slice(a, b), n = d.length;
  const ntM = DATA.series.nt_m.slice(a, b), ntS = DATA.series.nt_s.slice(a, b), ntC = DATA.series.nt_c.slice(a, b);
  const ntT = DATA.series.nt.slice(a, b), dw = DATA.series.dw.slice(a, b), f40 = DATA.series.f40p.slice(a, b);
  const muted = css("--ink-2"), lineC = css("--line");
  const cM = css("--c-main"), cS = css("--c-star"), cC = css("--c-cyb"), cW = css("--warn");

  const cvH = $("cv-hold"), tt = $("tt-hold");
  const {{ ctx, w, h }} = setupCv(cvH, 250);
  const pad = {{ l: 54, r: 44, t: 14, b: 22 }};
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
  const hMax = Math.max(1000, ...ntT) * 1.12, wMax = Math.max(26, Math.max(...dw) * 1.25);
  const xOf = i => pad.l + (i / Math.max(1, n - 1)) * pw;
  const yH = v => pad.t + (1 - v / hMax) * ph, yW = v => pad.t + (1 - v / wMax) * ph;

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  for (let k = 0; k <= 3; k++) {{
    const v = hMax * k / 3, y = yH(v);
    ctx.strokeStyle = lineC; ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(Math.round(v) + "亿", pad.l - 6, y);
    ctx.textAlign = "left";
    ctx.fillText(Math.round(wMax * k / 3) + "%", w - pad.r + 6, y);
  }}

  const band = (lo, hi, col, al) => {{
    ctx.save(); ctx.fillStyle = col; ctx.globalAlpha = al; ctx.beginPath();
    for (let i = 0; i < n; i++) i ? ctx.lineTo(xOf(i), yH(hi[i])) : ctx.moveTo(xOf(i), yH(hi[i]));
    for (let i = n - 1; i >= 0; i--) ctx.lineTo(xOf(i), yH(lo[i]));
    ctx.closePath(); ctx.fill(); ctx.restore();
  }};
  const z = new Array(n).fill(0), s2 = ntM.map((v, i) => v + ntS[i]);
  band(z, ntM, cM, 0.25); band(ntM, s2, cS, 0.55); band(s2, ntT, cC, 0.65);

  ctx.save(); ctx.strokeStyle = cW; ctx.lineWidth = 2; ctx.setLineDash([4, 3]);
  ctx.beginPath(); dw.forEach((v, i) => i ? ctx.lineTo(xOf(i), yW(v)) : ctx.moveTo(xOf(i), yW(v))); ctx.stroke(); ctx.restore();

  // Bottom synced flow histogram
  const cvF = $("cv-flow");
  const {{ ctx: fctx, w: fw, h: fh }} = setupCv(cvF, 120);
  const fpad = {{ l: 54, r: 44, t: 8, b: 22 }};
  const fpw = fw - fpad.l - fpad.r, fph = fh - fpad.t - fpad.b;
  const fMin = Math.min(-55, Math.min(...f40) * 1.1), fMax = Math.max(40, Math.max(...f40) * 1.1);
  const fx = i => fpad.l + (i / Math.max(1, n - 1)) * fpw;
  const fy = v => fpad.t + (1 - (v - fMin) / (fMax - fMin || 1)) * fph;

  fctx.clearRect(0, 0, fw, fh);
  fctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";
  const posC = css("--pos"), negC = css("--neg");
  for (const lv of [-40, 0, 15, 60]) {{
    if (lv < fMin || lv > fMax) continue;
    const y = fy(lv);
    fctx.save(); fctx.strokeStyle = lv === 15 ? posC : lineC;
    if (lv === 15) fctx.setLineDash([3, 3]);
    fctx.beginPath(); fctx.moveTo(fpad.l, y); fctx.lineTo(fw - fpad.r, y); fctx.stroke(); fctx.restore();
    if (lv === 15) {{
      fctx.fillStyle = posC; fctx.textAlign = "left"; fctx.textBaseline = "middle";
      fctx.fillText("+15%", fw - fpad.r + 5, y);
    }} else {{
      fctx.fillStyle = muted; fctx.textAlign = "right"; fctx.textBaseline = "middle";
      fctx.fillText(lv + "%", fpad.l - 6, y);
    }}
  }}
  const bw = Math.max(2, fpw / n * 0.72), y0 = fy(0);
  for (let i = 0; i < n; i++) {{
    const v = f40[i], y = fy(v);
    fctx.fillStyle = v >= 15 ? posC : (v <= -8 ? negC : muted);
    fctx.globalAlpha = v >= 15 || v <= -8 ? 0.85 : 0.3;
    fctx.fillRect(fx(i) - bw / 2, Math.min(y, y0), bw, Math.max(1, Math.abs(y - y0)));
  }}
  fctx.globalAlpha = 1;

  fctx.fillStyle = muted; fctx.textBaseline = "top";
  for (let k = 0; k <= 5; k++) {{
    const i = Math.round(k / 5 * (n - 1));
    fctx.textAlign = k === 0 ? "left" : (k === 5 ? "right" : "center");
    fctx.fillText(d[i].slice(0, 7), fx(i), fh - fpad.b + 5);
  }}

  if (S.holdHi >= 0 && S.holdHi < n) {{
    const hi = S.holdHi, x = xOf(hi);
    [ [ctx, pad.t, h - pad.b], [fctx, fpad.t, fh - fpad.b] ].forEach(([c, t0, b0]) => {{
      c.save(); c.strokeStyle = muted; c.globalAlpha = 0.55; c.setLineDash([3, 3]);
      c.beginPath(); c.moveTo(x, t0); c.lineTo(x, b0); c.stroke(); c.restore();
    }});
    tt.innerHTML = `
      <div class="tt-date mono">${{d[hi]}}</div>
      <div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:${{cM}}"></span>主板</span><span class="tt-v mono">${{ntM[hi].toFixed(0)}} 亿</span></div>
      <div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:${{cS}}"></span>科创</span><span class="tt-v mono">${{ntS[hi].toFixed(0)}} 亿</span></div>
      <div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:${{cC}}"></span>创业</span><span class="tt-v mono">${{ntC[hi].toFixed(0)}} 亿</span></div>
      <div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:${{cW}}"></span>双创权重</span><span class="tt-v mono">${{dw[hi].toFixed(1)}}%</span></div>
      <div class="tt-row"><span class="tt-k">40日净流</span><span class="tt-v mono ${{f40[hi] >= 0 ? "pos" : "neg"}}">${{f40[hi] >= 0 ? "+" : ""}}${{f40[hi].toFixed(1)}}%</span></div>`;
    positionTooltip(tt, x, yH(ntT[hi]), w, h);
  }} else {{
    tt.classList.remove("show");
  }}
}}

function renderEtfTable() {{
  let rows = DATA.multiBoard15.slice();
  if (S.etfFlt === "huijin") rows = rows.filter(r => r.signal_weight > 0);
  else if (S.etfFlt !== "all") rows = rows.filter(r => r.board.startsWith(S.etfFlt));
  const {{ col, asc }} = S.etfSort;
  rows.sort((a, b) => asc ? ((a[col] || 0) - (b[col] || 0)) : ((b[col] || 0) - (a[col] || 0)));
  const maxAum = Math.max(...DATA.multiBoard15.map(r => r.aum_yi));
  const maxQ4 = Math.max(...DATA.multiBoard15.map(r => Math.abs(r.flow_q4_yi || 0)));

  $("tbl-etf").innerHTML = rows.map(r => {{
    const bd = r.board.replace("(沪市)","").replace("(深市)","");
    const bdCol = bd === "科创板" ? "var(--c-star)" : (bd === "创业板" ? "var(--c-cyb)" : "var(--c-main)");
    const wAum = (r.aum_yi / maxAum * 72).toFixed(0);
    const wQ4 = (Math.abs(r.flow_q4_yi || 0) / maxQ4 * 72).toFixed(0);
    return `
      <tr style="${{r.signal_weight === 0 ? "opacity:.5" : ""}}">
        <td><span class="chip-dot" style="display:inline-block;background:${{bdCol}};margin-right:7px;"></span><span class="mono" style="font-weight:600;">${{r.code}}</span> <span class="muted">${{r.name}}</span></td>
        <td class="mono ${{r.huijin_ratio_2025_pct === 0 ? "neg" : ""}}">${{r.huijin_ratio_2025_pct.toFixed(1)}}%</td>
        <td class="mono ${{r.signal_weight > 0 ? "accent" : "muted"}}" style="font-weight:600;">${{r.signal_weight.toFixed(2)}}</td>
        <td class="mono bar-cell"><span class="bar-bg" style="background:var(--c-main);width:${{wAum}}%"></span>${{r.aum_yi.toFixed(0)}}</td>
        <td class="mono pos bar-cell" style="font-weight:600;"><span class="bar-bg" style="background:var(--pos);width:${{wQ4}}%"></span>${{r.flow_q4_yi != null ? "+" + r.flow_q4_yi.toFixed(0) + "亿" : "—"}}</td>
      </tr>`;
  }}).join("");

  $("tbl-cal").innerHTML = DATA.calibration.map(r => `
    <tr>
      <td class="mono">${{r.benchmark_date}}</td>
      <td class="mono">${{r.nt_main_yi.toFixed(0)}}</td>
      <td class="mono" style="color:var(--c-star)">${{r.nt_star_yi.toFixed(0)}}</td>
      <td class="mono" style="color:var(--c-cyb)">${{r.nt_chinext_yi.toFixed(0)}}</td>
      <td class="mono accent" style="font-weight:600;">${{r.dual_weight_pct.toFixed(1)}}%</td>
      <td class="mono" style="font-weight:600;">${{r.est_nt_holdings_yi.toFixed(0)}}</td>
      <td class="mono muted">${{r.official_huijin_yi.toFixed(0)}}</td>
    </tr>`).join("");
}}

/* ===================== 5. WAVES BAR CHART + TABLE ===================== */
function renderWaves() {{
  const rows = DATA.waves[S.waveKey] || [];
  const cv = $("cv-waves"), tt = $("tt-waves");
  const {{ ctx, w, h }} = setupCv(cv, 210);
  const pad = {{ l: 46, r: 16, t: 18, b: 30 }};
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
  const muted = css("--ink-2"), lineC = css("--line"), posC = css("--pos"), negC = css("--neg"), warnC = css("--warn");

  const vals = rows.flatMap(r => [r.ret, r.pk]);
  const vmin = Math.min(-12, Math.min(...vals) * 1.18);
  const vmax = Math.max(20, Math.max(...vals) * 1.15);
  const yOf = v => pad.t + (1 - (v - vmin) / (vmax - vmin || 1)) * ph;
  const y0 = yOf(0);

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";

  for (const lv of [-10, 0, 15, 30, 45]) {{
    if (lv < vmin || lv > vmax) continue;
    const y = yOf(lv);
    ctx.strokeStyle = lv === 0 ? muted : lineC; ctx.globalAlpha = lv === 0 ? 0.5 : 1;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.globalAlpha = 1; ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText((lv > 0 ? "+" : "") + lv + "%", pad.l - 6, y);
  }}

  const slot = pw / Math.max(1, rows.length), bw = Math.min(44, slot * 0.52);
  rows.forEach((r, i) => {{
    const cx = pad.l + slot * (i + 0.5), y = yOf(r.ret), yPk = yOf(r.pk);
    const col = r.st === "OPEN" ? warnC : (r.ret >= 0 ? posC : negC);
    // Peak stem
    if (r.pk > Math.max(0, r.ret) + 1) {{
      ctx.save(); ctx.strokeStyle = col; ctx.globalAlpha = 0.4; ctx.setLineDash([2, 2]);
      ctx.beginPath(); ctx.moveTo(cx, y); ctx.lineTo(cx, yPk); ctx.stroke();
      ctx.fillStyle = col; ctx.beginPath(); ctx.arc(cx, yPk, 2.5, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    }}
    // Rounded bar
    ctx.save();
    ctx.fillStyle = col; ctx.globalAlpha = S.waveHi === i ? 1 : 0.82;
    const top = Math.min(y, y0), bh = Math.max(3, Math.abs(y - y0));
    ctx.beginPath(); ctx.roundRect(cx - bw / 2, top, bw, bh, 5); ctx.fill(); ctx.restore();

    ctx.fillStyle = muted; ctx.textAlign = "center"; ctx.textBaseline = "top";
    ctx.fillText(r.in.slice(0, 7), cx, h - pad.b + 8);
  }});

  if (S.waveHi >= 0 && S.waveHi < rows.length) {{
    const r = rows[S.waveHi], cx = pad.l + slot * (S.waveHi + 0.5);
    tt.innerHTML = `
      <div class="tt-date mono">#${{r.id}} · ${{r.in}} → ${{r.out}}</div>
      <div class="tt-row"><span class="tt-k">收益 / 峰值</span><span class="tt-v mono ${{r.ret >= 0 ? "pos" : "neg"}}">${{r.ret >= 0 ? "+" : ""}}${{r.ret.toFixed(2)}}% / +${{r.pk.toFixed(1)}}%</span></div>
      <div class="tt-row"><span class="tt-k">持仓 / 批数</span><span class="tt-v mono">${{r.d}}天 · ${{r.b}}批</span></div>
      <div class="tt-row"><span class="tt-k">退出</span><span class="tt-v">${{r.rs}}</span></div>`;
    positionTooltip(tt, cx, yOf(r.ret), w, h);
  }} else {{
    tt.classList.remove("show");
  }}

  $("tbl-waves").innerHTML = rows.map((r, i) => {{
    const badge = r.st === "OPEN" ? `<span class="pill-tag pill-warn">在途</span>` : (r.ret > 0 ? `<span class="pill-tag pill-pos">盈</span>` : `<span class="pill-tag pill-neg">亏</span>`);
    return `
      <tr data-wi="${{i}}" class="${{S.waveHi === i ? "hi" : ""}}">
        <td class="mono muted">${{r.id}}</td>
        <td class="mono">${{r.in}} → ${{r.out}}</td>
        <td class="mono muted">${{r.d}}d</td>
        <td class="mono">${{r.b}}批</td>
        <td class="mono muted">${{r.etf}}</td>
        <td class="mono muted">+${{r.pk.toFixed(1)}}%</td>
        <td class="mono ${{r.ret >= 0 ? "pos" : "neg"}}" style="font-weight:700;">${{r.ret >= 0 ? "+" : ""}}${{r.ret.toFixed(2)}}%</td>
        <td>${{badge}}</td>
      </tr>`;
  }}).join("");

  $("tbl-waves").querySelectorAll("tr").forEach(tr => {{
    tr.addEventListener("mouseenter", () => {{ S.waveHi = Number(tr.dataset.wi); renderWaves(); }});
    tr.addEventListener("mouseleave", () => {{ S.waveHi = -1; renderWaves(); }});
  }});
}}

/* ===================== 6. VERIFY (ABLATION + HEATMAP + LEADERBOARD) ===================== */
function renderBatch() {{
  const rows = S.batchPeriod === "12y" ? DATA.batchAblation : DATA.batchAblation6y;
  const cv = $("cv-batch"), tt = $("tt-batch");
  const {{ ctx, w, h }} = setupCv(cv, 215);
  const pad = {{ l: 44, r: 12, t: 18, b: 28 }};
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
  const muted = css("--ink-2"), lineC = css("--line"), c1 = css("--c-main"), c2 = css("--pos");
  const maxV = Math.max(100, ...rows.map(r => Math.max(r.total_ret_mmf_pct, r.win_rate_pct))) * 1.15;
  const yOf = v => pad.t + (1 - v / maxV) * ph;

  ctx.clearRect(0, 0, w, h);
  ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";
  for (let k = 0; k <= 3; k++) {{
    const lv = Math.round(maxV * k / 3), y = yOf(lv);
    ctx.strokeStyle = lineC; ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.fillStyle = muted; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(lv + "%", pad.l - 6, y);
  }}
  const slot = pw / rows.length, bw = Math.min(26, slot * 0.30);
  rows.forEach((r, i) => {{
    const cx = pad.l + slot * (i + 0.5);
    const y1 = yOf(r.total_ret_mmf_pct), y2 = yOf(r.win_rate_pct);
    ctx.save(); ctx.globalAlpha = (S.batchHi === i || i === 3) ? 1 : 0.78;
    ctx.fillStyle = c1; ctx.beginPath(); ctx.roundRect(cx - bw - 2, y1, bw, yOf(0) - y1, [5, 5, 0, 0]); ctx.fill();
    ctx.fillStyle = c2; ctx.beginPath(); ctx.roundRect(cx + 2, y2, bw, yOf(0) - y2, [5, 5, 0, 0]); ctx.fill();
    ctx.restore();
    ctx.fillStyle = muted; ctx.textAlign = "center"; ctx.textBaseline = "top";
    ctx.fillText(r.batches.split(" ")[0], cx, h - pad.b + 7);
  }});
  if (S.batchHi >= 0 && S.batchHi < rows.length) {{
    const r = rows[S.batchHi], cx = pad.l + slot * (S.batchHi + 0.5);
    tt.innerHTML = `
      <div class="tt-date">${{r.batches}}</div>
      <div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:${{c1}}"></span>总收益</span><span class="tt-v mono">+${{r.total_ret_mmf_pct.toFixed(1)}}%</span></div>
      <div class="tt-row"><span class="tt-k"><span class="chip-dot" style="background:${{c2}}"></span>胜率</span><span class="tt-v mono">${{r.win_rate_pct.toFixed(1)}}%</span></div>
      <div class="tt-row"><span class="tt-k">最大回撤 / 夏普</span><span class="tt-v mono">${{r.max_dd_pct.toFixed(1)}}% / ${{r.sharpe.toFixed(2)}}</span></div>`;
    positionTooltip(tt, cx, yOf(r.total_ret_mmf_pct), w, h);
  }} else tt.classList.remove("show");

  $("tbl-batch").innerHTML = rows.map((r, i) => `
    <tr class="${{i === 3 ? "hl" : ""}}">
      <td style="font-weight:${{i === 3 ? 700 : 500}}">${{r.batches.split(" ")[0]}}</td>
      <td class="mono pos">${{r.win_rate_pct.toFixed(1)}}%</td>
      <td class="mono" style="font-weight:600;">+${{r.total_ret_mmf_pct.toFixed(1)}}%</td>
      <td class="mono">${{r.max_dd_pct.toFixed(1)}}%</td>
      <td class="mono">${{r.sharpe.toFixed(2)}}</td>
    </tr>`).join("");
}}

function renderHeatmap() {{
  const m = S.hmMetric;
  const specs = {{
    entry: {{
      rows: DATA.sensitivity || [],
      rKey: "flow_40d_pct", cKey: "min_dd_250d",
      rVals: ["10%","12%","15%","18%","22%"], cVals: ["-10%","-12%","-14%","-18%"],
      rFmt: v => "≥" + v, cFmt: v => "≤" + v, core: "15%|-12%",
      lbl: r => `入场 ≥${{r.flow_40d_pct}} / 回撤 ≤${{r.min_dd_250d}}`,
    }},
    tp: {{
      rows: DATA.exitSensTp || [],
      rKey: "partial_tp_pct", cKey: "trailing_stop_dd",
      rVals: ["无分批止盈","+20%","+25%","+30%","+35%"], cVals: ["-8%","-10%","-12%","-15%"],
      rFmt: v => v === "无分批止盈" ? "无止盈" : v, cFmt: v => v, core: "+25%|-12%",
      lbl: r => `止盈 ${{r.partial_tp_pct}} / 移动回撤 ${{r.trailing_stop_dd}}`,
    }},
    ctrl: {{
      rows: DATA.exitSensCtrl || [],
      rKey: "nt_sell_flow_20d_pct", cKey: "dip_accelerate_pct",
      rVals: ["-5%","-8%","-10%","-12%"], cVals: ["-3.0%","-4.5%","-6.0%","-8.0%"],
      rFmt: v => "卖" + v, cFmt: v => "加" + v, core: "-8%|-4.5%",
      lbl: r => `减持 ≤${{r.nt_sell_flow_20d_pct}} / 逢低加速 ${{r.dip_accelerate_pct}}`,
    }},
  }};
  const sp = specs[S.hmGrid] || specs.entry;
  const map = {{}}; sp.rows.forEach(r => {{ map[r[sp.rKey] + "|" + r[sp.cKey]] = r; }});
  const vals = sp.rows.map(r => r[m]);
  const vmin = Math.min(...vals), vmax = Math.max(...vals);

  let html = `<div class="hm-grid"><div></div>` + sp.cVals.map(c => `<div class="hm-head mono">${{sp.cFmt(c)}}</div>`).join("");
  for (const rv of sp.rVals) {{
    html += `<div class="hm-row-lbl mono">${{sp.rFmt(rv)}}</div>`;
    for (const cv of sp.cVals) {{
      const k = rv + "|" + cv, r = map[k];
      if (!r) {{ html += `<div></div>`; continue; }}
      const v = r[m];
      const norm = vmax === vmin ? 0.5 : (v - vmin) / (vmax - vmin);
      const pct = Math.round(12 + norm * 32);
      const disp = m === "sharpe" ? v.toFixed(2) : (m === "cagr_mmf_pct" ? "+" + v.toFixed(1) + "%" : v.toFixed(1) + "%");
      html += `<div class="hm-cell mono ${{k === sp.core ? "core" : ""}}" data-hk="${{k}}" style="background:color-mix(in srgb, var(--pos) ${{pct}}%, var(--surface-2));">
        <div style="font-weight:700;font-size:12px;">${{disp}}</div>
        <div class="muted" style="font-size:11px;">${{r.waves}}波</div>
      </div>`;
    }}
  }}
  html += `</div>`;
  $("hm-wrap").innerHTML = html;

  const updateDetail = k => {{
    const r = map[k] || map[sp.core];
    if (!r) return;
    $("hm-detail").innerHTML = `
      <span><strong>${{sp.lbl(r)}}</strong></span>
      <span>胜率 <strong class="pos">${{r.win_rate_pct.toFixed(1)}}%</strong></span>
      <span>年化 <strong class="accent">+${{r.cagr_mmf_pct.toFixed(2)}}%</strong></span>
      <span>回撤 <strong>${{r.max_dd_pct.toFixed(1)}}%</strong></span>
      <span>夏普 <strong>${{r.sharpe.toFixed(2)}}</strong></span>`;
  }};
  if (!map[S.hmHoverKey]) S.hmHoverKey = sp.core;
  updateDetail(S.hmHoverKey);
  $("hm-wrap").querySelectorAll(".hm-cell").forEach(el => {{
    el.addEventListener("mouseenter", () => {{ S.hmHoverKey = el.dataset.hk; updateDetail(S.hmHoverKey); }});
    el.addEventListener("click", () => {{ S.hmHoverKey = el.dataset.hk; updateDetail(S.hmHoverKey); }});
  }});
}}

function renderStrats() {{
  const isFull = S.period === "full";
  let rows = (isFull ? DATA.summaryFull : DATA.summaryModern).map((r, idx) => ({{
    idx, name: r["策略名称"].replace(/^S(\\d)_/, "S$1 · "),
    waves: isFull ? r["已完结波段"] : r["完结/总波段"],
    wr: isFull ? r["波段胜率%"] : r["完结胜率%"],
    tot: isFull ? r["总收益(含2%货基)%"] : r["总收益(含货基)%"],
    cagr: r["年化(含货基)%"], cagr0: r["年化(0%现金)%"],
    mdd: r["最大回撤%"], sh: r["夏普"], pos: r["平均仓位%"]
  }}));
  if (S.stratSort.col) {{
    const {{ col, asc }} = S.stratSort;
    rows.sort((a, b) => asc ? ((a[col] ?? -99) - (b[col] ?? -99)) : ((b[col] ?? -99) - (a[col] ?? -99)));
  }}
  const maxTot = Math.max(...rows.map(r => Math.max(1, r.tot)));
  $("tbl-strats").innerHTML = rows.map(r => `
    <tr class="${{r.idx === 0 ? "hl" : ""}}">
      <td style="font-weight:${{r.idx === 0 ? 700 : 500}}">${{r.name}}</td>
      <td class="mono muted">${{r.waves}}</td>
      <td class="mono pos">${{r.wr.toFixed(1)}}%</td>
      <td class="mono bar-cell" style="font-weight:700;"><span class="bar-bg" style="background:var(--c-main);width:${{(Math.max(0,r.tot)/maxTot*72).toFixed(0)}}%"></span>+${{r.tot.toFixed(1)}}%</td>
      <td class="mono">+${{r.cagr.toFixed(2)}}%</td>
      <td class="mono muted">+${{r.cagr0.toFixed(2)}}%</td>
      <td class="mono ${{r.mdd < -30 ? "neg" : ""}}">${{r.mdd.toFixed(1)}}%</td>
      <td class="mono">${{r.sh != null ? r.sh.toFixed(2) : "—"}}</td>
      <td class="mono muted">${{r.pos.toFixed(0)}}%</td>
    </tr>`).join("");
}}

/* ===================== 7. INTERACTIVE BATCH PLANNER ===================== */
function getPlanLegs() {{
  if (S.planMode === "core") return [{{ c:"510300", n:"沪深300", w:0.60, col:"var(--c-main)" }}, {{ c:"588080", n:"科创50", w:0.20, col:"var(--c-star)" }}, {{ c:"159915", n:"创业板", w:0.20, col:"var(--c-cyb)" }}];
  if (S.planMode === "eq3") return [{{ c:"510300", n:"沪深300", w:1/3, col:"var(--c-main)" }}, {{ c:"588080", n:"科创50", w:1/3, col:"var(--c-star)" }}, {{ c:"159915", n:"创业板", w:1/3, col:"var(--c-cyb)" }}];
  if (S.planMode === "dual") return [{{ c:"588080", n:"科创50", w:0.50, col:"var(--c-star)" }}, {{ c:"159915", n:"创业板", w:0.50, col:"var(--c-cyb)" }}];
  const wc = Math.max(0, 100 - S.simM - S.simS);
  return [
    {{ c:"510300", n:"沪深300", w:S.simM/100, col:"var(--c-main)" }},
    {{ c:"588080", n:"科创50", w:S.simS/100, col:"var(--c-star)" }},
    {{ c:"159915", n:"创业板", w:wc/100, col:"var(--c-cyb)" }}
  ].filter(x => x.w > 0);
}}

function renderPlanner() {{
  const cap = S.planCap, nb = S.planBatches, per = cap / nb;
  const px = {{ "510300": DATA.live.p510300_close, "588080": DATA.live.p588080_close, "159915": DATA.live.p159915_close }};
  const legs = getPlanLegs();
  const grid = $("step-grid");
  grid.style.gridTemplateColumns = window.innerWidth <= 600 ? "1fr" : `repeat(auto-fit, minmax(225px, 1fr))`;

  const cards = [];
  for (let i = 1; i <= nb; i++) {{
    const key = `${{nb}}-${{i}}`;
    const isDone = !!S.doneBatches[key];
    const mult = Math.pow(0.955, i - 1);
    const trig = i === 1 ? "信号确认次日开盘" : `满10日 或 回调 -4.5%`;
    const rows = legs.map(lg => {{
      const amt = per * lg.w, sh = Math.floor(amt / (px[lg.c] * mult) / 100) * 100;
      return `<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:12px;">
        <span style="display:inline-flex;align-items:center;gap:5px;white-space:nowrap;"><span class="chip-dot" style="background:${{lg.col}}"></span><span class="mono">${{lg.c}}</span></span>
        <span class="mono" style="text-align:right;white-space:nowrap;"><strong style="font-weight:600;">¥${{Math.round(amt).toLocaleString("zh-CN")}}</strong> <span class="muted" style="font-size:11px;">${{sh.toLocaleString()}}份</span></span>
      </div>`;
    }}).join("");
    cards.push(`
      <div class="step-card ${{isDone ? "done" : ""}}">
        <div class="step-top">
          <span style="font-weight:700;">第 ${{i}} 批 · ${{Math.round(100/nb)}}%</span>
          <button class="chk-btn" data-bk="${{key}}" title="标记已完成">${{isDone ? "✓" : ""}}</button>
        </div>
        <div class="mono accent" style="font-size:18px;font-weight:700;">¥${{Math.round(per).toLocaleString("zh-CN")}}</div>
        <div class="pill-tag" style="align-self:flex-start;">${{trig}}</div>
        <div style="display:flex;flex-direction:column;gap:6px;padding-top:4px;border-top:1px solid var(--line);">${{rows}}</div>
      </div>`);
  }}
  grid.innerHTML = cards.join("");
  grid.querySelectorAll(".chk-btn").forEach(b => b.addEventListener("click", () => {{
    const k = b.dataset.bk;
    S.doneBatches[k] = !S.doneBatches[k];
    try {{ localStorage.setItem("nt_done_batches", JSON.stringify(S.doneBatches)); }} catch {{}}
    renderPlanner();
  }}));
}}

/* ===================== WIRE INTERACTIONS ===================== */
function renderActiveTab() {{
  renderKPIs();
  if (S.tab === "overview") {{ renderLegendChips(); drawHero(); renderSimulator(); }}
  if (S.tab === "holdings") {{ drawHoldings(); renderEtfTable(); }}
  if (S.tab === "waves") {{ renderWaves(); }}
  if (S.tab === "verify") {{ renderBatch(); renderHeatmap(); renderStrats(); }}
  if (S.tab === "planner") {{ renderPlanner(); }}
}}

// Tabs
document.querySelectorAll("[data-tab]").forEach(btn => btn.addEventListener("click", () => {{
  S.tab = btn.dataset.tab;
  document.querySelectorAll("[data-tab]").forEach(b => b.setAttribute("aria-selected", b === btn ? "true" : "false"));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.add("hidden"));
  $("panel-" + S.tab).classList.remove("hidden");
  requestAnimationFrame(renderActiveTab);
}}));

// Global toggles
const togglePair = (id1, id2, fn1, fn2) => {{
  $(id1).addEventListener("click", () => {{ $(id1).setAttribute("aria-pressed","true"); $(id2).setAttribute("aria-pressed","false"); fn1(); }});
  $(id2).addEventListener("click", () => {{ $(id1).setAttribute("aria-pressed","false"); $(id2).setAttribute("aria-pressed","true"); fn2(); }});
}};
togglePair("g-12y", "g-3y", () => {{ S.period="full"; S.heroHi=-1; S.holdHi=-1; renderActiveTab(); }}, () => {{ S.period="modern"; S.heroHi=-1; S.holdHi=-1; renderActiveTab(); }});
togglePair("g-mmf", "g-zero", () => {{ S.cash="mmf"; renderKPIs(); }}, () => {{ S.cash="zero"; renderKPIs(); }});
togglePair("sim-6y", "sim-3y", () => {{ S.simPeriod="6y"; S.simHi=-1; renderSimulator(); }}, () => {{ S.simPeriod="3y"; S.simHi=-1; renderSimulator(); }});
togglePair("b-12y", "b-6y", () => {{ S.batchPeriod="12y"; S.batchHi=-1; renderBatch(); }}, () => {{ S.batchPeriod="6y"; S.batchHi=-1; renderBatch(); }});

// Overview chart mode
document.querySelectorAll(".ov-mode").forEach(btn => btn.addEventListener("click", () => {{
  S.ovMode = btn.dataset.mode; S.heroHi = -1;
  document.querySelectorAll(".ov-mode").forEach(b => b.setAttribute("aria-pressed", b === btn ? "true" : "false"));
  renderLegendChips(); drawHero();
}}));

// Simulator sliders & presets
$("sl-main").addEventListener("input", e => {{
  S.simM = Number(e.target.value);
  if (S.simM + S.simS > 100) S.simS = 100 - S.simM;
  renderSimulator();
}});
$("sl-star").addEventListener("input", e => {{
  S.simS = Number(e.target.value);
  if (S.simM + S.simS > 100) S.simM = 100 - S.simS;
  renderSimulator();
}});
document.querySelectorAll(".sim-preset").forEach(b => b.addEventListener("click", () => {{
  S.simM = Number(b.dataset.m); S.simS = Number(b.dataset.s); renderSimulator();
}}));

// Holdings filters & sorting
$("etf-filters").querySelectorAll("button").forEach(b => b.addEventListener("click", () => {{
  S.etfFlt = b.dataset.flt;
  $("etf-filters").querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
  renderEtfTable();
}}));
document.querySelectorAll("[data-esort]").forEach(th => th.addEventListener("click", () => {{
  const c = th.dataset.esort;
  S.etfSort = S.etfSort.col === c ? {{ col: c, asc: !S.etfSort.asc }} : {{ col: c, asc: false }};
  renderEtfTable();
}}));

// Waves selector
document.querySelectorAll(".w-sel").forEach(b => b.addEventListener("click", () => {{
  S.waveKey = b.dataset.wk; S.waveHi = -1;
  document.querySelectorAll(".w-sel").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
  renderWaves();
}}));

// Verify heatmap grid, metric & strategy sort
document.querySelectorAll(".hm-g").forEach(b => b.addEventListener("click", () => {{
  S.hmGrid = b.dataset.g; S.hmHoverKey = "";
  document.querySelectorAll(".hm-g").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
  renderHeatmap();
}}));
document.querySelectorAll(".hm-m").forEach(b => b.addEventListener("click", () => {{
  S.hmMetric = b.dataset.m;
  document.querySelectorAll(".hm-m").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
  renderHeatmap();
}}));
document.querySelectorAll("[data-ssort]").forEach(th => th.addEventListener("click", () => {{
  const c = th.dataset.ssort;
  S.stratSort = S.stratSort.col === c ? {{ col: c, asc: !S.stratSort.asc }} : {{ col: c, asc: false }};
  renderStrats();
}}));

// Planner controls & Copy
document.querySelectorAll(".p-mode").forEach(b => b.addEventListener("click", () => {{
  S.planMode = b.dataset.pm;
  document.querySelectorAll(".p-mode").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
  renderPlanner();
}}));
document.querySelectorAll(".p-nb").forEach(b => b.addEventListener("click", () => {{
  S.planBatches = Number(b.dataset.nb);
  document.querySelectorAll(".p-nb").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
  renderPlanner();
}}));
const syncCap = v => {{ S.planCap = Math.max(10000, Number(v) || 500000); $("in-cap").value = S.planCap; $("sl-cap").value = Math.min(3000000, S.planCap); renderPlanner(); }};
$("in-cap").addEventListener("input", e => syncCap(e.target.value));
$("sl-cap").addEventListener("input", e => syncCap(e.target.value));
document.querySelectorAll(".cap-q").forEach(b => b.addEventListener("click", () => syncCap(b.dataset.v)));
$("btn-copy").addEventListener("click", () => {{
  const legs = getPlanLegs(), per = S.planCap / S.planBatches;
  const txt = `国家队三板宽基建仓计划 (总额 ¥${{S.planCap.toLocaleString("zh-CN")}} · 分${{S.planBatches}}批)\\n` +
    legs.map(l => `- ${{l.c}} ${{l.n}} (${{Math.round(l.w*100)}}%): 每批 ¥${{Math.round(per*l.w).toLocaleString("zh-CN")}}`).join("\\n");
  if (navigator.clipboard) navigator.clipboard.writeText(txt);
  const t = $("toast"); t.classList.add("show"); setTimeout(() => t.classList.remove("show"), 1800);
}});

// Live Snapshot Modal
$("btn-live-modal").addEventListener("click", () => $("live-modal").classList.remove("hidden"));
$("btn-close-modal").addEventListener("click", () => $("live-modal").classList.add("hidden"));
$("live-modal").addEventListener("click", e => {{ if (e.target.id === "live-modal") $("live-modal").classList.add("hidden"); }});

// Pointer + Touch hover helpers
function bindPointer(cvId, padL, padR, getLen, setHi, drawFn) {{
  const cv = $(cvId);
  const handle = clientX => {{
    const rect = cv.getBoundingClientRect();
    const f = Math.max(0, Math.min(1, (clientX - rect.left - padL) / Math.max(1, rect.width - padL - padR)));
    setHi(Math.round(f * Math.max(0, getLen() - 1)));
    drawFn();
  }};
  cv.addEventListener("mousemove", e => handle(e.clientX));
  cv.addEventListener("touchmove", e => {{ if (e.touches[0]) handle(e.touches[0].clientX); }}, {{ passive: true }});
  cv.addEventListener("mouseleave", () => {{ setHi(-1); drawFn(); }});
  cv.addEventListener("touchend", () => {{ setHi(-1); drawFn(); }});
}}
bindPointer("cv-hero", 50, 16, () => S.ovMode === "pk" ? (S.period === "modern" ? DATA.mbSeries.d.length - Math.max(0, DATA.mbSeries.d.findIndex(x => x >= "2023-10-01")) : DATA.mbSeries.d.length) : (getSlice().b - getSlice().a), i => {{ S.heroHi = i; }}, drawHero);
bindPointer("cv-sim", 46, 14, () => computeSim().d.length, i => {{ S.simHi = i; }}, renderSimulator);
bindPointer("cv-hold", 54, 44, () => getSlice().b - getSlice().a, i => {{ S.holdHi = i; }}, drawHoldings);
bindPointer("cv-flow", 54, 44, () => getSlice().b - getSlice().a, i => {{ S.holdHi = i; }}, drawHoldings);
bindPointer("cv-waves", 46, 16, () => (DATA.waves[S.waveKey] || []).length, i => {{ S.waveHi = i; }}, renderWaves);
bindPointer("cv-batch", 44, 12, () => (S.batchPeriod === "12y" ? DATA.batchAblation : DATA.batchAblation6y).length, i => {{ S.batchHi = i; }}, renderBatch);

// Theme toggle (standalone site)
const tBtn = $("btn-theme");
if (tBtn) {{
  const applyTheme = dark => {{
    document.documentElement.classList.toggle("dark", dark);
    $("ic-sun").classList.toggle("hidden", !dark);
    $("ic-moon").classList.toggle("hidden", dark);
    window.dispatchEvent(new Event("themechange"));
  }};
  const saved = (() => {{ try {{ return localStorage.getItem("nt_theme"); }} catch {{ return null; }} }})();
  applyTheme(saved ? saved === "dark" : (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches));
  tBtn.addEventListener("click", () => {{
    const next = !document.documentElement.classList.contains("dark");
    try {{ localStorage.setItem("nt_theme", next ? "dark" : "light"); }} catch {{}}
    applyTheme(next);
  }});
}}

window.addEventListener("resize", () => requestAnimationFrame(renderActiveTab));
window.addEventListener("themechange", () => requestAnimationFrame(renderActiveTab));
renderActiveTab();
</script>
</body>
</html>
"""


def main():
    payload = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    DOCS_HTML.parent.mkdir(exist_ok=True)
    pub = build_html(payload, for_artifact=False)
    DOCS_HTML.write_text(pub, encoding="utf-8")
    (DOCS_HTML.parent / ".nojekyll").write_text("", encoding="utf-8")

    art = build_html(payload, for_artifact=True)
    ARTIFACT_HTML.write_text(art, encoding="utf-8")
    print(f"[DONE] Minimalist interactive UI built:")
    print(f"  - Public GitHub Pages site : {DOCS_HTML} ({len(pub):,} bytes, zero external CDNs)")
    print(f"  - Antigravity artifact     : {ARTIFACT_HTML} ({len(art):,} bytes)")


if __name__ == "__main__":
    main()
