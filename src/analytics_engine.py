"""Shared Pandas analytics engine replicating sql/01_analysis_mysql.sql (Q1-Q7)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
AGENT_SIDE_REASONS = ("Late Dispatch", "Not Attempted", "Agent Time Shortage")


@dataclass(frozen=True)
class Datasets:
    hubs: pd.DataFrame
    agents: pd.DataFrame
    orders: pd.DataFrame
    order_logs: pd.DataFrame
    agent_salary: pd.DataFrame
    costs: pd.DataFrame
    rules: pd.DataFrame
    volume_forecast: pd.DataFrame


def load_datasets(data_dir: Path = DATA_DIR) -> Datasets:
    """Load all eight CSV exports corresponding to the MySQL 8.0 tables."""
    hubs = pd.read_csv(data_dir / "hubs.csv")
    agents = pd.read_csv(data_dir / "agents.csv")
    orders = pd.read_csv(data_dir / "orders.csv")
    order_logs = pd.read_csv(data_dir / "order_logs.csv", keep_default_na=True)
    agent_salary = pd.read_csv(data_dir / "agent_salary.csv")
    costs = pd.read_csv(data_dir / "costs.csv")
    rules = pd.read_csv(data_dir / "rules.csv")
    volume_forecast = pd.read_csv(data_dir / "volume_forecast.csv")

    for df in (hubs, agents, orders, order_logs, agent_salary, costs, rules, volume_forecast):
        for col in df.select_dtypes(include="object").columns:
            df[col] = df[col].apply(lambda v: v.strip() if isinstance(v, str) else v)

    # Normalize empty hold_reason to None on non-Hold events
    order_logs["hold_reason"] = order_logs["hold_reason"].replace("", pd.NA)
    order_logs["event_date"] = order_logs["event_time"].str.slice(0, 10)
    orders["created_date"] = orders["created_at"].str.slice(0, 10)
    return Datasets(hubs, agents, orders, order_logs, agent_salary, costs, rules, volume_forecast)


def get_rule_value(ds: Datasets, rule_name: str) -> float:
    val = ds.rules.loc[ds.rules["rule"] == rule_name, "value"].iloc[0]
    return float(val)


def get_cost_value(ds: Datasets, what_name: str) -> float:
    val = ds.costs.loc[ds.costs["what"] == what_name, "amount_bdt"].iloc[0]
    return float(val)


def compute_q1(ds: Datasets) -> tuple[list[dict], list[dict]]:
    """Q1A (first 20 daily agent rows) & Q1B (hub productivity summary)."""
    logs = ds.order_logs.merge(ds.agents[["agent_id", "hub_id", "agent_name", "salary_type"]], on="agent_id", how="left")
    logs = logs.merge(ds.hubs[["hub_id", "hub_name", "cluster"]], on="hub_id", how="left")
    logs["assigned"] = (logs["status"] == "Assigned").astype(int)
    logs["delivered"] = (logs["status"] == "Delivered").astype(int)
    logs["hold"] = (logs["status"] == "Hold").astype(int)
    logs["returned"] = (logs["status"] == "Returned").astype(int)

    daily = (
        logs.groupby(["event_date", "hub_id", "hub_name", "cluster", "agent_id", "agent_name", "salary_type"], as_index=False)
        [["assigned", "delivered", "hold", "returned"]]
        .sum()
        .sort_values(["event_date", "hub_id", "agent_id"])
    )

    q1a = [
        {
            "work_date": r.event_date,
            "hub_id": r.hub_id,
            "hub_name": r.hub_name,
            "agent_id": r.agent_id,
            "agent_name": r.agent_name,
            "salary_type": r.salary_type,
            "assigned_attempts": int(r.assigned),
            "delivered_attempts": int(r.delivered),
            "hold_attempts": int(r.hold),
            "returned_attempts": int(r.returned),
        }
        for r in daily.head(20).itertuples(index=False)
    ]

    hub_agg = (
        daily.groupby(["hub_id", "hub_name", "cluster"], as_index=False)
        .agg(
            worked_agent_days=("agent_id", "count"),
            total_assigned=("assigned", "sum"),
            total_delivered=("delivered", "sum"),
            total_hold=("hold", "sum"),
            total_returned=("returned", "sum"),
            avg_deliveries_per_agent_day=("delivered", "mean"),
            avg_attempts_per_agent_day=("assigned", "mean"),
        )
        .sort_values("hub_id")
    )
    q1b = [
        {
            "hub_id": r.hub_id,
            "hub_name": r.hub_name,
            "cluster": r.cluster,
            "worked_agent_days": int(r.worked_agent_days),
            "total_assigned": int(r.total_assigned),
            "total_delivered": int(r.total_delivered),
            "total_hold": int(r.total_hold),
            "total_returned": int(r.total_returned),
            "avg_deliveries_per_agent_day": round(float(r.avg_deliveries_per_agent_day), 2),
            "avg_attempts_per_agent_day": round(float(r.avg_attempts_per_agent_day), 2),
        }
        for r in hub_agg.itertuples(index=False)
    ]
    return q1a, q1b


def compute_q2(ds: Datasets) -> list[dict]:
    """Q2: Hub utilisation in Week 1 and Week 2."""
    std_att = get_rule_value(ds, "Standard attempts per agent per day")
    target_util = get_rule_value(ds, "Target utilisation")

    hc = ds.agents.groupby("hub_id", as_index=False).agg(
        w1_agents=("agent_id", "count"),
        w2_agents=("active_status", lambda s: int((s == "Active").sum())),
    )

    assigned = ds.order_logs[ds.order_logs["status"] == "Assigned"].merge(
        ds.agents[["agent_id", "hub_id"]], on="agent_id", how="left"
    )
    assigned["is_w1"] = (assigned["event_date"] <= "2026-10-19").astype(int)
    assigned["is_w2"] = (assigned["event_date"] >= "2026-10-20").astype(int)
    att = assigned.groupby("hub_id", as_index=False).agg(
        w1_attempts=("is_w1", "sum"),
        w2_attempts=("is_w2", "sum"),
    )

    merged = ds.hubs.merge(hc, on="hub_id").merge(att, on="hub_id").sort_values("hub_id")
    rows = []
    for r in merged.itertuples(index=False):
        w1_u = float(r.w1_attempts) * 100.0 / (float(r.w1_agents) * 7.0 * std_att)
        w2_u = float(r.w2_attempts) * 100.0 / (float(r.w2_agents) * 7.0 * std_att)
        rows.append({
            "hub_id": r.hub_id,
            "hub_name": r.hub_name,
            "cluster": r.cluster,
            "w1_agents": int(r.w1_agents),
            "w1_attempts": int(r.w1_attempts),
            "w1_utilisation_pct": round(w1_u, 2),
            "w2_agents": int(r.w2_agents),
            "w2_attempts": int(r.w2_attempts),
            "w2_utilisation_pct": round(w2_u, 2),
            "util_change_pct_pts": round(w2_u - w1_u, 2),
            "w2_target_flag": "Above Target (>85%)" if (w2_u / 100.0) > target_util else "Within Target (<=85%)",
        })
    return rows


def compute_q3(ds: Datasets) -> list[dict]:
    """Q3: Week 2 hold counts, agent-side %, and top 2 hold reasons per hub."""
    w2h = ds.order_logs[
        (ds.order_logs["status"] == "Hold")
        & (ds.order_logs["event_date"] >= "2026-10-20")
        & (ds.order_logs["event_date"] <= "2026-10-26")
    ].merge(ds.agents[["agent_id", "hub_id"]], on="agent_id", how="left")
    w2h["is_agent"] = w2h["hold_reason"].isin(AGENT_SIDE_REASONS).astype(int)

    summary = w2h.groupby("hub_id", as_index=False).agg(
        total_holds=("hold_reason", "count"),
        agent_side_holds=("is_agent", "sum"),
    )
    summary = ds.hubs[["hub_id", "hub_name"]].merge(summary, on="hub_id").sort_values("hub_id")

    reasons = (
        w2h.groupby(["hub_id", "hold_reason"], as_index=False)
        .size()
        .rename(columns={"size": "reason_count"})
        .sort_values(["hub_id", "reason_count", "hold_reason"], ascending=[True, False, True])
    )

    rows = []
    for r in summary.itertuples(index=False):
        sub = reasons[reasons["hub_id"] == r.hub_id].head(2).reset_index(drop=True)
        tot = int(r.total_holds)
        ag = int(r.agent_side_holds)
        top1 = f"{sub.loc[0, 'hold_reason']} ({int(sub.loc[0, 'reason_count'])}, {round(sub.loc[0, 'reason_count']*100.0/tot, 1)}%)"
        top2 = f"{sub.loc[1, 'hold_reason']} ({int(sub.loc[1, 'reason_count'])}, {round(sub.loc[1, 'reason_count']*100.0/tot, 1)}%)"
        rows.append({
            "hub_id": r.hub_id,
            "hub_name": r.hub_name,
            "total_holds": tot,
            "agent_side_holds": ag,
            "customer_side_holds": tot - ag,
            "agent_side_pct": round(ag * 100.0 / tot, 2),
            "top_1_hold_reason": top1,
            "top_2_hold_reason": top2,
        })
    return rows


def compute_q4(ds: Datasets) -> list[dict]:
    """Q4: Final outcome of distinct orders held at least once."""
    held_ids = ds.order_logs.loc[ds.order_logs["status"] == "Hold", ["order_id"]].drop_duplicates()
    held_orders = held_ids.merge(ds.orders[["order_id", "hub_id", "final_status"]], on="order_id", how="inner")
    held_orders["del"] = (held_orders["final_status"] == "Delivered").astype(int)
    held_orders["ret"] = (held_orders["final_status"] == "Returned").astype(int)
    held_orders["hld"] = (held_orders["final_status"] == "Hold").astype(int)

    agg = held_orders.groupby("hub_id", as_index=False).agg(
        total_held_orders=("order_id", "count"),
        finally_delivered=("del", "sum"),
        finally_returned=("ret", "sum"),
        still_on_hold=("hld", "sum"),
    )
    merged = ds.hubs[["hub_id", "hub_name"]].merge(agg, on="hub_id").sort_values("hub_id")
    rows = []
    for r in merged.itertuples(index=False):
        tot = int(r.total_held_orders)
        rows.append({
            "hub_id": r.hub_id,
            "hub_name": r.hub_name,
            "total_held_orders": tot,
            "finally_delivered": int(r.finally_delivered),
            "pct_delivered": round(float(r.finally_delivered) * 100.0 / tot, 2),
            "finally_returned": int(r.finally_returned),
            "pct_returned": round(float(r.finally_returned) * 100.0 / tot, 2),
            "still_on_hold": int(r.still_on_hold),
            "pct_still_on_hold": round(float(r.still_on_hold) * 100.0 / tot, 2),
        })
    return rows


def compute_q5(ds: Datasets, include_all: bool = False) -> list[dict]:
    """Q5: Agents with tenure > 30 days on 2026-10-26 and return ratio > 15%."""
    agents = ds.agents.copy()
    ref_date = pd.Timestamp("2026-10-26")
    agents["tenure_days"] = (ref_date - pd.to_datetime(agents["joining_date"])).dt.days

    logs = ds.order_logs.copy()
    logs["assigned"] = (logs["status"] == "Assigned").astype(int)
    logs["delivered"] = (logs["status"] == "Delivered").astype(int)
    logs["hold"] = (logs["status"] == "Hold").astype(int)
    logs["returned"] = (logs["status"] == "Returned").astype(int)

    log_agg = logs.groupby("agent_id", as_index=False)[["assigned", "delivered", "hold", "returned"]].sum()
    merged = agents.merge(ds.hubs[["hub_id", "hub_name", "cluster"]], on="hub_id").merge(log_agg, on="agent_id")
    merged["return_ratio_pct"] = (merged["returned"] * 100.0 / merged["assigned"]).round(2)

    if not include_all:
        merged = merged[(merged["tenure_days"] > 30) & (merged["returned"] / merged["assigned"] > 0.15)]

    merged = merged.sort_values(["return_ratio_pct", "agent_id"], ascending=[False, True])
    return [
        {
            "agent_id": r.agent_id,
            "agent_name": r.agent_name,
            "hub_id": r.hub_id,
            "hub_name": r.hub_name,
            "cluster": r.cluster,
            "salary_type": r.salary_type,
            "joining_date": r.joining_date,
            "tenure_days_on_oct26": int(r.tenure_days),
            "active_status": r.active_status,
            "assigned_attempts": int(r.assigned),
            "delivered_attempts": int(r.delivered),
            "hold_attempts": int(r.hold),
            "returned_attempts": int(r.returned),
            "return_ratio_pct": float(r.return_ratio_pct),
        }
        for r in merged.itertuples(index=False)
    ]


def compute_q6(ds: Datasets) -> list[dict]:
    """Q6: Cost per delivered order in Week 1 and Week 2 by activity week."""
    working_days = get_rule_value(ds, "Working days per month")
    hold_unit = get_cost_value(ds, "A hold")
    return_unit = get_cost_value(ds, "A return")
    sal_map = ds.agent_salary.set_index("salary_type").to_dict(orient="index")
    fixed_daily = float(sal_map["Fixed"]["monthly_salary"]) / working_days
    var_daily = float(sal_map["Variable"]["daily_allowance"])
    var_per_deliv = float(sal_map["Variable"]["allowance_per_delivery"])

    logs = ds.order_logs.merge(ds.agents[["agent_id", "hub_id", "salary_type"]], on="agent_id", how="left")
    logs["week_label"] = logs["event_date"].apply(
        lambda d: "Week 1 (Oct 13-19)" if d <= "2026-10-19" else "Week 2 (Oct 20-26)"
    )
    logs["delivered"] = (logs["status"] == "Delivered").astype(int)
    logs["hold"] = (logs["status"] == "Hold").astype(int)
    logs["returned"] = (logs["status"] == "Returned").astype(int)

    aw = logs.groupby(["hub_id", "week_label", "agent_id", "salary_type"], as_index=False).agg(
        days_worked=("event_date", "nunique"),
        delivered_orders=("delivered", "sum"),
        hold_events=("hold", "sum"),
        return_events=("returned", "sum"),
    )
    aw["labor_cost_bdt"] = aw.apply(
        lambda r: r["days_worked"] * fixed_daily
        if r["salary_type"] == "Fixed"
        else r["days_worked"] * var_daily + r["delivered_orders"] * var_per_deliv,
        axis=1,
    )
    aw["hold_cost_bdt"] = aw["hold_events"] * hold_unit
    aw["return_cost_bdt"] = aw["return_events"] * return_unit
    aw["total_cost_bdt"] = aw["labor_cost_bdt"] + aw["hold_cost_bdt"] + aw["return_cost_bdt"]

    hub_wk = (
        aw.groupby(["hub_id", "week_label"], as_index=False)
        [["delivered_orders", "labor_cost_bdt", "hold_cost_bdt", "return_cost_bdt", "total_cost_bdt"]]
        .sum()
        .merge(ds.hubs[["hub_id", "hub_name"]], on="hub_id")
        .sort_values(["week_label", "hub_id"])
    )
    return [
        {
            "hub_id": r.hub_id,
            "hub_name": r.hub_name,
            "week_label": r.week_label,
            "delivered_orders": int(r.delivered_orders),
            "labor_cost_bdt": round(float(r.labor_cost_bdt), 2),
            "hold_cost_bdt": round(float(r.hold_cost_bdt), 2),
            "return_cost_bdt": round(float(r.return_cost_bdt), 2),
            "total_cost_bdt": round(float(r.total_cost_bdt), 2),
            "cost_per_delivered_order_bdt": round(float(r.total_cost_bdt) / int(r.delivered_orders), 2),
        }
        for r in hub_wk.itertuples(index=False)
    ]


def compute_q7(ds: Datasets) -> list[dict]:
    """Q7: Required vs available active agents for all 4 forecast weeks."""
    std_att = get_rule_value(ds, "Standard attempts per agent per day")
    target_util = get_rule_value(ds, "Target utilisation")
    target_wk = std_att * target_util * 7.0

    active_hc = ds.agents.groupby("hub_id", as_index=False).agg(
        available_agents=("active_status", lambda s: int((s == "Active").sum()))
    )
    assigned_logs = ds.order_logs[ds.order_logs["status"] == "Assigned"].merge(
        ds.orders[["order_id", "hub_id"]], on="order_id", how="inner"
    )
    hist_att = assigned_logs.groupby("hub_id", as_index=False).agg(hist_attempts=("order_id", "count"))
    hist_ord = ds.orders.groupby("hub_id", as_index=False).agg(hist_orders=("order_id", "nunique"))
    ratios = hist_ord.merge(hist_att, on="hub_id")
    ratios["attempts_per_order"] = ratios["hist_attempts"] / ratios["hist_orders"]

    fc = (
        ds.volume_forecast.merge(ds.hubs[["hub_id", "hub_name", "cluster"]], on="hub_id")
        .merge(active_hc, on="hub_id")
        .merge(ratios[["hub_id", "attempts_per_order"]], on="hub_id")
        .sort_values(["hub_id", "week_start"])
    )
    rows = []
    for r in fc.itertuples(index=False):
        exp_att = float(r.expected_orders) * float(r.attempts_per_order)
        exact_req = exp_att / target_wk
        ceil_req = math.ceil(exact_req)
        avail = int(r.available_agents)
        rows.append({
            "hub_id": r.hub_id,
            "hub_name": r.hub_name,
            "cluster": r.cluster,
            "week_start": r.week_start,
            "week_end": r.week_end,
            "expected_orders": int(r.expected_orders),
            "hist_attempts_per_order": round(float(r.attempts_per_order), 4),
            "expected_attempts": round(exp_att, 0),
            "target_attempts_per_agent_wk": round(target_wk, 0),
            "required_agents_exact": round(exact_req, 2),
            "required_agents_ceil": ceil_req,
            "available_agents": avail,
            "staffing_gap": ceil_req - avail,
        })
    return rows
