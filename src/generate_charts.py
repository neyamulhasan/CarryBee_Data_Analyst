"""Generate high-resolution (300 DPI) charts for Presentation Slides & Final PDF Report."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "dashboard" / "dashboard_data.json"
CHART_DIR = ROOT / "reports" / "charts"

NAVY = "#0F172A"
SLATE = "#475569"
AMBER = "#F59E0B"
EMERALD = "#10B981"
RED = "#DC2626"
BLUE = "#2563EB"
LIGHT_GRAY = "#CBD5E1"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linestyle": "--",
    "grid.alpha": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def main() -> None:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    hubs = pd.DataFrame(data["hubs"])
    daily = pd.DataFrame(data["daily_hub"]).merge(hubs, on="hub_id")
    holds = pd.DataFrame(data["daily_hold_reasons"]).merge(hubs, on="hub_id")
    agents = pd.DataFrame(data["agent_returns"])
    fc = pd.DataFrame(data["forecast_weekly"])

    # ------------------------------------------------------------------
    # 1. Daily Order Volume & Attempts Trend
    # ------------------------------------------------------------------
    dt = daily.groupby(["date", "week"], as_index=False)[["orders_created", "assigned_attempts", "delivered_attempts"]].sum()
    fig, ax = plt.subplots(figsize=(9.5, 4.2), dpi=300)
    x = np.arange(len(dt))
    ax.axvspan(6.5, 13.4, color="#FEF3C7", alpha=0.45, label="Week 2 Surge (+16.3% orders)")
    ax.plot(x, dt["orders_created"], marker="o", lw=2.5, color=NAVY, label="Orders Created")
    ax.plot(x, dt["assigned_attempts"], marker="s", lw=2.2, ls="--", color=AMBER, label="Delivery Attempts")
    ax.plot(x, dt["delivered_attempts"], marker="^", lw=2.0, color=EMERALD, label="Delivered")
    ax.set_xticks(x)
    ax.set_xticklabels([d[5:] for d in dt["date"]], rotation=30, ha="right", fontsize=8.5)
    ax.set_ylabel("Daily Volume", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.set_title("Daily Order Volume, Attempts & Deliveries (Oct 13–26, 2026)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_ylim(1000, 2350)
    ax.legend(loc="upper left", ncol=4, frameon=True, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "01_daily_trend.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # 2. Week 1 vs Week 2 Hub Utilisation
    # ------------------------------------------------------------------
    w = daily.groupby(["hub_id", "hub_name", "week"], as_index=False)["assigned_attempts"].sum().merge(hubs, on=["hub_id", "hub_name"])
    w["util"] = w.apply(lambda r: r["assigned_attempts"] * 100.0 / ((r["w1_agents"] if r["week"] == "Week 1" else r["w2_agents"]) * 280.0), axis=1)
    w1 = w[w["week"] == "Week 1"].sort_values("hub_id")
    w2 = w[w["week"] == "Week 2"].sort_values("hub_id")

    fig, ax = plt.subplots(figsize=(9.5, 4.3), dpi=300)
    idx = np.arange(len(w1))
    bw = 0.36
    b1 = ax.bar(idx - bw / 2, w1["util"], width=bw, color="#94A3B8", label="Week 1 Utilisation (%)")
    w2_cols = [RED if u > 85 else (BLUE if u >= 75 else EMERALD) for u in w2["util"]]
    b2 = ax.bar(idx + bw / 2, w2["util"], width=bw, color=w2_cols, label="Week 2 Utilisation (Red >85% | Green <75%)")
    ax.axhline(85, color=RED, ls="--", lw=1.6, label="Planning Target (85%)")
    ax.axhline(75, color=EMERALD, ls=":", lw=1.6, label="Transfer Donor Threshold (75%)")
    for rect in b1:
        ax.text(rect.get_x() + rect.get_width() / 2, rect.get_height() + 1.5, f"{rect.get_height():.1f}%", ha="center", va="bottom", fontsize=8, color=SLATE)
    for rect in b2:
        ax.text(rect.get_x() + rect.get_width() / 2, rect.get_height() + 1.5, f"{rect.get_height():.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
    ax.set_xticks(idx)
    ax.set_xticklabels([f"{r.hub_id}\n{r.hub_name}" for r in w1.itertuples()], fontsize=9)
    ax.set_ylim(0, 124)
    ax.set_ylabel("Utilisation (%)", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.set_title("Hub Utilisation: Week 1 vs Week 2 (Roster Capacity = Agents × 7 × 40)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.legend(loc="upper left", ncol=2, frameon=True, fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "02_w1_w2_utilisation.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # 3. Week 2 Hold Reasons (Agent-Side vs Customer-Side)
    # ------------------------------------------------------------------
    w2_holds = holds[holds["date"] >= "2026-10-20"].groupby(["hub_id", "hub_name", "hold_category"], as_index=False)["count"].sum()
    piv_h = w2_holds.pivot(index=["hub_id", "hub_name"], columns="hold_category", values="count").fillna(0).reset_index().sort_values("hub_id")
    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=300)
    y = np.arange(len(piv_h))
    ax.barh(y, piv_h["Agent-Side"], color=RED, label="Agent-Side Holds (Late Dispatch, Not Attempted, Time Shortage)")
    ax.barh(y, piv_h["Customer-Side"], left=piv_h["Agent-Side"], color=BLUE, label="Customer-Side Holds")
    for i, r in piv_h.iterrows():
        tot = int(r["Agent-Side"] + r["Customer-Side"])
        pct = r["Agent-Side"] / tot * 100
        ax.text(tot + 14, i, f"{tot} ({pct:.0f}% agent)", va="center", fontsize=8.5, fontweight="bold" if r["hub_id"] == "H03" else "normal", color=NAVY)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.hub_id} {r.hub_name}" for r in piv_h.itertuples()], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 1140)
    ax.set_xlabel("Week 2 Hold Events", fontsize=9, fontweight="bold", color=NAVY)
    ax.set_title("Week 2 Hold Breakdown by Hub", fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=1, fontsize=7.5, frameon=True)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "03_w2_hold_reasons.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # 4. H05 High-Return Agents vs Network Norm
    # ------------------------------------------------------------------
    h05_ag = agents[agents["hub_id"] == "H05"].sort_values("return_ratio_pct", ascending=True)
    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=300)
    cols = [RED if r > 15 else EMERALD for r in h05_ag["return_ratio_pct"]]
    y = np.arange(len(h05_ag))
    ax.barh(y, h05_ag["return_ratio_pct"], color=cols)
    ax.axvline(15, color=RED, ls="--", lw=1.4, label="15% Threshold")
    for i, r in enumerate(h05_ag.itertuples()):
        lbl = f"{r.return_ratio_pct:.1f}% ({r.returned_attempts})"
        if r.tenure_days <= 30:
            lbl += " [<30d]"
        ax.text(r.return_ratio_pct + 0.5, i, lbl, va="center", fontsize=8, color=NAVY)
    ax.set_yticks(y)
    ax.set_yticklabels([r.agent_id for r in h05_ag.itertuples()], fontsize=8.5)
    ax.set_xlim(0, 34)
    ax.set_xlabel("Return Ratio (% of Assigned Attempts)", fontsize=9, fontweight="bold", color=NAVY)
    ax.set_title("H05 Brookside Agent Return Ratios (4 Agents = 72.9% of Returns)", fontsize=10.5, fontweight="bold", color=NAVY, pad=8)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "04_h05_agent_returns.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # 5. Forecast Demand & Peak Staffing Gap
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1), dpi=300)
    for r in hubs.itertuples():
        sub = fc[fc["hub_id"] == r.hub_id].sort_values("week_idx")
        ax1.plot(sub["week_idx"], sub["expected_orders"], marker="o", lw=2, label=f"{r.hub_id} {r.hub_name}")
    ax1.set_xticks([1, 2, 3, 4])
    ax1.set_xticklabels(["F-Wk1\nOct 27", "F-Wk2\nNov 03", "F-Wk3\nNov 10", "F-Wk4\nNov 17"], fontsize=8.5)
    ax1.set_ylim(1450, 2720)
    ax1.set_ylabel("Expected Orders / Week", fontsize=9, fontweight="bold", color=NAVY)
    ax1.set_title("4-Week Expected Order Demand", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=7.5, ncol=3, frameon=True)

    pk = fc[fc["week_idx"] == 3].sort_values("hub_id")
    ix = np.arange(len(pk))
    ax2.bar(ix - 0.18, pk["available_agents"], width=0.36, color=NAVY, label="Available Active (62)")
    ax2.bar(ix + 0.18, pk["required_ceil"], width=0.36, color=AMBER, label="Peak Required (63)")
    for i, r in enumerate(pk.itertuples()):
        gap_txt = f"{r.staffing_gap:+d}"
        gcol = RED if r.staffing_gap > 0 else EMERALD
        ax2.text(i + 0.18, r.required_ceil + 0.3, f"{r.required_ceil}\n({gap_txt})", ha="center", va="bottom", fontsize=8, fontweight="bold", color=gcol)
        ax2.text(i - 0.18, r.available_agents + 0.3, f"{r.available_agents}", ha="center", va="bottom", fontsize=8, color=NAVY)
    ax2.set_xticks(ix)
    ax2.set_xticklabels([f"{r.hub_id}\n{r.hub_name}" for r in pk.itertuples()], fontsize=8.5)
    ax2.set_ylim(0, 16)
    ax2.set_ylabel("Agents (FTE)", fontsize=9, fontweight="bold", color=NAVY)
    ax2.set_title("Peak Week (F-Wk3) Available vs Required Agents", fontsize=10.5, fontweight="bold", color=NAVY)
    ax2.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "05_forecast_and_gap.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # 6. Budget & Strategy Comparison
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(6.2, 4.0), dpi=300)
    strats = ["Manager Request\n(8 Fixed Hires)", "Strategy B\n(2 Moves + 3 Hires)", "Recommended Plan\n(2 Moves + 2 Hires\n+ H03 Hold Prog)"]
    one_time = np.array([40000, 19000, 29000]) / 1000
    sal_1m = np.array([135200, 50700, 33800]) / 1000
    x = np.arange(len(strats))
    ax.bar(x, one_time, width=0.48, color=NAVY, label="One-Time Costs (Hiring / Moves / Hold Prog)")
    ax.bar(x, sal_1m, width=0.48, bottom=one_time, color=AMBER, label="Month-1 New Agent Salary")
    ax.axhline(70, color=RED, ls="--", lw=2, label="Finance Budget Cap (BDT 70k)")
    totals = one_time + sal_1m
    for i, t in enumerate(totals):
        col = RED if t > 70 else EMERALD
        y_pos = t + 4 if t != 62.8 else t - 12
        txt_col = col if t != 62.8 else NAVY
        ax.text(i, y_pos, f"BDT {t:.1f}k", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=txt_col,
                bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85) if t == 62.8 else None)
    ax.set_xticks(x)
    ax.set_xticklabels(strats, fontsize=8.5)
    ax.set_ylim(0, 205)
    ax.set_ylabel("Month-1 Spend (BDT Thousands)", fontsize=9, fontweight="bold", color=NAVY)
    ax.set_title("Month-1 Cost vs BDT 70,000 Budget Cap", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    ax.legend(loc="upper right", fontsize=7.5)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "06_budget_comparison.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # 7. Pre vs Post-Plan Peak Utilisation (F-Wk3)
    # ------------------------------------------------------------------
    pk = fc[fc["week_idx"] == 3].sort_values("hub_id")
    fig, ax = plt.subplots(figsize=(7.2, 4.1), dpi=300)
    ix = np.arange(len(pk))
    bw = 0.38
    b1 = ax.bar(ix - bw / 2, pk["status_quo_util_pct"], width=bw, color="#EF4444", alpha=0.88, label="Status Quo Peak Util (%)")
    b2 = ax.bar(ix + bw / 2, pk["strategy_a_util_pct"], width=bw, color=EMERALD, label="Post-Plan Steady-State Util (%)")
    ax.axhline(85, color=RED, ls="--", lw=1.6, label="Planning Target (85%)")
    for r in b1:
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() - 6, f"{r.get_height():.1f}%", ha="center", va="top", fontsize=7.0, fontweight="bold", color="white")
    for r in b2:
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() - 6, f"{r.get_height():.1f}%", ha="center", va="top", fontsize=7.0, fontweight="bold", color="white")
    ax.set_xticks(ix)
    ax.set_xticklabels([f"{r.hub_id}\n{r.hub_name}" for r in pk.itertuples()], fontsize=8.5)
    ax.set_ylim(0, 122)
    ax.set_ylabel("Utilisation (%)", fontsize=9, fontweight="bold", color=NAVY)
    ax.set_title("Peak Week (F-Wk3) Hub Utilisation: Status Quo vs Recommended Plan", fontsize=10, fontweight="bold", color=NAVY, pad=8)
    ax.legend(loc="upper right", fontsize=7.5)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "07_pre_post_util.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # 8. Hub-wise Cost per Delivered Order (W1 vs W2)
    # ------------------------------------------------------------------
    c_agg = daily.groupby(["hub_id", "hub_name", "week"], as_index=False)[["labor_cost_bdt", "hold_cost_bdt", "return_cost_bdt", "total_cost_bdt", "delivered_attempts"]].sum()
    c_agg["cpdo"] = c_agg["total_cost_bdt"] / c_agg["delivered_attempts"]
    cw1 = c_agg[c_agg["week"] == "Week 1"].sort_values("hub_id")
    cw2 = c_agg[c_agg["week"] == "Week 2"].sort_values("hub_id")

    fig, ax = plt.subplots(figsize=(9.5, 4.1), dpi=300)
    ix = np.arange(len(cw1))
    bw = 0.36
    b1 = ax.bar(ix - bw / 2, cw1["cpdo"], width=bw, color="#94A3B8", label="Week 1 Cost / Delivered Order (BDT)")
    b2 = ax.bar(ix + bw / 2, cw2["cpdo"], width=bw, color=[RED if v > 37 else BLUE for v in cw2["cpdo"]], label="Week 2 Cost / Delivered Order (BDT)")
    for r in b1:
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.8, f"{r.get_height():.2f}", ha="center", va="bottom", fontsize=8, color=SLATE)
    for r in b2:
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.8, f"{r.get_height():.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
    ax.set_xticks(ix)
    ax.set_xticklabels([f"{r.hub_id}\n{r.hub_name}" for r in cw1.itertuples()], fontsize=9)
    ax.set_ylim(0, 62)
    ax.set_ylabel("BDT per Delivered Order", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.set_title("Hub Cost per Delivered Order: Week 1 vs Week 2 (H03 & H05 Outliers Driven by Holds/Returns)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    ax.legend(loc="upper right", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "08_cost_per_delivery.png", dpi=300)
    plt.close(fig)

    print(f"Generated 8 high-res charts in {CHART_DIR}")


if __name__ == "__main__":
    main()
