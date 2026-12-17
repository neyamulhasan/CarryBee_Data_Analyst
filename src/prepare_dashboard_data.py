"""Export verified, non-PII aggregated operational & forecast metrics for dashboards."""

import json
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "carrybee.db"
OUT_PATH = ROOT / "dashboard" / "dashboard_data.json"


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # 1. Hubs + headcount
    hubs = [dict(r) for r in conn.execute("""
        SELECT
            h.hub_id,
            h.hub_name,
            h.cluster,
            COUNT(a.agent_id) AS w1_agents,
            SUM(CASE WHEN a.active_status = 'Active' THEN 1 ELSE 0 END) AS w2_agents
        FROM hubs h
        JOIN agents a ON h.hub_id = a.hub_id
        GROUP BY h.hub_id, h.hub_name, h.cluster
        ORDER BY h.hub_id
    """).fetchall()]

    # 2. Daily hub metrics (orders created + attempt/outcome/cost metrics by event_date)
    daily_orders_map = {
        (r["order_date"], r["hub_id"]): r["orders_created"]
        for r in conn.execute("""
            SELECT DATE(created_at) AS order_date, hub_id, COUNT(*) AS orders_created
            FROM orders
            GROUP BY DATE(created_at), hub_id
        """).fetchall()
    }

    daily_agent_logs = conn.execute("""
        WITH agent_day AS (
            SELECT
                DATE(l.event_time) AS work_date,
                a.hub_id,
                l.agent_id,
                a.salary_type,
                SUM(CASE WHEN l.status = 'Assigned'  THEN 1 ELSE 0 END) AS assigned,
                SUM(CASE WHEN l.status = 'Delivered' THEN 1 ELSE 0 END) AS delivered,
                SUM(CASE WHEN l.status = 'Hold'      THEN 1 ELSE 0 END) AS holds,
                SUM(CASE WHEN l.status = 'Hold' AND l.hold_reason IN ('Late Dispatch', 'Not Attempted', 'Agent Time Shortage') THEN 1 ELSE 0 END) AS agent_holds,
                SUM(CASE WHEN l.status = 'Returned'  THEN 1 ELSE 0 END) AS returned
            FROM order_logs l
            JOIN agents a ON l.agent_id = a.agent_id
            GROUP BY DATE(l.event_time), a.hub_id, l.agent_id, a.salary_type
        ),
        agent_day_cost AS (
            SELECT
                ad.*,
                CASE
                    WHEN ad.salary_type = 'Fixed' THEN 650.0
                    ELSE 300.0 + ad.delivered * 14.0
                END AS labor_cost,
                ad.holds * 30.0 AS hold_cost,
                ad.returned * 55.0 AS return_cost
            FROM agent_day ad
        )
        SELECT
            work_date AS date,
            hub_id,
            COUNT(*) AS worked_agent_days,
            SUM(assigned) AS assigned_attempts,
            SUM(delivered) AS delivered_attempts,
            SUM(holds) AS hold_attempts,
            SUM(agent_holds) AS agent_side_holds,
            SUM(holds - agent_holds) AS customer_side_holds,
            SUM(returned) AS returned_attempts,
            ROUND(SUM(labor_cost), 2) AS labor_cost_bdt,
            ROUND(SUM(hold_cost), 2) AS hold_cost_bdt,
            ROUND(SUM(return_cost), 2) AS return_cost_bdt,
            ROUND(SUM(labor_cost + hold_cost + return_cost), 2) AS total_cost_bdt
        FROM agent_day_cost
        GROUP BY work_date, hub_id
        ORDER BY work_date, hub_id
    """).fetchall()

    daily_hub = []
    for r in daily_agent_logs:
        d = dict(r)
        d["orders_created"] = daily_orders_map.get((d["date"], d["hub_id"]), 0)
        d["week"] = "Week 1" if d["date"] <= "2026-10-19" else "Week 2"
        daily_hub.append(d)

    # 3. Daily hold reasons by hub
    daily_hold_reasons = [dict(r) for r in conn.execute("""
        SELECT
            DATE(l.event_time) AS date,
            a.hub_id,
            l.hold_reason,
            CASE WHEN l.hold_reason IN ('Late Dispatch', 'Not Attempted', 'Agent Time Shortage')
                 THEN 'Agent-Side' ELSE 'Customer-Side' END AS hold_category,
            COUNT(*) AS count
        FROM order_logs l
        JOIN agents a ON l.agent_id = a.agent_id
        WHERE l.status = 'Hold'
        GROUP BY DATE(l.event_time), a.hub_id, l.hold_reason
        ORDER BY DATE(l.event_time), a.hub_id, l.hold_reason
    """).fetchall()]

    # 4. Q4 Held order fates by hub
    held_fates = [dict(r) for r in conn.execute("""
        WITH held AS (SELECT DISTINCT order_id FROM order_logs WHERE status = 'Hold')
        SELECT
            o.hub_id,
            COUNT(*) AS total_held_orders,
            SUM(CASE WHEN o.final_status = 'Delivered' THEN 1 ELSE 0 END) AS finally_delivered,
            SUM(CASE WHEN o.final_status = 'Returned'  THEN 1 ELSE 0 END) AS finally_returned,
            SUM(CASE WHEN o.final_status = 'Hold'      THEN 1 ELSE 0 END) AS still_on_hold
        FROM held hq
        JOIN orders o ON hq.order_id = o.order_id
        GROUP BY o.hub_id
        ORDER BY o.hub_id
    """).fetchall()]

    # 5. Agent return summary (ID only, no personal names in public JSON)
    agent_returns = [dict(r) for r in conn.execute("""
        SELECT
            a.agent_id,
            a.hub_id,
            h.hub_name,
            h.cluster,
            a.salary_type,
            CAST(JULIANDAY('2026-10-26') - JULIANDAY(a.joining_date) AS INTEGER) AS tenure_days,
            a.active_status,
            SUM(CASE WHEN l.status = 'Assigned'  THEN 1 ELSE 0 END) AS assigned_attempts,
            SUM(CASE WHEN l.status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_attempts,
            SUM(CASE WHEN l.status = 'Hold'      THEN 1 ELSE 0 END) AS hold_attempts,
            SUM(CASE WHEN l.status = 'Returned'  THEN 1 ELSE 0 END) AS returned_attempts,
            ROUND(SUM(CASE WHEN l.status = 'Returned' THEN 1 ELSE 0 END) * 100.0 /
                  SUM(CASE WHEN l.status = 'Assigned' THEN 1 ELSE 0 END), 2) AS return_ratio_pct
        FROM agents a
        JOIN hubs h ON a.hub_id = h.hub_id
        JOIN order_logs l ON a.agent_id = l.agent_id
        GROUP BY a.agent_id
        ORDER BY return_ratio_pct DESC
    """).fetchall()]

    # 6. Forecast weekly (Status Quo + Strategy A)
    ratios = {
        r["hub_id"]: r["ratio"]
        for r in conn.execute("""
            SELECT o.hub_id,
                   SUM(CASE WHEN l.status='Assigned' THEN 1 ELSE 0 END) * 1.0 / COUNT(DISTINCT o.order_id) AS ratio
            FROM orders o JOIN order_logs l ON o.order_id = l.order_id
            GROUP BY o.hub_id
        """).fetchall()
    }
    active_map = {h["hub_id"]: h["w2_agents"] for h in hubs}
    hub_meta = {h["hub_id"]: h for h in hubs}

    # H03 ratios under Hold Programme: base 1.3509, W2 ramp (25% of ag holds removed) 1.2895, W3-4 full (50% removed) 1.2281
    h03_ratio_base = ratios["H03"]
    h03_ratio_ramp = (5332 - 0.25 * 969) / 3947
    h03_ratio_full = (5332 - 0.50 * 969) / 3947

    fc_rows = conn.execute("""
        SELECT hub_id, week_start, week_end, expected_orders
        FROM volume_forecast
        ORDER BY week_start, hub_id
    """).fetchall()

    week_labels = {
        "2026-10-27": "F-Wk1 (Oct 27–Nov 02)",
        "2026-11-03": "F-Wk2 (Nov 03–Nov 09)",
        "2026-11-10": "F-Wk3 (Nov 10–Nov 16)",
        "2026-11-17": "F-Wk4 (Nov 17–Nov 23)",
    }
    week_idx_map = {"2026-10-27": 1, "2026-11-03": 2, "2026-11-10": 3, "2026-11-17": 4}

    forecast_weekly = []
    for r in fc_rows:
        hid = r["hub_id"]
        ws = r["week_start"]
        wk_i = week_idx_map[ws]
        eo = r["expected_orders"]
        ratio = ratios[hid]
        exp_att = round(eo * ratio, 1)
        req_exact = round(exp_att / 238.0, 2)
        req_ceil = math.ceil(exp_att / 238.0)
        avail = active_map[hid]
        sq_util = round(exp_att * 100.0 / (avail * 280.0), 2)

        # Strategy A post-intervention values
        if hid == "H01":
            sa_fte, sa_ratio = 12.0, ratio
        elif hid == "H02":
            sa_fte, sa_ratio = 9.0, ratio
        elif hid == "H03":
            sa_fte = 12.0
            sa_ratio = h03_ratio_base if wk_i == 1 else (h03_ratio_ramp if wk_i == 2 else h03_ratio_full)
        elif hid == "H04":
            sa_fte = 10.2 if wk_i == 1 else 11.0
            sa_ratio = ratio
        elif hid == "H05":
            sa_fte, sa_ratio = 11.0, ratio
        else:
            sa_fte, sa_ratio = 9.0, ratio

        sa_att = round(eo * sa_ratio, 1)
        sa_util = round(sa_att * 100.0 / (sa_fte * 280.0), 2)

        forecast_weekly.append({
            "hub_id": hid,
            "hub_name": hub_meta[hid]["hub_name"],
            "cluster": hub_meta[hid]["cluster"],
            "week_idx": wk_i,
            "week_label": week_labels[ws],
            "week_start": ws,
            "week_end": r["week_end"],
            "expected_orders": eo,
            "att_per_order": round(ratio, 4),
            "expected_attempts": round(exp_att),
            "available_agents": avail,
            "required_exact": req_exact,
            "required_ceil": req_ceil,
            "staffing_gap": req_ceil - avail,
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
        "held_order_fates": held_fates,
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
    conn.close()


if __name__ == "__main__":
    main()
