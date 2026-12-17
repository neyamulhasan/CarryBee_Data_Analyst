"""Generate a self-contained interactive Plotly.js dashboard at docs/index.html for public GitHub Pages hosting."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "dashboard" / "dashboard_data.json"
OUT_HTML = ROOT / "docs" / "index.html"


def main() -> None:
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        raw_json = json.dumps(json.load(f))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CarryBee Express Ltd — Operations & Staffing Dashboard</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {{
      --navy: #0f172a;
      --slate: #1e293b;
      --amber: #f59e0b;
      --emerald: #10b981;
      --red: #dc2626;
      --blue: #2563eb;
      --bg: #f8fafc;
      --card: #ffffff;
      --border: #e2e8f0;
      --muted: #64748b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg);
      color: var(--navy);
    }}
    .layout {{ display: flex; min-height: 100vh; }}
    .sidebar {{
      width: 280px;
      flex-shrink: 0;
      background: #ffffff;
      border-right: 1px solid var(--border);
      padding: 20px 18px;
      position: sticky;
      top: 0;
      height: 100vh;
      overflow-y: auto;
    }}
    .sidebar h3 {{ margin: 0 0 14px 0; font-size: 1.05rem; color: var(--navy); border-bottom: 2px solid var(--amber); padding-bottom: 8px; }}
    .filter-group {{ margin-bottom: 16px; }}
    .filter-group label.grp-title {{ display: block; font-size: 0.78rem; font-weight: 700; text-transform: uppercase; color: #475569; margin-bottom: 6px; letter-spacing: 0.04em; }}
    .chk-list {{ display: flex; flex-direction: column; gap: 4px; font-size: 0.86rem; }}
    .chk-item {{ display: flex; align-items: center; gap: 6px; cursor: pointer; }}
    select, input[type="date"] {{
      width: 100%;
      padding: 7px 9px;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      font-size: 0.85rem;
      background: #fff;
    }}
    .date-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }}
    .main {{ flex: 1; padding: 20px 24px 40px 24px; max-width: 1500px; }}
    .banner {{
      background: linear-gradient(90deg, var(--navy) 0%, var(--slate) 100%);
      color: #fff;
      padding: 16px 22px;
      border-radius: 12px;
      border-left: 6px solid var(--amber);
      margin-bottom: 16px;
    }}
    .banner h1 {{ margin: 0; font-size: 1.4rem; }}
    .banner p {{ margin: 5px 0 0 0; font-size: 0.88rem; color: #cbd5e1; }}
    .kpi-grid-5 {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 12px; }}
    .kpi-grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 18px; }}
    .kpi-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-top: 4px solid var(--navy);
      border-radius: 10px;
      padding: 12px 14px;
      box-shadow: 0 1px 2px rgba(15,23,42,0.05);
    }}
    .kpi-card.alert {{ border-top-color: var(--red); background: #fef2f2; }}
    .kpi-card.warn {{ border-top-color: #d97706; background: #fffbeb; }}
    .kpi-card.good {{ border-top-color: #059669; }}
    .kpi-label {{ font-size: 0.72rem; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.03em; }}
    .kpi-value {{ font-size: 1.5rem; font-weight: 800; color: var(--navy); margin: 3px 0; }}
    .kpi-sub {{ font-size: 0.74rem; color: var(--muted); }}
    .tabs {{ display: flex; gap: 8px; margin-bottom: 16px; border-bottom: 2px solid var(--border); padding-bottom: 8px; flex-wrap: wrap; }}
    .tab-btn {{
      border: 1px solid var(--border);
      background: #fff;
      padding: 8px 16px;
      border-radius: 8px;
      font-weight: 600;
      font-size: 0.88rem;
      cursor: pointer;
      color: #475569;
    }}
    .tab-btn.active {{ background: var(--navy); color: #fff; border-color: var(--navy); }}
    .tab-panel {{ display: none; }}
    .tab-panel.active {{ display: block; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }}
    .grid-2-wide {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 16px; margin-bottom: 16px; }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px;
      box-shadow: 0 1px 2px rgba(15,23,42,0.04);
    }}
    .card h4 {{ margin: 0 0 10px 0; font-size: 0.96rem; color: var(--navy); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
    th, td {{ padding: 7px 8px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ background: #f1f5f9; font-weight: 700; color: #334155; }}
    tr.row-over td {{ background: #fee2e2; color: #991b1b; font-weight: 600; }}
    tr.row-surplus td {{ background: #dcfce7; color: #166534; }}
    .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 0.74rem; font-weight: 700; }}
    .badge-red {{ background: #fecaca; color: #991b1b; }}
    .badge-amber {{ background: #fde68a; color: #92400e; }}
    .badge-green {{ background: #bbf7d0; color: #166534; }}
    .callout {{
      background: #ecfdf5;
      border-left: 4px solid #059669;
      padding: 12px 14px;
      border-radius: 8px;
      font-size: 0.86rem;
      line-height: 1.5;
    }}
    @media (max-width: 1100px) {{
      .layout {{ flex-direction: column; }}
      .sidebar {{ width: 100%; height: auto; position: static; }}
      .kpi-grid-5, .kpi-grid-4, .grid-2, .grid-2-wide {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <h3>Operations Filters</h3>

    <div class="filter-group">
      <label class="grp-title">Cluster</label>
      <div class="chk-list" id="cluster-filters"></div>
    </div>

    <div class="filter-group">
      <label class="grp-title">Delivery Hub</label>
      <div class="chk-list" id="hub-filters"></div>
    </div>

    <div class="filter-group">
      <label class="grp-title">Operational Period</label>
      <select id="period-preset">
        <option value="all" selected>All 14 Days (Oct 13–26)</option>
        <option value="w1">Week 1 (Oct 13–19)</option>
        <option value="w2">Week 2 (Oct 20–26)</option>
        <option value="custom">Custom Date Range</option>
      </select>
    </div>

    <div class="filter-group">
      <label class="grp-title">Date Range</label>
      <div class="date-row">
        <input type="date" id="start-date" value="2026-10-13" min="2026-10-13" max="2026-10-26" />
        <input type="date" id="end-date" value="2026-10-26" min="2026-10-13" max="2026-10-26" />
      </div>
    </div>

    <div class="filter-group">
      <label class="grp-title">Forecast Scenario</label>
      <select id="scenario-select">
        <option value="recommended" selected>Recommended Plan (BDT 62,800)</option>
        <option value="status_quo">Status Quo (No Changes)</option>
      </select>
    </div>

    <div class="filter-group">
      <label class="grp-title">Forecast Week (Staffing KPIs)</label>
      <select id="fc-week-select">
        <option value="3" selected>Peak Week (F-Wk3: Nov 10–16)</option>
        <option value="1">F-Wk1 (Oct 27–Nov 02)</option>
        <option value="2">F-Wk2 (Nov 03–Nov 09)</option>
        <option value="4">F-Wk4 (Nov 17–Nov 23)</option>
      </select>
    </div>
  </aside>

  <main class="main">
    <div class="banner">
      <h1>CarryBee Express Ltd (Delivery - On The Go) — Head of Operations Dashboard</h1>
      <p id="banner-sub">Operational Window: 2026-10-13 to 2026-10-26 | Planning Target: 85% (34 attempts/agent/day)</p>
    </div>

    <div class="kpi-grid-5" id="kpi-row-1"></div>
    <div class="kpi-grid-4" id="kpi-row-2"></div>

    <div class="tabs">
      <button class="tab-btn active" data-tab="tab-ops">1. Operational Performance &amp; Utilisation</button>
      <button class="tab-btn" data-tab="tab-holds">2. Holds, Returns &amp; Cost Breakdown</button>
      <button class="tab-btn" data-tab="tab-fc">3. 4-Week Forecast &amp; BDT 70k Plan</button>
    </div>

    <section class="tab-panel active" id="tab-ops">
      <div class="grid-2">
        <div class="card"><div id="chart-daily-trend"></div></div>
        <div class="card"><div id="chart-hub-perf"></div></div>
      </div>
      <div class="grid-2-wide">
        <div class="card"><div id="chart-util-w1-w2"></div></div>
        <div class="card">
          <h4>Hub Capacity &amp; Conditional Status Matrix</h4>
          <table id="tbl-hub-status"></table>
          <p style="font-size:0.76rem;color:#64748b;margin-top:8px;">
            Red rows exceed the 85% planning target in Week 2 (H01, H03, H04). Green rows fall below 75% and are eligible intra-cluster transfer donors (H02, H05).
          </p>
        </div>
      </div>
    </section>

    <section class="tab-panel" id="tab-holds">
      <div class="grid-2">
        <div class="card"><div id="chart-hold-reasons"></div></div>
        <div class="card"><div id="chart-success-returns"></div></div>
      </div>
      <div class="grid-2-wide">
        <div class="card"><div id="chart-hub-costs"></div></div>
        <div class="card">
          <h4>High-Return Agents Watchlist (&gt;15% Return Ratio)</h4>
          <table id="tbl-high-return"></table>
          <div class="callout" style="margin-top:10px;background:#fffbeb;border-left-color:#d97706;">
            All 4 high-return agents (&gt;15%) operate in <b>H05 Brookside</b> and drive <b>72.9%</b> (333 / 457) of H05's total returns.
          </div>
        </div>
      </div>
    </section>

    <section class="tab-panel" id="tab-fc">
      <div class="grid-2">
        <div class="card"><div id="chart-forecast-demand"></div></div>
        <div class="card"><div id="chart-req-vs-avail"></div></div>
      </div>
      <div class="grid-2-wide">
        <div class="card">
          <h4>BDT 70,000 Budget Allocation &amp; Strategy Comparison</h4>
          <table id="tbl-strategy"></table>
        </div>
        <div class="card">
          <h4>Recommended Action Plan (BDT 62,800 / BDT 70,000)</h4>
          <div class="callout">
            <ul style="margin:0;padding-left:18px;">
              <li><b>Transfer 2 agents</b> H02 Lakeview &rarr; H01 Greenfield (<b>BDT 4,000</b>)</li>
              <li><b>Hire 2 Fixed agents</b> at H04 Hillcrest (<b>BDT 43,800</b> incl. Month 1 salary)</li>
              <li><b>Launch Hold Reduction Programme</b> at H03 Riverside (<b>BDT 15,000</b>) &rarr; cuts 50% of agent-side holds; payback &lt;1 month</li>
              <li><b>Coach 4 high-return agents</b> in H05 Brookside (<b>BDT 0</b>)</li>
              <li><b>Retain BDT 7,200</b> contingency reserve</li>
            </ul>
          </div>
        </div>
      </div>
    </section>
  </main>
</div>

<script>
const DATA = {raw_json};

const clusterSet = new Set(["Cluster A", "Cluster B", "Cluster C"]);
const hubSet = new Set(DATA.hubs.map(h => h.hub_id));

function initFilters() {{
  const cWrap = document.getElementById("cluster-filters");
  ["Cluster A", "Cluster B", "Cluster C"].forEach(cl => {{
    const lbl = document.createElement("label");
    lbl.className = "chk-item";
    lbl.innerHTML = `<input type="checkbox" value="${{cl}}" checked /> <span>${{cl}}</span>`;
    lbl.querySelector("input").addEventListener("change", (e) => {{
      if (e.target.checked) clusterSet.add(cl); else clusterSet.delete(cl);
      syncHubCheckboxes();
      render();
    }});
    cWrap.appendChild(lbl);
  }});

  const hWrap = document.getElementById("hub-filters");
  DATA.hubs.forEach(h => {{
    const lbl = document.createElement("label");
    lbl.className = "chk-item";
    lbl.innerHTML = `<input type="checkbox" data-hub="${{h.hub_id}}" data-cluster="${{h.cluster}}" checked /> <span>${{h.hub_id}} - ${{h.hub_name}} (${{h.cluster.replace("Cluster ","")}})</span>`;
    lbl.querySelector("input").addEventListener("change", (e) => {{
      if (e.target.checked) hubSet.add(h.hub_id); else hubSet.delete(h.hub_id);
      render();
    }});
    hWrap.appendChild(lbl);
  }});

  document.getElementById("period-preset").addEventListener("change", (e) => {{
    const v = e.target.value;
    const sd = document.getElementById("start-date");
    const ed = document.getElementById("end-date");
    if (v === "all") {{ sd.value = "2026-10-13"; ed.value = "2026-10-26"; }}
    else if (v === "w1") {{ sd.value = "2026-10-13"; ed.value = "2026-10-19"; }}
    else if (v === "w2") {{ sd.value = "2026-10-20"; ed.value = "2026-10-26"; }}
    render();
  }});

  ["start-date", "end-date"].forEach(id => {{
    document.getElementById(id).addEventListener("change", () => {{
      document.getElementById("period-preset").value = "custom";
      render();
    }});
  }});

  ["scenario-select", "fc-week-select"].forEach(id => {{
    document.getElementById(id).addEventListener("change", render);
  }});

  document.querySelectorAll(".tab-btn").forEach(btn => {{
    btn.addEventListener("click", () => {{
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
      window.dispatchEvent(new Event("resize"));
    }});
  }});
}}

function syncHubCheckboxes() {{
  document.querySelectorAll("#hub-filters input").forEach(inp => {{
    const cl = inp.dataset.cluster;
    const hid = inp.dataset.hub;
    if (!clusterSet.has(cl)) {{
      inp.checked = false;
      hubSet.delete(hid);
    }} else {{
      inp.checked = true;
      hubSet.add(hid);
    }}
  }});
}}

function fmt(n) {{ return Number(n).toLocaleString("en-US"); }}

function kpiCard(label, value, sub, cls="") {{
  return `<div class="kpi-card ${{cls}}"><div class="kpi-label">${{label}}</div><div class="kpi-value">${{value}}</div><div class="kpi-sub">${{sub}}</div></div>`;
}}

function render() {{
  const startD = document.getElementById("start-date").value;
  const endD = document.getElementById("end-date").value;
  const scenario = document.getElementById("scenario-select").value;
  const fcWk = Number(document.getElementById("fc-week-select").value);
  const selHubs = DATA.hubs.filter(h => hubSet.has(h.hub_id));
  const selHubIds = new Set(selHubs.map(h => h.hub_id));

  const fDaily = DATA.daily_hub.filter(r => selHubIds.has(r.hub_id) && r.date >= startD && r.date <= endD);
  const fHolds = DATA.daily_hold_reasons.filter(r => selHubIds.has(r.hub_id) && r.date >= startD && r.date <= endD);
  const fFc = DATA.forecast_weekly.filter(r => selHubIds.has(r.hub_id));
  const fFcWk = fFc.filter(r => r.week_idx === fcWk);
  const fAgents = DATA.agent_returns.filter(r => selHubIds.has(r.hub_id));

  document.getElementById("banner-sub").innerHTML =
    `Operational Window: <b>${{startD}}</b> to <b>${{endD}}</b> &nbsp;|&nbsp; Active Hubs: <b>${{selHubs.length}} of 6</b> &nbsp;|&nbsp; Scenario: <b>${{scenario === "recommended" ? "Recommended Plan (BDT 62,800)" : "Status Quo"}}</b> &nbsp;|&nbsp; Planning Target: <b>85% (34 attempts/agent/day)</b>`;

  // KPIs
  const totOrders = fDaily.reduce((s, r) => s + r.orders_created, 0);
  const totAtt = fDaily.reduce((s, r) => s + r.assigned_attempts, 0);
  const totDeliv = fDaily.reduce((s, r) => s + r.delivered_attempts, 0);
  const totHold = fDaily.reduce((s, r) => s + r.hold_attempts, 0);
  const totRet = fDaily.reduce((s, r) => s + r.returned_attempts, 0);
  const totCost = fDaily.reduce((s, r) => s + r.total_cost_bdt, 0);

  const retRate = totAtt ? (totRet / totAtt * 100) : 0;
  const holdRate = totAtt ? (totHold / totAtt * 100) : 0;
  const cpdo = totDeliv ? (totCost / totDeliv) : 0;

  const datesSeen = [...new Set(fDaily.map(r => r.date))];
  const w1Days = datesSeen.filter(d => d <= "2026-10-19").length;
  const w2Days = datesSeen.length - w1Days;
  const capAtt = (selHubs.reduce((s, h) => s + h.w1_agents, 0) * w1Days + selHubs.reduce((s, h) => s + h.w2_agents, 0) * w2Days) * 40;
  const avgUtil = capAtt ? (totAtt / capAtt * 100) : 0;

  let reqDisp = 0, availDisp = 0;
  fFcWk.forEach(r => {{
    if (scenario === "recommended") {{
      availDisp += r.strategy_a_fte;
      reqDisp += (r.hub_id === "H03" && r.week_idx >= 3) ? 12 : ((r.hub_id === "H03" && r.week_idx === 2) ? 13 : r.required_ceil);
    }} else {{
      availDisp += r.available_agents;
      reqDisp += r.required_ceil;
    }}
  }});
  availDisp = Math.round(availDisp);
  const gapDisp = reqDisp - availDisp;
  const grossShort = fFcWk.filter(r => r.staffing_gap > 0).reduce((s, r) => s + r.staffing_gap, 0);

  document.getElementById("kpi-row-1").innerHTML =
    kpiCard("Total Orders", fmt(totOrders), `Over ${{datesSeen.length}} selected days`) +
    kpiCard("Total Delivery Attempts", fmt(totAtt), totOrders ? `${{(totAtt/totOrders).toFixed(2)}} attempts/order` : "-") +
    kpiCard("Successful Deliveries", fmt(totDeliv), totAtt ? `${{(totDeliv/totAtt*100).toFixed(1)}}% attempt success` : "-", "good") +
    kpiCard("Return Rate", `${{retRate.toFixed(2)}}%`, `${{fmt(totRet)}} returned attempts`, retRate > 6 ? "warn" : "") +
    kpiCard("Hold Rate", `${{holdRate.toFixed(2)}}%`, `${{fmt(totHold)}} held attempts`, holdRate > 15 ? "alert" : (holdRate > 10 ? "warn" : ""));

  document.getElementById("kpi-row-2").innerHTML =
    kpiCard("Avg Hub Utilization", `${{avgUtil.toFixed(2)}}%`, "Target: 85.0% (40/day = 100%)", avgUtil > 85 ? "alert" : "good") +
    kpiCard("Required Agents", `${{reqDisp}}`, `Available/Planned: ${{availDisp}} (F-Wk${{fcWk}})`) +
    kpiCard("Net Staffing Gap", `${{gapDisp >= 0 ? "+"+gapDisp : gapDisp}}`, scenario === "recommended" ? "Post-Plan (Moves + Hires + H03 Hold Prog)" : `Gross understaffed gap: +${{grossShort}}`, gapDisp > 0 ? "alert" : "good") +
    kpiCard("Cost / Delivered Order", `BDT ${{cpdo.toFixed(2)}}`, `Total Op Cost: BDT ${{fmt(Math.round(totCost))}}`);

  // Chart 1: Daily Volume Trend
  const byDate = {{}};
  fDaily.forEach(r => {{
    if (!byDate[r.date]) byDate[r.date] = {{ ord: 0, att: 0, del: 0 }};
    byDate[r.date].ord += r.orders_created;
    byDate[r.date].att += r.assigned_attempts;
    byDate[r.date].del += r.delivered_attempts;
  }});
  const dKeys = Object.keys(byDate).sort();
  Plotly.newPlot("chart-daily-trend", [
    {{ x: dKeys, y: dKeys.map(d => byDate[d].ord), mode: "lines+markers", name: "Orders Created", line: {{ color: "#0f172a", width: 3 }} }},
    {{ x: dKeys, y: dKeys.map(d => byDate[d].att), mode: "lines+markers", name: "Delivery Attempts", line: {{ color: "#f59e0b", width: 2.5, dash: "dot" }} }},
    {{ x: dKeys, y: dKeys.map(d => byDate[d].del), mode: "lines+markers", name: "Delivered", line: {{ color: "#10b981", width: 2 }} }},
  ], {{
    title: "1. Daily Order Volume & Attempts Trend",
    height: 340,
    margin: {{ t: 55, b: 35, l: 45, r: 15 }},
    legend: {{ orientation: "h", y: 1.14 }},
    shapes: [{{ type: "rect", xref: "x", yref: "paper", x0: "2026-10-19.5", x1: "2026-10-26.2", y0: 0, y1: 1, fillcolor: "#fef3c7", opacity: 0.35, line: {{ width: 0 }} }}]
  }}, {{ responsive: true }});

  // Chart 2: Hub-wise Delivery Performance
  const hubAgg = {{}};
  selHubs.forEach(h => hubAgg[h.hub_id] = {{ lbl: `${{h.hub_id}} ${{h.hub_name}}`, att: 0, del: 0, hold: 0, ret: 0, labor: 0, hcost: 0, rcost: 0, tcost: 0 }});
  fDaily.forEach(r => {{
    const a = hubAgg[r.hub_id];
    a.att += r.assigned_attempts; a.del += r.delivered_attempts; a.hold += r.hold_attempts; a.ret += r.returned_attempts;
    a.labor += r.labor_cost_bdt; a.hcost += r.hold_cost_bdt; a.rcost += r.return_cost_bdt; a.tcost += r.total_cost_bdt;
  }});
  const hIds = selHubs.map(h => h.hub_id);
  const hLbls = hIds.map(id => hubAgg[id].lbl);

  Plotly.newPlot("chart-hub-perf", [
    {{ x: hLbls, y: hIds.map(id => hubAgg[id].del), name: "Delivered", type: "bar", marker: {{ color: "#10b981" }} }},
    {{ x: hLbls, y: hIds.map(id => hubAgg[id].hold), name: "Hold", type: "bar", marker: {{ color: "#f59e0b" }} }},
    {{ x: hLbls, y: hIds.map(id => hubAgg[id].ret), name: "Returned", type: "bar", marker: {{ color: "#ef4444" }} }},
  ], {{
    barmode: "stack",
    title: "2. Hub-wise Attempt Outcomes",
    height: 340,
    margin: {{ t: 55, b: 35, l: 45, r: 15 }},
    legend: {{ orientation: "h", y: 1.14 }}
  }}, {{ responsive: true }});

  // Chart 3: W1 vs W2 Utilisation
  const w1Map = {{}}, w2Map = {{}};
  DATA.daily_hub.filter(r => selHubIds.has(r.hub_id)).forEach(r => {{
    if (r.week === "Week 1") w1Map[r.hub_id] = (w1Map[r.hub_id] || 0) + r.assigned_attempts;
    else w2Map[r.hub_id] = (w2Map[r.hub_id] || 0) + r.assigned_attempts;
  }});
  const w1Util = selHubs.map(h => Number((w1Map[h.hub_id] * 100 / (h.w1_agents * 280)).toFixed(2)));
  const w2Util = selHubs.map(h => Number((w2Map[h.hub_id] * 100 / (h.w2_agents * 280)).toFixed(2)));
  const w2Colors = w2Util.map(u => u > 85 ? "#dc2626" : (u >= 75 ? "#2563eb" : "#10b981"));

  Plotly.newPlot("chart-util-w1-w2", [
    {{ x: hLbls, y: w1Util, name: "Week 1 Util %", type: "bar", marker: {{ color: "#94a3b8" }}, text: w1Util.map(u => u+"%"), textposition: "outside" }},
    {{ x: hLbls, y: w2Util, name: "Week 2 Util % (Red >85%, Green <75%)", type: "bar", marker: {{ color: w2Colors }}, text: w2Util.map(u => u+"%"), textposition: "outside" }},
  ], {{
    barmode: "group",
    title: "3. Week 1 vs Week 2 Hub Utilisation (%)",
    yaxis: {{ range: [0, 112], title: "Utilisation (%)" }},
    height: 360,
    margin: {{ t: 60, b: 35, l: 45, r: 15 }},
    legend: {{ orientation: "h", y: 1.14 }},
    shapes: [
      {{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 85, y1: 85, line: {{ color: "#dc2626", dash: "dash", width: 2 }} }},
      {{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 75, y1: 75, line: {{ color: "#059669", dash: "dot", width: 1.5 }} }}
    ]
  }}, {{ responsive: true }});

  // Hub Status Matrix Table
  const fcPkMap = {{}};
  DATA.forecast_weekly.filter(r => r.week_idx === 3).forEach(r => fcPkMap[r.hub_id] = r);
  let tblHtml = "<thead><tr><th>Hub</th><th>Cluster</th><th>Active</th><th>W1 Util</th><th>W2 Util</th><th>Peak Req</th><th>Gap</th><th>Status</th></tr></thead><tbody>";
  selHubs.forEach((h, i) => {{
    const u1 = w1Util[i], u2 = w2Util[i], pk = fcPkMap[h.hub_id];
    const cls = u2 > 85 ? "row-over" : (u2 < 75 ? "row-surplus" : "");
    const bdg = u2 > 85 ? '<span class="badge badge-red">Overloaded (&gt;85%)</span>' : (u2 >= 75 ? '<span class="badge badge-amber">Balanced</span>' : '<span class="badge badge-green">Surplus (&lt;75%)</span>');
    tblHtml += `<tr class="${{cls}}"><td>${{h.hub_id}} ${{h.hub_name}}</td><td>${{h.cluster}}</td><td>${{h.w2_agents}}</td><td>${{u1.toFixed(2)}}%</td><td><b>${{u2.toFixed(2)}}%</b></td><td>${{pk.required_ceil}}</td><td>${{pk.staffing_gap >= 0 ? "+"+pk.staffing_gap : pk.staffing_gap}}</td><td>${{bdg}}</td></tr>`;
  }});
  document.getElementById("tbl-hub-status").innerHTML = tblHtml + "</tbody>";

  // Chart 4: Hold Reasons
  const reasons = [
    ["Late Dispatch", "#dc2626"], ["Not Attempted", "#ef4444"], ["Agent Time Shortage", "#f97316"],
    ["Customer Unreachable", "#2563eb"], ["Customer Rescheduled", "#60a5fa"], ["Address Incomplete", "#93c5fd"]
  ];
  const hrTraces = reasons.map(([rname, col]) => ({{
    name: rname,
    type: "bar",
    orientation: "h",
    y: hLbls,
    x: hIds.map(id => fHolds.filter(x => x.hub_id === id && x.hold_reason === rname).reduce((s, x) => s + x.count, 0)),
    marker: {{ color: col }}
  }}));
  Plotly.newPlot("chart-hold-reasons", hrTraces, {{
    barmode: "stack",
    title: "4. Hold Reasons by Hub (Warm = Agent-Side | Blue = Customer-Side)",
    height: 360,
    margin: {{ t: 55, b: 60, l: 115, r: 15 }},
    legend: {{ orientation: "h", y: -0.18 }}
  }}, {{ responsive: true }});

  // Chart 5: Delivery Success vs Return Rate
  const delPct = hIds.map(id => hubAgg[id].att ? Number((hubAgg[id].del / hubAgg[id].att * 100).toFixed(2)) : 0);
  const retPct = hIds.map(id => hubAgg[id].att ? Number((hubAgg[id].ret / hubAgg[id].att * 100).toFixed(2)) : 0);
  Plotly.newPlot("chart-success-returns", [
    {{ x: hLbls, y: delPct, name: "Delivery Success %", type: "bar", marker: {{ color: "#10b981" }}, text: delPct.map(v => v+"%"), textposition: "outside" }},
    {{ x: hLbls, y: retPct, name: "Return Rate %", type: "bar", marker: {{ color: "#ef4444" }}, yaxis: "y2", text: retPct.map(v => v+"%"), textposition: "outside" }}
  ], {{
    barmode: "group",
    title: "5. Delivery Success Rate vs Return Rate by Hub",
    yaxis: {{ title: "Delivery Success (%)", range: [0, 108] }},
    yaxis2: {{ title: "Return Rate (%)", overlaying: "y", side: "right", range: [0, 16] }},
    height: 360,
    margin: {{ t: 60, b: 35, l: 45, r: 45 }},
    legend: {{ orientation: "h", y: 1.14 }}
  }}, {{ responsive: true }});

  // Chart 6: Hub Costs + CPDO
  const cpdoArr = hIds.map(id => hubAgg[id].del ? Number((hubAgg[id].tcost / hubAgg[id].del).toFixed(2)) : 0);
  Plotly.newPlot("chart-hub-costs", [
    {{ x: hLbls, y: hIds.map(id => hubAgg[id].labor), name: "Agent Labor", type: "bar", marker: {{ color: "#1e293b" }} }},
    {{ x: hLbls, y: hIds.map(id => hubAgg[id].hcost), name: "Hold Cost (BDT 30)", type: "bar", marker: {{ color: "#f59e0b" }} }},
    {{ x: hLbls, y: hIds.map(id => hubAgg[id].rcost), name: "Return Cost (BDT 55)", type: "bar", marker: {{ color: "#ef4444" }} }},
    {{ x: hLbls, y: cpdoArr, name: "Cost / Delivered Order (BDT)", type: "scatter", mode: "lines+markers+text", text: cpdoArr.map(v => "BDT "+v), textposition: "top center", yaxis: "y2", line: {{ color: "#2563eb", width: 3 }} }}
  ], {{
    barmode: "stack",
    title: "6. Hub-wise Operational Costs & Cost per Delivered Order",
    yaxis: {{ title: "Total Cost (BDT)" }},
    yaxis2: {{ title: "Cost / Delivered Order (BDT)", overlaying: "y", side: "right", range: [0, Math.max(65, ...cpdoArr) * 1.25] }},
    height: 360,
    margin: {{ t: 60, b: 35, l: 55, r: 45 }},
    legend: {{ orientation: "h", y: 1.14 }}
  }}, {{ responsive: true }});

  // High-Return Agents Table
  const hiRet = fAgents.filter(a => a.return_ratio_pct > 15);
  let hrTbl = "<thead><tr><th>Agent</th><th>Hub</th><th>Tenure</th><th>Assigned</th><th>Returned</th><th>Return %</th><th>Q5 Status</th></tr></thead><tbody>";
  if (hiRet.length === 0) {{
    hrTbl += '<tr><td colspan="7">No agents &gt;15% return ratio in selected hubs.</td></tr>';
  }} else {{
    hiRet.forEach(a => {{
      const st = a.tenure_days > 30 ? '<span class="badge badge-red">Flagged (&gt;30d)</span>' : '<span class="badge badge-amber">&lt;30d (Coach)</span>';
      hrTbl += `<tr><td><b>${{a.agent_id}}</b></td><td>${{a.hub_id}} ${{a.hub_name}}</td><td>${{a.tenure_days}}d</td><td>${{a.assigned_attempts}}</td><td>${{a.returned_attempts}}</td><td><b>${{a.return_ratio_pct.toFixed(2)}}%</b></td><td>${{st}}</td></tr>`;
    }});
  }}
  document.getElementById("tbl-high-return").innerHTML = hrTbl + "</tbody>";

  // Chart 7: Forecast Demand by Hub
  const fcTraces = selHubs.map(h => {{
    const rows = fFc.filter(r => r.hub_id === h.hub_id).sort((a,b) => a.week_idx - b.week_idx);
    return {{ x: rows.map(r => r.week_label), y: rows.map(r => r.expected_orders), mode: "lines+markers", name: `${{h.hub_id}} ${{h.hub_name}}` }};
  }});
  Plotly.newPlot("chart-forecast-demand", fcTraces, {{
    title: "7. Four-Week Expected Order Demand by Hub (Oct 27 – Nov 23)",
    yaxis: {{ title: "Expected Orders" }},
    height: 360,
    margin: {{ t: 55, b: 60, l: 50, r: 15 }},
    legend: {{ orientation: "h", y: -0.2 }}
  }}, {{ responsive: true }});

  // Chart 8: Required vs Available Agents
  const wkRows = selHubs.map(h => fFcWk.find(r => r.hub_id === h.hub_id)).filter(Boolean);
  const availY = wkRows.map(r => scenario === "recommended" ? r.strategy_a_fte : r.available_agents);
  const reqY = wkRows.map(r => scenario === "recommended"
    ? ((r.hub_id === "H03" && r.week_idx >= 3) ? 12 : ((r.hub_id === "H03" && r.week_idx === 2) ? 13 : r.required_ceil))
    : r.required_ceil);
  Plotly.newPlot("chart-req-vs-avail", [
    {{ x: wkRows.map(r => `${{r.hub_id}} ${{r.hub_name}}`), y: availY, name: "Available / Planned FTE", type: "bar", marker: {{ color: "#0f172a" }}, text: availY, textposition: "outside" }},
    {{ x: wkRows.map(r => `${{r.hub_id}} ${{r.hub_name}}`), y: reqY, name: "Required Agents (85% Target)", type: "bar", marker: {{ color: "#f59e0b" }}, text: reqY, textposition: "outside" }}
  ], {{
    barmode: "group",
    title: `8. Required vs Available Agents (F-Wk${{fcWk}} — ${{scenario === "recommended" ? "Strategy A" : "Status Quo"}})`,
    yaxis: {{ title: "Agents (FTE)", range: [0, Math.max(15, ...reqY) + 2] }},
    height: 360,
    margin: {{ t: 60, b: 35, l: 45, r: 15 }},
    legend: {{ orientation: "h", y: 1.14 }}
  }}, {{ responsive: true }});

  // Strategy Table
  let sTbl = "<thead><tr><th>Strategy</th><th>Moves</th><th>Hires</th><th>Hold Prog</th><th>One-Time</th><th>Mo-1 Salary</th><th>Total</th><th>Status</th></tr></thead><tbody>";
  DATA.strategy_comparison.forEach(s => {{
    const cls = s.strategy.startsWith("Recommended") ? "row-surplus" : (s.remaining_budget < 0 ? "row-over" : "");
    sTbl += `<tr class="${{cls}}"><td><b>${{s.strategy}}</b></td><td>${{s.transfers}}</td><td>${{s.new_hires}}</td><td>${{s.hold_programme}}</td><td>BDT ${{fmt(s.one_time_cost)}}</td><td>BDT ${{fmt(s.month1_salary)}}</td><td><b>BDT ${{fmt(s.total_cost)}}</b></td><td>${{s.status}}</td></tr>`;
  }});
  document.getElementById("tbl-strategy").innerHTML = sTbl + "</tbody>";
}}

initFilters();
render();
</script>
</body>
</html>
"""

    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Generated standalone dashboard: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
