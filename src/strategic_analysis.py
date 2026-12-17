"""Phase 4: Strategic Analysis (Q8-Q10) Financial & Operational Modeling."""

import math
import sqlite3
from pathlib import Path

DB_PATH = Path("/home/linux/CarryBee_Data_Analyst/data/carrybee.db")


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Pull base operational metrics per hub (14-day & W2)
    hubs = conn.execute("""
        WITH active_hc AS (
            SELECT hub_id, COUNT(*) AS active_agents
            FROM agents
            WHERE active_status = 'Active'
            GROUP BY hub_id
        ),
        ord_stats AS (
            SELECT
                hub_id,
                COUNT(*) AS total_orders,
                SUM(CASE WHEN final_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders
            FROM orders
            GROUP BY hub_id
        ),
        log_stats AS (
            SELECT
                a.hub_id,
                SUM(CASE WHEN l.status = 'Assigned' THEN 1 ELSE 0 END) AS total_attempts,
                SUM(CASE WHEN l.status = 'Delivered' THEN 1 ELSE 0 END) AS total_delivered,
                SUM(CASE WHEN l.status = 'Hold' THEN 1 ELSE 0 END) AS total_holds,
                SUM(CASE WHEN l.status = 'Hold' AND l.hold_reason IN ('Late Dispatch', 'Not Attempted', 'Agent Time Shortage') THEN 1 ELSE 0 END) AS agent_holds,
                SUM(CASE WHEN l.status = 'Returned' THEN 1 ELSE 0 END) AS total_returns,
                SUM(CASE WHEN DATE(l.event_time) >= '2026-10-20' AND l.status = 'Assigned' THEN 1 ELSE 0 END) AS w2_attempts,
                SUM(CASE WHEN DATE(l.event_time) >= '2026-10-20' AND l.status = 'Delivered' THEN 1 ELSE 0 END) AS w2_delivered,
                SUM(CASE WHEN DATE(l.event_time) >= '2026-10-20' AND l.status = 'Hold' THEN 1 ELSE 0 END) AS w2_holds,
                SUM(CASE WHEN DATE(l.event_time) >= '2026-10-20' AND l.status = 'Hold' AND l.hold_reason IN ('Late Dispatch', 'Not Attempted', 'Agent Time Shortage') THEN 1 ELSE 0 END) AS w2_agent_holds,
                SUM(CASE WHEN DATE(l.event_time) >= '2026-10-20' AND l.status = 'Returned' THEN 1 ELSE 0 END) AS w2_returns
            FROM order_logs l
            JOIN agents a ON l.agent_id = a.agent_id
            GROUP BY a.hub_id
        )
        SELECT
            h.hub_id, h.hub_name, h.cluster,
            ah.active_agents,
            os.total_orders,
            ls.*,
            ROUND(ls.w2_attempts * 100.0 / (ah.active_agents * 280), 2) AS w2_util_pct,
            ROUND(ls.total_attempts * 1.0 / os.total_orders, 4) AS att_per_ord_14d
        FROM hubs h
        JOIN active_hc ah ON h.hub_id = ah.hub_id
        JOIN ord_stats os ON h.hub_id = os.hub_id
        JOIN log_stats ls ON h.hub_id = ls.hub_id
        ORDER BY h.hub_id
    """).fetchall()

    forecasts = conn.execute("""
        SELECT hub_id, week_start, week_end, expected_orders
        FROM volume_forecast
        ORDER BY hub_id, week_start
    """).fetchall()

    fc_by_hub = {}
    for f in forecasts:
        fc_by_hub.setdefault(f["hub_id"], []).append(dict(f))

    print("=== 1. STATUS QUO FORECAST UTILISATION (NO CHANGES) ===")
    for h in hubs:
        hid = h["hub_id"]
        av = h["active_agents"]
        ratio = h["att_per_ord_14d"]
        utils = []
        reqs = []
        for f in fc_by_hub[hid]:
            exp_att = f["expected_orders"] * ratio
            utils.append(round(exp_att * 100.0 / (av * 280), 2))
            reqs.append(round(exp_att / 238.0, 2))
        print(f"{hid} ({h['hub_name']:10s}, {h['cluster']}, av={av:2d}, W2={h['w2_util_pct']:5.2f}%): "
              f"Fcst Util% = {utils}, Exact Req = {reqs}, Peak Ceil = {math.ceil(max(reqs))}, Gap = {math.ceil(max(reqs)) - av:+d}")

    # ------------------------------------------------------------------
    # 2. H03 RIVERSIDE HOLD REDUCTION PROGRAMME IMPACT MODELING
    # ------------------------------------------------------------------
    print("\n=== 2. H03 RIVERSIDE HOLD REDUCTION PROGRAMME MODEL ===")
    h03 = [h for h in hubs if h["hub_id"] == "H03"][0]
    # Check relationship between holds, attempts, and returns at H03
    h03_orders = h03["total_orders"]
    h03_att = h03["total_attempts"]
    h03_holds = h03["total_holds"]
    h03_agent_holds = h03["agent_holds"]
    h03_cust_holds = h03_holds - h03_agent_holds

    # Check how many 3rd-attempt returns occurred on orders that had agent-side holds at H03
    h03_ret_detail = conn.execute("""
        WITH h03_held AS (
            SELECT
                o.order_id,
                o.final_status,
                SUM(CASE WHEN l.status='Hold' THEN 1 ELSE 0 END) AS total_holds,
                SUM(CASE WHEN l.status='Hold' AND l.hold_reason IN ('Late Dispatch', 'Not Attempted', 'Agent Time Shortage') THEN 1 ELSE 0 END) AS ag_holds,
                MAX(l.attempt_no) AS max_attempt
            FROM orders o
            JOIN order_logs l ON o.order_id = l.order_id
            WHERE o.hub_id = 'H03'
            GROUP BY o.order_id, o.final_status
        )
        SELECT
            COUNT(*) AS orders,
            SUM(CASE WHEN total_holds > 0 AND final_status = 'Returned' THEN 1 ELSE 0 END) AS held_then_returned,
            SUM(CASE WHEN ag_holds > 0 AND final_status = 'Returned' AND max_attempt = 3 THEN 1 ELSE 0 END) AS ag_held_att3_returned,
            SUM(CASE WHEN ag_holds > 0 THEN ag_holds ELSE 0 END) AS sum_ag_holds,
            SUM(CASE WHEN total_holds > 0 THEN total_holds ELSE 0 END) AS sum_holds
        FROM h03_held
    """).fetchone()
    print("H03 14-day breakdown:", dict(h03_ret_detail))

    # Compare H03 attempt breakdown
    # Notice: every order has 1 initial attempt + 1 reattempt for each hold (except Oct 26 holds still pending).
    # In 14 days, H03 had 3947 orders + 1501 holds = 5448 potential attempts (minus 116 still on hold on Oct 26 = 5332 actual attempts!).
    # Steady-state attempts per order = 1 + (expected holds per order).
    # Or using observed ratio: extra attempts above 1.0 = 0.3509 per order (1385 reattempts / 3947 orders).
    # Agent-side share of 14-day holds at H03:
    ag_share_14d = h03_agent_holds / h03_holds
    w2_ag_share = h03["w2_agent_holds"] / h03["w2_holds"]
    print(f"H03 14-day holds={h03_holds}, agent-side={h03_agent_holds} ({ag_share_14d*100:.2f}%)")
    print(f"H03 W2 holds={h03['w2_holds']}, agent-side={h03['w2_agent_holds']} ({w2_ag_share*100:.2f}%)")

    # Under 50% reduction in agent-side holds:
    # 14-day holds drop by 0.5 * ag_share_14d = ~31.3% (from 1501 to 1501 - 0.5*941 = 1030.5)
    # Wait: let's check exact 14d agent holds!
    new_14d_holds = h03_holds - 0.5 * h03_agent_holds
    # Hold reduction also reduces reattempts proportionally (since each hold creates ~1 reattempt, or using (att_per_ord - 1) scaled by new_holds / old_holds)
    # Even simpler: 1 order + 1 reattempt per hold -> ratio_14d = 1.3509; removing 0.5 * h03_agent_holds holds removes ~0.5 * h03_agent_holds attempts!
    # Wait: if an order held twice doesn't get held the 1st time, it might not get held at all; conservatively, 1 hold removed = 1 attempt removed:
    new_ratio_14d = (h03_att - 0.5 * h03_agent_holds) / h03_orders
    # Also compute using W2 hold rate (64.42% agent-side -> 32.21% fewer holds):
    new_ratio_w2_adj = 1 + (h03["att_per_ord_14d"] - 1) * (1 - 0.5 * ag_share_14d)
    print(f"H03 post-programme att/order (1 hold removed = 1 attempt removed): {new_ratio_14d:.4f}")
    print(f"H03 post-programme att/order (proportional scaling):              {new_ratio_w2_adj:.4f}")

    for f in fc_by_hub["H03"]:
        eo = f["expected_orders"]
        att_before = eo * h03["att_per_ord_14d"]
        att_after = eo * new_ratio_14d
        req_after = att_after / 238.0
        util_after_12 = att_after * 100.0 / (12 * 280)
        print(f"  H03 {f['week_start']}: orders={eo} | before_att={att_before:.0f} (req {att_before/238:.2f}, util@12={att_before*100/3360:.1f}%) "
              f"| after_full_effect_att={att_after:.0f} (req {req_after:.2f}, util@12={util_after_12:.1f}%)")

    # Monthly savings at H03 once Hold Programme reaches full effect (4 weeks = 28 days, 14 days ramp + 14 days full, or steady-state monthly)
    # In W2, H03 had 563 agent-side holds/week -> 50% reduction = 281.5 holds saved/week!
    # Over 14 days of full effect (F-Wk3 & F-Wk4) + partial effect during ramp (say 50% linear ramp over first 14 days = 25% avg in W1-W2):
    w2_ag_holds_per_ord = h03["w2_agent_holds"] / 2190.0
    avg_14d_ag_holds_per_ord = h03_agent_holds / h03_orders
    print(f"H03 agent holds per order: 14d={avg_14d_ag_holds_per_ord:.4f}, W2={w2_ag_holds_per_ord:.4f}")

    fc_h03_total_orders = sum(f["expected_orders"] for f in fc_by_hub["H03"])
    fc_h03_w3_w4_orders = sum(f["expected_orders"] for f in fc_by_hub["H03"][2:])
    fc_h03_w1_w2_orders = sum(f["expected_orders"] for f in fc_by_hub["H03"][:2])

    # Conservative: 0% effect during 14-day ramp (W1-W2), 50% reduction in W3-W4; AND steady-state 4-week savings
    holds_saved_w3_w4_only = fc_h03_w3_w4_orders * avg_14d_ag_holds_per_ord * 0.5
    holds_saved_with_linear_ramp = (fc_h03_w1_w2_orders * avg_14d_ag_holds_per_ord * 0.25) + holds_saved_w3_w4_only
    holds_saved_steady_state_month = fc_h03_total_orders * avg_14d_ag_holds_per_ord * 0.5

    # Estimate return reduction: at H03, 165 of 1184 held orders returned (13.94%), and attempt-3 returns were 116? Let's check exact attempt-3 returns at H03!
    h03_att3_ret = conn.execute("""
        SELECT COUNT(*) FROM order_logs l JOIN orders o ON l.order_id = o.order_id
        WHERE o.hub_id='H03' AND l.status='Returned' AND l.attempt_no=3
    """).fetchone()[0]
    print(f"H03 attempt-3 returns in 14d: {h03_att3_ret} out of {h03['total_returns']} total returns ({h03_att3_ret/h03['total_returns']*100:.1f}%)")
    print(f"H03 holds saved: W3-W4 only={holds_saved_w3_w4_only:.0f} (BDT {holds_saved_w3_w4_only*30:,.0f}), "
          f"Linear ramp={holds_saved_with_linear_ramp:.0f} (BDT {holds_saved_with_linear_ramp*30:,.0f}), "
          f"Steady-state month={holds_saved_steady_state_month:.0f} (BDT {holds_saved_steady_state_month*30:,.0f})")

    # ------------------------------------------------------------------
    # 3. FIXED VS VARIABLE COST COMPARISON FOR NEW HIRES
    # ------------------------------------------------------------------
    print("\n=== 3. FIXED VS VARIABLE NEW HIRE MONTHLY COST COMPARISON ===")
    # Fixed: 5000 hiring + 16900 salary = 21900 for 1 month (26 working days)
    # Variable: 5000 hiring + 26 * 300 daily allowance + deliveries * 14
    # Break-even monthly deliveries: (16900 - 7800) / 14 = 650 deliveries/month = 25.0 deliveries/day
    for deliv_per_day in [20, 22, 25, 28, 30, 31, 34]:
        var_sal = 26 * 300 + (26 * deliv_per_day) * 14
        print(f"  At {deliv_per_day} deliveries/day (26 days = {26*deliv_per_day} deliv): "
              f"Fixed=BDT 16,900 (total w/ hiring BDT 21,900) | Variable=BDT {var_sal:,} (total w/ hiring BDT {var_sal+5000:,})")

    # ------------------------------------------------------------------
    # 4. EVALUATE ALL BUDGET ALLOCATION STRATEGIES (CAP = BDT 70,000)
    # ------------------------------------------------------------------
    print("\n=== 4. BUDGET SCENARIOS (CAP = BDT 70,000) ===")
    scenarios = [
        ("Status Quo (Do Nothing)", 0, 0, 0),
        ("Manager Request: Hire 8 Fixed Agents (REJECT - Over Budget)", 0, 8, 0),
        ("Strategy A: Move 2 (H02->H01) + Hire 2 Fixed (H04) + Hold Prog (H03)", 2, 2, 1),
        ("Strategy B: Move 2 (H02->H01) + Hire 3 Fixed (2 H04, 1 H03) [No Hold Prog]", 2, 3, 0),
        ("Strategy C: Move 2 (H02->H01) + Hire 1 Fixed (H04) + Hire 1 Fixed (H03) + Hold Prog (H03)", 2, 2, 1),
    ]
    for name, moves, hires_fixed, hold_prog in scenarios:
        one_time = moves * 2000 + hires_fixed * 5000 + hold_prog * 15000
        salary_1m = hires_fixed * 16900
        total = one_time + salary_1m
        status = "WITHIN BUDGET" if total <= 70000 else f"OVER BY BDT {total - 70000:,}"
        print(f"  {name}:\n    One-time=BDT {one_time:,}, 1-Mo Salary=BDT {salary_1m:,}, Total=BDT {total:,} ({status}), Remaining=BDT {70000-total:,}")

    conn.close()


if __name__ == "__main__":
    main()
