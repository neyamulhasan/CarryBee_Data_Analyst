"""Phase 4: Strategic Analysis (Q8-Q10) Financial & Operational Modeling."""

from __future__ import annotations

import math

from analytics_engine import AGENT_SIDE_REASONS, load_datasets


def main() -> None:
    ds = load_datasets()
    active_hc = ds.agents.groupby("hub_id", as_index=False).agg(
        active_agents=("active_status", lambda s: int((s == "Active").sum()))
    )
    ord_stats = ds.orders.groupby("hub_id", as_index=False).agg(
        total_orders=("order_id", "count"),
        returned_orders=("final_status", lambda s: int((s == "Returned").sum())),
    )

    logs = ds.order_logs.merge(ds.agents[["agent_id", "hub_id"]], on="agent_id", how="left")
    logs["is_w2"] = logs["event_date"] >= "2026-10-20"
    logs["is_ag_hold"] = (logs["status"] == "Hold") & logs["hold_reason"].isin(AGENT_SIDE_REASONS)

    log_stats = logs.groupby("hub_id", as_index=False).agg(
        total_attempts=("status", lambda s: int((s == "Assigned").sum())),
        total_delivered=("status", lambda s: int((s == "Delivered").sum())),
        total_holds=("status", lambda s: int((s == "Hold").sum())),
        agent_holds=("is_ag_hold", "sum"),
        total_returns=("status", lambda s: int((s == "Returned").sum())),
        w2_attempts=("status", lambda s: int(((s == "Assigned") & logs.loc[s.index, "is_w2"]).sum())),
        w2_holds=("status", lambda s: int(((s == "Hold") & logs.loc[s.index, "is_w2"]).sum())),
        w2_agent_holds=("is_ag_hold", lambda s: int((s & logs.loc[s.index, "is_w2"]).sum())),
    )

    hubs_df = ds.hubs.merge(active_hc, on="hub_id").merge(ord_stats, on="hub_id").merge(log_stats, on="hub_id").sort_values("hub_id")
    hubs_df["w2_util_pct"] = (hubs_df["w2_attempts"] * 100.0 / (hubs_df["active_agents"] * 280.0)).round(2)
    hubs_df["att_per_ord_14d"] = (hubs_df["total_attempts"] / hubs_df["total_orders"]).round(4)

    fc_by_hub: dict[str, list[dict]] = {}
    for f in ds.volume_forecast.sort_values(["hub_id", "week_start"]).to_dict(orient="records"):
        fc_by_hub.setdefault(f["hub_id"], []).append(f)

    print("=== 1. STATUS QUO FORECAST UTILISATION (NO CHANGES) ===")
    for h in hubs_df.to_dict(orient="records"):
        hid = h["hub_id"]
        av = int(h["active_agents"])
        ratio = float(h["att_per_ord_14d"])
        utils, reqs = [], []
        for f in fc_by_hub[hid]:
            exp_att = f["expected_orders"] * ratio
            utils.append(round(exp_att * 100.0 / (av * 280.0), 2))
            reqs.append(round(exp_att / 238.0, 2))
        print(
            f"{hid} ({h['hub_name']:10s}, {h['cluster']}, av={av:2d}, W2={h['w2_util_pct']:5.2f}%): "
            f"Fcst Util% = {utils}, Exact Req = {reqs}, Peak Ceil = {math.ceil(max(reqs))}, Gap = {math.ceil(max(reqs)) - av:+d}"
        )

    print("\n=== 2. H03 RIVERSIDE HOLD REDUCTION PROGRAMME MODEL ===")
    h03 = hubs_df[hubs_df["hub_id"] == "H03"].iloc[0]
    h03_orders = int(h03["total_orders"])
    h03_att = int(h03["total_attempts"])
    h03_holds = int(h03["total_holds"])
    h03_agent_holds = int(h03["agent_holds"])

    h03_logs = logs[logs["hub_id"] == "H03"]
    h03_held = h03_logs.groupby("order_id", as_index=False).agg(
        total_holds=("status", lambda s: int((s == "Hold").sum())),
        ag_holds=("is_ag_hold", "sum"),
        max_attempt=("attempt_no", "max"),
    ).merge(ds.orders[["order_id", "final_status"]], on="order_id")

    h03_ret_detail = {
        "orders": len(h03_held),
        "held_then_returned": int(((h03_held["total_holds"] > 0) & (h03_held["final_status"] == "Returned")).sum()),
        "ag_held_att3_returned": int(
            ((h03_held["ag_holds"] > 0) & (h03_held["final_status"] == "Returned") & (h03_held["max_attempt"] == 3)).sum()
        ),
        "sum_ag_holds": int(h03_held.loc[h03_held["ag_holds"] > 0, "ag_holds"].sum()),
        "sum_holds": int(h03_held.loc[h03_held["total_holds"] > 0, "total_holds"].sum()),
    }
    print("H03 14-day breakdown:", h03_ret_detail)

    ag_share_14d = h03_agent_holds / h03_holds
    w2_ag_share = int(h03["w2_agent_holds"]) / int(h03["w2_holds"])
    print(f"H03 14-day holds={h03_holds}, agent-side={h03_agent_holds} ({ag_share_14d*100:.2f}%)")
    print(f"H03 W2 holds={int(h03['w2_holds'])}, agent-side={int(h03['w2_agent_holds'])} ({w2_ag_share*100:.2f}%)")

    new_ratio_14d = (h03_att - 0.5 * h03_agent_holds) / h03_orders
    new_ratio_w2_adj = 1 + (float(h03["att_per_ord_14d"]) - 1) * (1 - 0.5 * ag_share_14d)
    print(f"H03 post-programme att/order (1 hold removed = 1 attempt removed): {new_ratio_14d:.4f}")
    print(f"H03 post-programme att/order (proportional scaling):              {new_ratio_w2_adj:.4f}")

    for f in fc_by_hub["H03"]:
        eo = f["expected_orders"]
        att_before = eo * float(h03["att_per_ord_14d"])
        att_after = eo * new_ratio_14d
        print(
            f"  H03 {f['week_start']}: orders={eo} | before_att={att_before:.0f} (req {att_before/238:.2f}, util@12={att_before*100/3360:.1f}%) "
            f"| after_full_effect_att={att_after:.0f} (req {att_after/238:.2f}, util@12={att_after*100/3360:.1f}%)"
        )

    avg_14d_ag_holds_per_ord = h03_agent_holds / h03_orders
    fc_h03_total_orders = sum(f["expected_orders"] for f in fc_by_hub["H03"])
    fc_h03_w3_w4_orders = sum(f["expected_orders"] for f in fc_by_hub["H03"][2:])
    fc_h03_w1_w2_orders = sum(f["expected_orders"] for f in fc_by_hub["H03"][:2])

    holds_saved_w3_w4_only = fc_h03_w3_w4_orders * avg_14d_ag_holds_per_ord * 0.5
    holds_saved_with_linear_ramp = (fc_h03_w1_w2_orders * avg_14d_ag_holds_per_ord * 0.25) + holds_saved_w3_w4_only
    holds_saved_steady_state_month = fc_h03_total_orders * avg_14d_ag_holds_per_ord * 0.5

    h03_att3_ret = int(((h03_logs["status"] == "Returned") & (h03_logs["attempt_no"] == 3)).sum())
    print(f"H03 attempt-3 returns in 14d: {h03_att3_ret} out of {int(h03['total_returns'])} total returns ({h03_att3_ret/int(h03['total_returns'])*100:.1f}%)")
    print(
        f"H03 holds saved: W3-W4 only={holds_saved_w3_w4_only:.0f} (BDT {holds_saved_w3_w4_only*30:,.0f}), "
        f"Linear ramp={holds_saved_with_linear_ramp:.0f} (BDT {holds_saved_with_linear_ramp*30:,.0f}), "
        f"Steady-state month={holds_saved_steady_state_month:.0f} (BDT {holds_saved_steady_state_month*30:,.0f})"
    )

    print("\n=== 3. FIXED VS VARIABLE NEW HIRE MONTHLY COST COMPARISON ===")
    for deliv_per_day in [20, 22, 25, 28, 30, 31, 34]:
        var_sal = 26 * 300 + (26 * deliv_per_day) * 14
        print(
            f"  At {deliv_per_day} deliveries/day (26 days = {26*deliv_per_day} deliv): "
            f"Fixed=BDT 16,900 (total w/ hiring BDT 21,900) | Variable=BDT {var_sal:,} (total w/ hiring BDT {var_sal+5000:,})"
        )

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


if __name__ == "__main__":
    main()
