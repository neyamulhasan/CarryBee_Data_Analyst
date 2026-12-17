"""CarryBee Express Ltd (Delivery - On The Go) — Head of Operations Dashboard."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="CarryBee Operations & Staffing Dashboard",
    page_icon="🐝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom Styling
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #0F172A;
        border-radius: 10px;
        padding: 12px 14px;
        box-shadow: 0 1px 3px rgba(15,23,42,0.06);
        margin-bottom: 10px;
    }
    .kpi-card.alert { border-top-color: #DC2626; background: #FEF2F2; }
    .kpi-card.warn  { border-top-color: #D97706; background: #FFFBEB; }
    .kpi-card.good  { border-top-color: #059669; }
    .kpi-label { font-size: 0.78rem; font-weight: 600; color: #475569; text-transform: uppercase; letter-spacing: 0.03em; }
    .kpi-value { font-size: 1.55rem; font-weight: 800; color: #0F172A; margin: 2px 0; }
    .kpi-sub   { font-size: 0.75rem; color: #64748B; }
    .banner {
        background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%);
        color: #F8FAFC;
        padding: 16px 22px;
        border-radius: 12px;
        border-left: 6px solid #F59E0B;
        margin-bottom: 16px;
    }
    .banner h2 { margin: 0; font-size: 1.45rem; color: #FFFFFF; }
    .banner p  { margin: 4px 0 0 0; font-size: 0.9rem; color: #CBD5E1; }
</style>
""", unsafe_allow_html=True)

DATA_PATH = Path(__file__).resolve().parent / "dashboard_data.json"


@st.cache_data
def load_data() -> dict:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


data = load_data()
hubs_df = pd.DataFrame(data["hubs"])
daily_df = pd.DataFrame(data["daily_hub"]).merge(hubs_df[["hub_id", "hub_name", "cluster"]], on="hub_id")
daily_df["date_dt"] = pd.to_datetime(daily_df["date"]).dt.date
holds_df = pd.DataFrame(data["daily_hold_reasons"]).merge(hubs_df[["hub_id", "hub_name", "cluster"]], on="hub_id")
holds_df["date_dt"] = pd.to_datetime(holds_df["date"]).dt.date
fates_df = pd.DataFrame(data["held_order_fates"]).merge(hubs_df[["hub_id", "hub_name", "cluster"]], on="hub_id")
agents_df = pd.DataFrame(data["agent_returns"])
fc_df = pd.DataFrame(data["forecast_weekly"])
strat_df = pd.DataFrame(data["strategy_comparison"])

# ---------------------------------------------------------------------------
# Sidebar Filters
# ---------------------------------------------------------------------------
st.sidebar.markdown("### 🐝 Operations Filters")

all_clusters = sorted(hubs_df["cluster"].unique())
selected_clusters = st.sidebar.multiselect("Cluster", all_clusters, default=all_clusters)

avail_hubs = hubs_df[hubs_df["cluster"].isin(selected_clusters)]
hub_options = [f"{r.hub_id} - {r.hub_name}" for r in avail_hubs.itertuples()]
selected_hub_labels = st.sidebar.multiselect("Delivery Hub", hub_options, default=hub_options)
selected_hub_ids = [lbl.split(" - ")[0] for lbl in selected_hub_labels]

period_preset = st.sidebar.radio(
    "Operational Period",
    ["All 14 Days (Oct 13–26)", "Week 1 (Oct 13–19)", "Week 2 (Oct 20–26)", "Custom Date Range"],
    index=0,
)

min_d, max_d = date(2026, 10, 13), date(2026, 10, 26)
if period_preset == "Week 1 (Oct 13–19)":
    start_d, end_d = date(2026, 10, 13), date(2026, 10, 19)
elif period_preset == "Week 2 (Oct 20–26)":
    start_d, end_d = date(2026, 10, 20), date(2026, 10, 26)
elif period_preset == "All 14 Days (Oct 13–26)":
    start_d, end_d = min_d, max_d
