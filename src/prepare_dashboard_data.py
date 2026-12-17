"""Export verified, non-PII aggregated operational & forecast metrics for dashboards (Pandas)."""

from __future__ import annotations

import json
import math
from pathlib import Path

from analytics_engine import AGENT_SIDE_REASONS, compute_q4, compute_q5, compute_q7, load_datasets

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "dashboard" / "dashboard_data.json"


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    ds = load_datasets()

    # 1. Hubs + headcount
    hc = ds.agents.groupby("hub_id", as_index=False).agg(
        w1_agents=("agent_id", "count"),
        w2_agents=("active_status", lambda s: int((s == "Active").sum())),
    )
    hubs = ds.hubs.merge(hc, on="hub_id").sort_values("hub_id").to_dict(orient="records")

    # 2. Daily hub metrics
    ord_daily = ds.orders.groupby(["created_date", "hub_id"], as_index=False).size()
    daily_orders_map = {(r.created_date, r.hub_id): int(r.size) for r in ord_daily.itertuples(index=False)}

    logs = ds.order_logs.merge(ds.agents[["agent_id", "hub_id", "salary_type"]], on="agent_id", how="left")
    logs["assigned"] = (logs["status"] == "Assigned").astype(int)
    logs["delivered"] = (logs["status"] == "Delivered").astype(int)
    logs["holds"] = (logs["status"] == "Hold").astype(int)
    logs["agent_holds"] = ((logs["status"] == "Hold") & logs["hold_reason"].isin(AGENT_SIDE_REASONS)).astype(int)
    logs["returned"] = (logs["status"] == "Returned").astype(int)

    agent_day = logs.groupby(["event_date", "hub_id", "agent_id", "salary_type"], as_index=False)[
        ["assigned", "delivered", "holds", "agent_holds", "returned"]
    ].sum()
    agent_day["labor_cost"] = agent_day.apply(
        lambda r: 650.0 if r["salary_type"] == "Fixed" else 300.0 + r["delivered"] * 14.0, axis=1
    )
    agent_day["hold_cost"] = agent_day["holds"] * 30.0
    agent_day["return_cost"] = agent_day["returned"] * 55.0

    hub_day = (
        agent_day.groupby(["event_date", "hub_id"], as_index=False)
        .agg(
            worked_agent_days=("agent_id", "count"),
            assigned_attempts=("assigned", "sum"),
            delivered_attempts=("delivered", "sum"),
            hold_attempts=("holds", "sum"),
            agent_side_holds=("agent_holds", "sum"),
            returned_attempts=("returned", "sum"),
            labor_cost_bdt=("labor_cost", "sum"),
            hold_cost_bdt=("hold_cost", "sum"),
            return_cost_bdt=("return_cost", "sum"),
        )
        .sort_values(["event_date", "hub_id"])
    )

    daily_hub = []
    for r in hub_day.itertuples(index=False):
        daily_hub.append({
            "date": r.event_date,
            "hub_id": r.hub_id,
            "worked_agent_days": int(r.worked_agent_days),
            "assigned_attempts": int(r.assigned_attempts),
            "delivered_attempts": int(r.delivered_attempts),
            "hold_attempts": int(r.hold_attempts),
            "agent_side_holds": int(r.agent_side_holds),
            "customer_side_holds": int(r.hold_attempts - r.agent_side_holds),
            "returned_attempts": int(r.returned_attempts),
            "labor_cost_bdt": round(float(r.labor_cost_bdt), 2),
            "hold_cost_bdt": round(float(r.hold_cost_bdt), 2),
            "return_cost_bdt": round(float(r.return_cost_bdt), 2),
            "total_cost_bdt": round(float(r.labor_cost_bdt + r.hold_cost_bdt + r.return_cost_bdt), 2),
            "orders_created": daily_orders_map.get((r.event_date, r.hub_id), 0),
            "week": "Week 1" if r.event_date <= "2026-10-19" else "Week 2",
        })

    # 3. Daily hold reasons by hub
    holds_df = logs[logs["status"] == "Hold"].copy()
    holds_df["hold_category"] = holds_df["hold_reason"].apply(
        lambda x: "Agent-Side" if x in AGENT_SIDE_REASONS else "Customer-Side"
    )
    hr_agg = (
        holds_df.groupby(["event_date", "hub_id", "hold_reason", "hold_category"], as_index=False)
        .size()
        .rename(columns={"event_date": "date", "size": "count"})
        .sort_values(["date", "hub_id", "hold_reason"])
    )
    daily_hold_reasons = hr_agg.to_dict(orient="records")

    # 4. Q4 Held order fates by hub
    held_order_fates = [
        {
            "hub_id": r["hub_id"],
            "total_held_orders": r["total_held_orders"],
            "finally_delivered": r["finally_delivered"],
            "finally_returned": r["finally_returned"],
            "still_on_hold": r["still_on_hold"],
        }
        for r in compute_q4(ds)
    ]

    # 5. Agent return summary (ID only, no personal names in public JSON)
    agent_returns = [
        {
            "agent_id": r["agent_id"],
            "hub_id": r["hub_id"],
            "hub_name": r["hub_name"],
            "cluster": r["cluster"],
            "salary_type": r["salary_type"],
            "tenure_days": r["tenure_days_on_oct26"],
            "active_status": r["active_status"],
            "assigned_attempts": r["assigned_attempts"],
            "delivered_attempts": r["delivered_attempts"],
            "hold_attempts": r["hold_attempts"],
            "returned_attempts": r["returned_attempts"],
            "return_ratio_pct": r["return_ratio_pct"],
        }
        for r in compute_q5(ds, include_all=True)
    ]

    # 6. Forecast weekly (Status Quo + Strategy A)
    q7 = compute_q7(ds)
    h03_logs = logs[logs["hub_id"] == "H03"]
    h03_orders = int((ds.orders["hub_id"] == "H03").sum())
    h03_att = int((h03_logs["status"] == "Assigned").sum())
    h03_ag_holds = int(h03_logs["is_ag_hold"].sum()) if "is_ag_hold" in h03_logs else int(
        ((h03_logs["status"] == "Hold") & h03_logs["hold_reason"].isin(AGENT_SIDE_REASONS)).sum()
    )
    h03_ratio_base = h03_att / h03_orders
    h03_ratio_ramp = (h03_att - 0.25 * h03_ag_holds) / h03_orders
    h03_ratio_full = (h03_att - 0.50 * h03_ag_holds) / h03_orders

    week_labels = {
        "2026-10-27": "F-Wk1 (Oct 27–Nov 02)",
        "2026-11-03": "F-Wk2 (Nov 03–Nov 09)",
        "2026-11-10": "F-Wk3 (Nov 10–Nov 16)",
        "2026-11-17": "F-Wk4 (Nov 17–Nov 23)",
    }
    week_idx_map = {"2026-10-27": 1, "2026-11-03": 2, "2026-11-10": 3, "2026-11-17": 4}

    forecast_weekly = []
    for r in sorted(q7, key=lambda x: (x["week_start"], x["hub_id"])):
        hid = r["hub_id"]
        ws = r["week_start"]
        wk_i = week_idx_map[ws]
        eo = r["expected_orders"]
        ratio = r["hist_attempts_per_order"]
        # Use unrounded ratio from orders/logs for exact parity
        exact_att = eo * (h03_ratio_base if hid == "H03" else (
            int((logs[logs["hub_id"] == hid]["status"] == "Assigned").sum()) / int((ds.orders["hub_id"] == hid).sum())
        ))
        avail = r["available_agents"]
        sq_util = round(exact_att * 100.0 / (avail * 280.0), 2)

        if hid == "H01":
            sa_fte, sa_ratio = 12.0, exact_att / eo
        elif hid == "H02":
            sa_fte, sa_ratio = 9.0, exact_att / eo
        elif hid == "H03":
            sa_fte = 12.0
            sa_ratio = h03_ratio_base if wk_i == 1 else (h03_ratio_ramp if wk_i == 2 else h03_ratio_full)
        elif hid == "H04":
            sa_fte = 10.2 if wk_i == 1 else 11.0
            sa_ratio = exact_att / eo
        elif hid == "H05":
            sa_fte, sa_ratio = 11.0, exact_att / eo
        else:
            sa_fte, sa_ratio = 9.0, exact_att / eo

        sa_att = round(eo * sa_ratio, 1)
        sa_util = round(sa_att * 100.0 / (sa_fte * 280.0), 2)

        forecast_weekly.append({
            "hub_id": hid,
            "hub_name": r["hub_name"],
            "cluster": r["cluster"],
            "week_idx": wk_i,
            "week_label": week_labels[ws],
            "week_start": ws,
            "week_end": r["week_end"],
            "expected_orders": eo,
            "att_per_order": ratio,
            "expected_attempts": round(round(exact_att, 1)),
            "available_agents": avail,
            "required_exact": r["required_agents_exact"],
            "required_ceil": r["required_agents_ceil"],
            "staffing_gap": r["staffing_gap"],
            "status_quo_util_pct": sq_util,
            "strategy_a_fte": sa_fte,
            "strategy_a_attempts": round(sa_att),
            "strategy_a_util_pct": sa_util,
        })

    payload = {
        "metadata": {
            "case_company": "Delivery - On The Go (CarryBee Express Ltd)",
            "operational_period": "2026-10-13 to 2026-10-26",
            "forecast_period": "2026-10-27 to 2026-11-23",
            "standard_daily_attempts": 40,
            "target_utilisation": 0.85,
            "budget_cap_bdt": 70000,
        },
        "hubs": hubs,
        "daily_hub": daily_hub,
        "daily_hold_reasons": daily_hold_reasons,
        "held_order_fates": held_order_fates,
        "agent_returns": agent_returns,
        "forecast_weekly": forecast_weekly,
        "strategy_comparison": [
            {
                "strategy": "Manager Request (8 Fixed Hires)",
                "transfers": 0,
                "new_hires": 8,
                "hold_programme": 0,
                "one_time_cost": 40000,
                "month1_salary": 135200,
                "total_cost": 175200,
                "remaining_budget": -105200,
                "status": "Rejected (Over Budget)",
            },
            {
                "strategy": "Strategy B (2 Moves + 3 Fixed Hires)",
                "transfers": 2,
                "new_hires": 3,
                "hold_programme": 0,
                "one_time_cost": 19000,
                "month1_salary": 50700,
                "total_cost": 69700,
                "remaining_budget": 300,
                "status": "Feasible (Leaves H03 Unfixed)",
            },
            {
                "strategy": "Recommended: Strategy A",
                "transfers": 2,
                "new_hires": 2,
                "hold_programme": 1,
                "one_time_cost": 29000,
                "month1_salary": 33800,
                "total_cost": 62800,
                "remaining_budget": 7200,
                "status": "Optimal (Fixes Root Causes)",
            },
        ],
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"Exported dashboard data to {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
