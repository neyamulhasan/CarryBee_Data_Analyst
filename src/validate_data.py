"""Validate raw CSV datasets against sql/00_schema_mysql.sql schema & business rules."""

from __future__ import annotations

from analytics_engine import load_datasets


def main() -> None:
    ds = load_datasets()

    # 1. Primary key uniqueness
    assert ds.hubs["hub_id"].is_unique, "Duplicate hub_id"
    assert ds.agents["agent_id"].is_unique, "Duplicate agent_id"
    assert ds.orders["order_id"].is_unique, "Duplicate order_id"
    assert ds.order_logs["log_id"].is_unique, "Duplicate log_id"
    assert not ds.volume_forecast.duplicated(subset=["hub_id", "week_start"]).any(), "Duplicate forecast key"

    # 2. Foreign key integrity matching MySQL DDL constraints
    hub_ids = set(ds.hubs["hub_id"])
    agent_ids = set(ds.agents["agent_id"])
    order_ids = set(ds.orders["order_id"])
    salary_types = set(ds.agent_salary["salary_type"])

    assert set(ds.agents["hub_id"]).issubset(hub_ids), "Orphan agents.hub_id"
    assert set(ds.agents["salary_type"]).issubset(salary_types), "Invalid agents.salary_type"
    assert set(ds.orders["hub_id"]).issubset(hub_ids), "Orphan orders.hub_id"
    assert set(ds.order_logs["order_id"]).issubset(order_ids), "Orphan order_logs.order_id"
    assert set(ds.order_logs["agent_id"]).issubset(agent_ids), "Orphan order_logs.agent_id"
    assert set(ds.volume_forecast["hub_id"]).issubset(hub_ids), "Orphan volume_forecast.hub_id"

    # 3. Attempt pairing & order final_status integrity
    assigned_count = int((ds.order_logs["status"] == "Assigned").sum())
    outcome_count = int(ds.order_logs["status"].isin(["Delivered", "Hold", "Returned"]).sum())
    assert assigned_count == outcome_count, f"Mismatch: Assigned={assigned_count} vs outcomes={outcome_count}"
    assert int(ds.order_logs["hold_reason"].notna().sum()) == int((ds.order_logs["status"] == "Hold").sum())

    print("Data validation passed against MySQL 8.0 schema constraints:")
    print(f"  hubs:            {len(ds.hubs):,}")
    print(f"  agents:          {len(ds.agents):,}")
    print(f"  orders:          {len(ds.orders):,}")
    print(f"  order_logs:      {len(ds.order_logs):,}")
    print(f"  agent_salary:    {len(ds.agent_salary):,}")
    print(f"  costs:           {len(ds.costs):,}")
    print(f"  rules:           {len(ds.rules):,}")
    print(f"  volume_forecast: {len(ds.volume_forecast):,}")


if __name__ == "__main__":
    main()