else:
    dr = st.sidebar.date_input("Select Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    start_d, end_d = (dr[0], dr[1]) if isinstance(dr, tuple) and len(dr) == 2 else (min_d, max_d)

scenario = st.sidebar.radio(
    "Forecast Staffing Scenario",
    ["Status Quo (No Changes)", "Recommended Plan (BDT 62,800)"],
    index=1,
)
fc_week_map = {
    "Peak Week (F-Wk3: Nov 10–16)": 3,
    "F-Wk1 (Oct 27–Nov 02)": 1,
    "F-Wk2 (Nov 03–Nov 09)": 2,
    "F-Wk4 (Nov 17–Nov 23)": 4,
}
fc_week_filter = st.sidebar.selectbox(
    "Forecast Week (for Staffing KPIs)",
    list(fc_week_map.keys()),
    index=0,
)
fc_week_idx = fc_week_map[fc_week_filter]

if not selected_hub_ids:
    st.warning("Please select at least one Cluster and Hub in the sidebar.")
    st.stop()

# Filter datasets
f_daily = daily_df[(daily_df["hub_id"].isin(selected_hub_ids)) & (daily_df["date_dt"] >= start_d) & (daily_df["date_dt"] <= end_d)]
f_holds = holds_df[(holds_df["hub_id"].isin(selected_hub_ids)) & (holds_df["date_dt"] >= start_d) & (holds_df["date_dt"] <= end_d)]
f_hubs = hubs_df[hubs_df["hub_id"].isin(selected_hub_ids)]
f_fc = fc_df[fc_df["hub_id"].isin(selected_hub_ids)]
f_fc_wk = f_fc[f_fc["week_idx"] == fc_week_idx]
f_agents = agents_df[agents_df["hub_id"].isin(selected_hub_ids)]
f_fates = fates_df[fates_df["hub_id"].isin(selected_hub_ids)]

# ---------------------------------------------------------------------------
# Header Banner
# ---------------------------------------------------------------------------
st.markdown(f"""
<div class="banner">
  <h2>CarryBee Express Ltd (Delivery - On The Go) — Head of Operations Dashboard</h2>
  <p>Operational Window: <b>{start_d}</b> to <b>{end_d}</b> &nbsp;|&nbsp; Active Hubs Selected: <b>{len(selected_hub_ids)} of 6</b> &nbsp;|&nbsp; Scenario: <b>{scenario}</b> &nbsp;|&nbsp; Planning Target: <b>85% (34 attempts/agent/day)</b></p>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Compute 9 KPI Cards
# ---------------------------------------------------------------------------
num_days = (end_d - start_d).days + 1
tot_orders = int(f_daily["orders_created"].sum())
tot_attempts = int(f_daily["assigned_attempts"].sum())
tot_delivered = int(f_daily["delivered_attempts"].sum())
tot_holds = int(f_daily["hold_attempts"].sum())
tot_returns = int(f_daily["returned_attempts"].sum())
tot_cost = float(f_daily["total_cost_bdt"].sum())

ret_rate = (tot_returns / tot_attempts * 100) if tot_attempts else 0.0
hold_rate = (tot_holds / tot_attempts * 100) if tot_attempts else 0.0
cost_per_deliv = (tot_cost / tot_delivered) if tot_delivered else 0.0

# Roster capacity over selected date window (W1 dates use w1_agents; W2 dates use w2_agents)
w1_days = sum(1 for d in pd.date_range(start_d, end_d) if d.date() <= date(2026, 10, 19))
w2_days = num_days - w1_days
cap_attempts = int((f_hubs["w1_agents"].sum() * w1_days + f_hubs["w2_agents"].sum() * w2_days) * 40)
avg_util = (tot_attempts / cap_attempts * 100) if cap_attempts else 0.0

req_agents = int(f_fc_wk["required_ceil"].sum())
if scenario.startswith("Recommended"):
    avail_agents_scen = int(round(f_fc_wk["strategy_a_fte"].sum()))
    # Adjust H03 required agents under Strategy A if H03 is in selection
    adj_req = 0
    for r in f_fc_wk.itertuples():
        if r.hub_id == "H03" and r.week_idx >= 3:
            adj_req += 12
        elif r.hub_id == "H03" and r.week_idx == 2:
            adj_req += 13
        else:
            adj_req += r.required_ceil
    req_agents_disp = adj_req
    gap_disp = req_agents_disp - avail_agents_scen
else:
    avail_agents_scen = int(f_fc_wk["available_agents"].sum())
    req_agents_disp = req_agents
    gap_disp = int(f_fc_wk["staffing_gap"].sum())

gross_shortage = int(f_fc_wk[f_fc_wk["staffing_gap"] > 0]["staffing_gap"].sum())


def kpi_html(label: str, value: str, sub: str, style: str = "") -> str:
    return f"""
    <div class="kpi-card {style}">
      <div class="kpi-label">{label}</div>
      <div class="kpi-value">{value}</div>
      <div class="kpi-sub">{sub}</div>
    </div>"""


row1 = st.columns(5)
row1[0].markdown(kpi_html("Total Orders", f"{tot_orders:,}", f"Over {num_days} selected days"), unsafe_allow_html=True)
row1[1].markdown(kpi_html("Total Delivery Attempts", f"{tot_attempts:,}", f"{tot_attempts/tot_orders:.2f} attempts/order" if tot_orders else "-"), unsafe_allow_html=True)
row1[2].markdown(kpi_html("Successful Deliveries", f"{tot_delivered:,}", f"{tot_delivered/tot_attempts*100:.1f}% attempt success" if tot_attempts else "-", "good"), unsafe_allow_html=True)
row1[3].markdown(kpi_html("Return Rate", f"{ret_rate:.2f}%", f"{tot_returns:,} returned attempts", "warn" if ret_rate > 6 else ""), unsafe_allow_html=True)
row1[4].markdown(kpi_html("Hold Rate", f"{hold_rate:.2f}%", f"{tot_holds:,} held attempts", "alert" if hold_rate > 15 else "warn" if hold_rate > 10 else ""), unsafe_allow_html=True)

row2 = st.columns(4)
row2[0].markdown(kpi_html("Avg Hub Utilization", f"{avg_util:.2f}%", "Target: 85.0% (40/day = 100%)", "alert" if avg_util > 85 else "good"), unsafe_allow_html=True)
row2[1].markdown(kpi_html("Required Agents", f"{req_agents_disp}", f"Avail: {avail_agents_scen} ({fc_week_filter.split(':')[0]})"), unsafe_allow_html=True)
gap_style = "alert" if gap_disp > 0 else "good"
gap_sub = f"Gross understaffed gap: +{gross_shortage}" if scenario.startswith("Status") else "Post-Plan (2 moves + 2 hires + H03 Hold Prog)"
row2[2].markdown(kpi_html("Net Staffing Gap", f"{gap_disp:+d}", gap_sub, gap_style), unsafe_allow_html=True)
row2[3].markdown(kpi_html("Cost / Delivered Order", f"BDT {cost_per_deliv:.2f}", f"Total Op Cost: BDT {tot_cost:,.0f}"), unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab1, tab2, tab3 = st.tabs([
    "📊 Operational Performance & Utilisation",
    "📦 Holds, Returns & Cost Breakdown",
    "📈 4-Week Forecast & BDT 70k Plan",
])

with tab1:
    c1, c2 = st.columns(2)

    # Chart 1: Daily Order Volume Trend
    daily_trend = f_daily.groupby(["date", "week"], as_index=False)[["orders_created", "assigned_attempts", "delivered_attempts"]].sum()
    fig_trend = go.Figure()
    fig_trend.add_trace(go.Scatter(x=daily_trend["date"], y=daily_trend["orders_created"], mode="lines+markers", name="Orders Created", line=dict(color="#0F172A", width=3)))
    fig_trend.add_trace(go.Scatter(x=daily_trend["date"], y=daily_trend["assigned_attempts"], mode="lines+markers", name="Delivery Attempts", line=dict(color="#F59E0B", width=2.5, dash="dot")))
    fig_trend.add_trace(go.Scatter(x=daily_trend["date"], y=daily_trend["delivered_attempts"], mode="lines+markers", name="Delivered", line=dict(color="#10B981", width=2)))
    fig_trend.add_vrect(x0="2026-10-19.5", x1="2026-10-26.2", fillcolor="#FEF3C7", opacity=0.28, line_width=0, annotation_text="Week 2 Surge (+16.3% orders)", annotation_position="top left")
    fig_trend.update_layout(title="1. Daily Order Volume & Attempts Trend", xaxis_title="Date", yaxis_title="Volume", height=370, legend=dict(orientation="h", y=1.12), margin=dict(t=65, b=35, l=45, r=20))
    c1.plotly_chart(fig_trend, width="stretch")

    # Chart 2: Hub-wise Delivery Performance
    hub_perf = f_daily.groupby(["hub_id", "hub_name"], as_index=False)[["delivered_attempts", "hold_attempts", "returned_attempts", "assigned_attempts"]].sum()
    hub_perf["hub_lbl"] = hub_perf["hub_id"] + " " + hub_perf["hub_name"]
    hub_perf["deliv_pct"] = (hub_perf["delivered_attempts"] / hub_perf["assigned_attempts"] * 100).round(1)
    fig_perf = go.Figure()
    fig_perf.add_trace(go.Bar(name="Delivered", x=hub_perf["hub_lbl"], y=hub_perf["delivered_attempts"], marker_color="#10B981", text=hub_perf["deliv_pct"].astype(str) + "%", textposition="inside"))
    fig_perf.add_trace(go.Bar(name="Hold", x=hub_perf["hub_lbl"], y=hub_perf["hold_attempts"], marker_color="#F59E0B"))
    fig_perf.add_trace(go.Bar(name="Returned", x=hub_perf["hub_lbl"], y=hub_perf["returned_attempts"], marker_color="#EF4444"))
    fig_perf.update_layout(barmode="stack", title="2. Hub-wise Attempt Outcomes (Delivered / Hold / Returned)", xaxis_title="Hub", yaxis_title="Attempts", height=370, legend=dict(orientation="h", y=1.12), margin=dict(t=65, b=35, l=45, r=20))
    c2.plotly_chart(fig_perf, width="stretch")

    c3, c4 = st.columns([1.2, 1])

    # Chart 3: Week 1 vs Week 2 Utilisation (Conditional Formatting >85%)
    w_all = daily_df[daily_df["hub_id"].isin(selected_hub_ids)].groupby(["hub_id", "hub_name", "week"], as_index=False)["assigned_attempts"].sum()
    w_all = w_all.merge(f_hubs[["hub_id", "w1_agents", "w2_agents"]], on="hub_id")
    w_all["util_pct"] = w_all.apply(
        lambda r: round(r["assigned_attempts"] * 100.0 / ((r["w1_agents"] if r["week"] == "Week 1" else r["w2_agents"]) * 280.0), 2),
        axis=1,
    )
    w_all["hub_lbl"] = w_all["hub_id"] + " " + w_all["hub_name"]
    w1_sub = w_all[w_all["week"] == "Week 1"].sort_values("hub_id")
    w2_sub = w_all[w_all["week"] == "Week 2"].sort_values("hub_id")
    w2_colors = ["#DC2626" if u > 85 else ("#2563EB" if u >= 75 else "#10B981") for u in w2_sub["util_pct"]]

    fig_util = go.Figure()
    fig_util.add_trace(go.Bar(name="Week 1 Util %", x=w1_sub["hub_lbl"], y=w1_sub["util_pct"], marker_color="#94A3B8", text=w1_sub["util_pct"].astype(str) + "%", textposition="outside"))
    fig_util.add_trace(go.Bar(name="Week 2 Util % (Red = >85% Overloaded | Green = <75% Transfer Eligible)", x=w2_sub["hub_lbl"], y=w2_sub["util_pct"], marker_color=w2_colors, text=w2_sub["util_pct"].astype(str) + "%", textposition="outside"))
    fig_util.add_hline(y=85, line_dash="dash", line_color="#DC2626", annotation_text="Planning Target (85%)", annotation_position="top left")
    fig_util.add_hline(y=75, line_dash="dot", line_color="#059669", annotation_text="Transfer Eligibility (<75%)", annotation_position="bottom left")
    fig_util.update_layout(barmode="group", title="3. Week 1 vs Week 2 Hub Utilisation (%)", yaxis_range=[0, 112], yaxis_title="Utilisation (%)", height=390, legend=dict(orientation="h", y=1.14), margin=dict(t=70, b=35, l=45, r=20))
    c3.plotly_chart(fig_util, width="stretch")

    # Conditional Formatted Hub Status Table
    tbl = f_hubs.merge(w1_sub[["hub_id", "util_pct"]].rename(columns={"util_pct": "W1 Util %"}), on="hub_id", how="left")
    tbl = tbl.merge(w2_sub[["hub_id", "util_pct"]].rename(columns={"util_pct": "W2 Util %"}), on="hub_id", how="left")
    tbl = tbl.merge(f_fc[f_fc["week_idx"] == 3][["hub_id", "required_ceil", "staffing_gap"]], on="hub_id", how="left")
    tbl["Status"] = tbl["W2 Util %"].apply(lambda u: "🔴 Overloaded (>85%)" if u > 85 else ("🟡 Balanced (75–85%)" if u >= 75 else "🟢 Surplus (<75%)"))
    tbl_show = tbl[["hub_id", "hub_name", "cluster", "w2_agents", "W1 Util %", "W2 Util %", "required_ceil", "staffing_gap", "Status"]].rename(
        columns={"hub_id": "ID", "hub_name": "Hub", "cluster": "Cluster", "w2_agents": "Active", "required_ceil": "Peak Req", "staffing_gap": "Gap"}
    )
    c4.markdown("#### Hub Capacity & Conditional Status Matrix")
    c4.dataframe(
        tbl_show.style.apply(
            lambda row: ["background-color: #FEE2E2; color: #991B1B" if row["W2 Util %"] > 85 else ("background-color: #DCFCE7; color: #166534" if row["W2 Util %"] < 75 else "") for _ in row],
            axis=1,
        ).format({"W1 Util %": "{:.2f}%", "W2 Util %": "{:.2f}%"}),
        width="stretch",
        hide_index=True,
        height=275,
    )
    c4.caption("Red rows exceed the 85% planning target in Week 2 (H01, H03, H04). Green rows fall below 75% and are eligible intra-cluster transfer donors (H02, H05).")

with tab2:
    c1, c2 = st.columns(2)

    # Chart 4: Hold Reasons Distribution (Agent-Side vs Customer-Side)
    hr_agg = f_holds.groupby(["hub_id", "hub_name", "hold_reason", "hold_category"], as_index=False)["count"].sum()
    hr_agg["hub_lbl"] = hr_agg["hub_id"] + " " + hr_agg["hub_name"]
    reason_palette = {
        "Late Dispatch": "#DC2626",
        "Not Attempted": "#EF4444",
        "Agent Time Shortage": "#F97316",
        "Customer Unreachable": "#2563EB",
        "Customer Rescheduled": "#60A5FA",
        "Address Incomplete": "#93C5FD",
    }
    fig_holds = px.bar(
        hr_agg,
        x="count",
        y="hub_lbl",
        color="hold_reason",
        orientation="h",
        color_discrete_map=reason_palette,
        title="4. Hold Reasons by Hub (Warm = Agent-Side | Blue = Customer-Side)",
        labels={"count": "Hold Events", "hub_lbl": "Hub", "hold_reason": "Hold Reason"},
        hover_data=["hold_category"],
    )
    fig_holds.update_layout(height=390, legend=dict(orientation="h", y=-0.2), margin=dict(t=55, b=70, l=45, r=20))
    c1.plotly_chart(fig_holds, width="stretch")

    # Chart 5: Delivery Success vs Returns (Hub Return Rate + Held Order Fate)
    hub_rates = f_daily.groupby(["hub_id", "hub_name"], as_index=False)[["assigned_attempts", "delivered_attempts", "returned_attempts"]].sum()
    hub_rates["hub_lbl"] = hub_rates["hub_id"] + " " + hub_rates["hub_name"]
    hub_rates["delivery_rate_pct"] = (hub_rates["delivered_attempts"] / hub_rates["assigned_attempts"] * 100).round(2)
    hub_rates["return_rate_pct"] = (hub_rates["returned_attempts"] / hub_rates["assigned_attempts"] * 100).round(2)

    fig_ret = go.Figure()
    fig_ret.add_trace(go.Bar(name="Delivery Success %", x=hub_rates["hub_lbl"], y=hub_rates["delivery_rate_pct"], marker_color="#10B981", text=hub_rates["delivery_rate_pct"].astype(str) + "%", textposition="outside"))
    fig_ret.add_trace(go.Bar(name="Return Rate %", x=hub_rates["hub_lbl"], y=hub_rates["return_rate_pct"], marker_color="#EF4444", text=hub_rates["return_rate_pct"].astype(str) + "%", textposition="outside", yaxis="y2"))
    fig_ret.update_layout(
        title="5. Delivery Success Rate vs Return Rate by Hub",
        yaxis=dict(title="Delivery Success (%)", range=[0, 105]),
        yaxis2=dict(title="Return Rate (%)", overlaying="y", side="right", range=[0, 16]),
        barmode="group",
        height=390,
        legend=dict(orientation="h", y=1.12),
        margin=dict(t=65, b=35, l=45, r=45),
    )
    c2.plotly_chart(fig_ret, width="stretch")

    c3, c4 = st.columns([1.25, 1])

    # Chart 8: Hub-wise Operational Costs & Cost per Delivered Order
    cost_agg = f_daily.groupby(["hub_id", "hub_name"], as_index=False)[["labor_cost_bdt", "hold_cost_bdt", "return_cost_bdt", "total_cost_bdt", "delivered_attempts"]].sum()
    cost_agg["hub_lbl"] = cost_agg["hub_id"] + " " + cost_agg["hub_name"]
    cost_agg["cpdo"] = (cost_agg["total_cost_bdt"] / cost_agg["delivered_attempts"]).round(2)

    fig_cost = go.Figure()
    fig_cost.add_trace(go.Bar(name="Agent Labor Cost", x=cost_agg["hub_lbl"], y=cost_agg["labor_cost_bdt"], marker_color="#1E293B"))
    fig_cost.add_trace(go.Bar(name="Hold Cost (BDT 30/hold)", x=cost_agg["hub_lbl"], y=cost_agg["hold_cost_bdt"], marker_color="#F59E0B"))
    fig_cost.add_trace(go.Bar(name="Return Cost (BDT 55/return)", x=cost_agg["hub_lbl"], y=cost_agg["return_cost_bdt"], marker_color="#EF4444"))
    fig_cost.add_trace(go.Scatter(name="Cost / Delivered Order (BDT)", x=cost_agg["hub_lbl"], y=cost_agg["cpdo"], yaxis="y2", mode="lines+markers+text", text="BDT " + cost_agg["cpdo"].astype(str), textposition="top center", line=dict(color="#2563EB", width=3)))
    fig_cost.update_layout(
        barmode="stack",
        title="6. Hub-wise Operational Costs & Cost per Delivered Order (BDT)",
        yaxis=dict(title="Total Cost (BDT)"),
        yaxis2=dict(title="Cost / Delivered Order (BDT)", overlaying="y", side="right", range=[0, max(65, cost_agg["cpdo"].max() * 1.25)]),
        height=390,
        legend=dict(orientation="h", y=1.14),
        margin=dict(t=70, b=35, l=45, r=45),
    )
    c3.plotly_chart(fig_cost, width="stretch")

    # High-Return Agents Watchlist (Q5)
    c4.markdown("#### High-Return Agents Watchlist (>15% Return Ratio)")
    hi_ret = f_agents[f_agents["return_ratio_pct"] > 15][["agent_id", "hub_id", "hub_name", "salary_type", "tenure_days", "assigned_attempts", "returned_attempts", "return_ratio_pct"]].copy()
    hi_ret["Q5 (>30d Tenure)"] = hi_ret["tenure_days"].apply(lambda t: "✅ Flagged" if t > 30 else "⚠️ <30d (Coach)")
    c4.dataframe(hi_ret.style.format({"return_ratio_pct": "{:.2f}%"}), width="stretch", hide_index=True, height=240)
    c4.info("All 4 high-return agents (>15%) operate in **H05 Brookside** and drive **72.9%** (333/457) of H05's total returns.")

with tab3:
    c1, c2 = st.columns(2)

    # Chart 6: Forecast Demand by Hub (4 Weeks)
    fig_fc = px.line(
        f_fc,
        x="week_label",
        y="expected_orders",
        color="hub_name",
        markers=True,
        title="7. Four-Week Expected Order Demand by Hub (Oct 27 – Nov 23)",
        labels={"week_label": "Forecast Week", "expected_orders": "Expected Orders", "hub_name": "Hub"},
    )
    fig_fc.update_layout(height=380, legend=dict(orientation="h", y=-0.22), margin=dict(t=55, b=75, l=45, r=20))
    c1.plotly_chart(fig_fc, width="stretch")

    # Chart 7: Required vs Available Agents (by Scenario)
    wk_view = f_fc_wk.sort_values("hub_id").copy()
    wk_view["hub_lbl"] = wk_view["hub_id"] + " " + wk_view["hub_name"]
    if scenario.startswith("Recommended"):
        wk_view["plan_avail"] = wk_view["strategy_a_fte"]
        wk_view["plan_req"] = wk_view.apply(lambda r: 12 if (r["hub_id"] == "H03" and r["week_idx"] >= 3) else (13 if r["hub_id"] == "H03" and r["week_idx"] == 2 else r["required_ceil"]), axis=1)
        chart_title = f"8. Required vs Planned Agents ({fc_week_filter.split(':')[0]} — Strategy A)"
    else:
        wk_view["plan_avail"] = wk_view["available_agents"]
        wk_view["plan_req"] = wk_view["required_ceil"]
        chart_title = f"8. Required vs Available Agents ({fc_week_filter.split(':')[0]} — Status Quo)"

    fig_staff = go.Figure()
    fig_staff.add_trace(go.Bar(name="Available / Planned FTE", x=wk_view["hub_lbl"], y=wk_view["plan_avail"], marker_color="#0F172A", text=wk_view["plan_avail"], textposition="outside"))
    fig_staff.add_trace(go.Bar(name="Required Agents (85% Target)", x=wk_view["hub_lbl"], y=wk_view["plan_req"], marker_color="#F59E0B", text=wk_view["plan_req"], textposition="outside"))
    fig_staff.update_layout(barmode="group", title=chart_title, yaxis_title="Agents (FTE)", yaxis_range=[0, max(15, wk_view["plan_req"].max() + 2)], height=380, legend=dict(orientation="h", y=1.12), margin=dict(t=65, b=35, l=45, r=20))
    c2.plotly_chart(fig_staff, width="stretch")

    st.markdown("#### BDT 70,000 Budget Allocation & Strategy Comparison")
    s_col1, s_col2 = st.columns([1.3, 1])
    s_col1.dataframe(
        strat_df.style.format({"one_time_cost": "BDT {:,.0f}", "month1_salary": "BDT {:,.0f}", "total_cost": "BDT {:,.0f}", "remaining_budget": "BDT {:+,.0f}"}),
        width="stretch",
        hide_index=True,
    )
    s_col2.success(
        "**Recommended Plan (BDT 62,800 / BDT 70,000):**\n"
        "- **Move 2 agents** H02 Lakeview → H01 Greenfield (**BDT 4,000**)\n"
        "- **Hire 2 Fixed agents** at H04 Hillcrest (**BDT 43,800** incl. Month 1 salary)\n"
        "- **Launch Hold Reduction Programme** at H03 Riverside (**BDT 15,000**)\n"
        "- **Hold BDT 7,200** reserve + **Coach 4 H05 high-return agents (BDT 0)**"
    )
