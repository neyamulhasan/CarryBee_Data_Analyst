"""Build and validate the clean SQLite database from raw CSV datasets."""

import csv
import os
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SCHEMA_PATH = ROOT_DIR / "sql" / "00_schema.sql"
DB_PATH = DATA_DIR / "carrybee.db"


def read_csv_rows(filename: str) -> list[dict[str, str]]:
    path = DATA_DIR / filename
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return [{k: v.strip() if isinstance(v, str) else v for k, v in row.items()} for row in reader]


def build_database() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")

    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    # 1. hubs
    hubs = read_csv_rows("hubs.csv")
    conn.executemany(
        "INSERT INTO hubs (hub_id, hub_name, cluster) VALUES (:hub_id, :hub_name, :cluster)",
        hubs,
    )

    # 2. agents
    agents = read_csv_rows("agents.csv")
    conn.executemany(
        """
        INSERT INTO agents (agent_id, agent_name, hub_id, salary_type, joining_date, active_status)
        VALUES (:agent_id, :agent_name, :hub_id, :salary_type, :joining_date, :active_status)
        """,
        agents,
    )

    # 3. orders
    orders = read_csv_rows("orders.csv")
    for o in orders:
        o["cod_amount"] = float(o["cod_amount"])
        o["delivery_charge"] = float(o["delivery_charge"])
    conn.executemany(
        """
        INSERT INTO orders (order_id, hub_id, created_at, final_status, cod_amount, delivery_charge)
        VALUES (:order_id, :hub_id, :created_at, :final_status, :cod_amount, :delivery_charge)
        """,
        orders,
    )

    # 4. order_logs (normalize empty hold_reason to NULL)
    logs = read_csv_rows("order_logs.csv")
    for row in logs:
        row["hold_reason"] = row["hold_reason"] if row["hold_reason"] != "" else None
        row["attempt_no"] = int(row["attempt_no"])
    conn.executemany(
        """
        INSERT INTO order_logs (log_id, order_id, agent_id, status, hold_reason, event_time, attempt_no)
        VALUES (:log_id, :order_id, :agent_id, :status, :hold_reason, :event_time, :attempt_no)
        """,
        logs,
    )

    # 5. agent_salary
    salaries = read_csv_rows("agent_salary.csv")
    for s in salaries:
        s["monthly_salary"] = float(s["monthly_salary"])
        s["daily_allowance"] = float(s["daily_allowance"])
        s["allowance_per_delivery"] = float(s["allowance_per_delivery"])
    conn.executemany(
        """
        INSERT INTO agent_salary (salary_type, monthly_salary, daily_allowance, allowance_per_delivery)
        VALUES (:salary_type, :monthly_salary, :daily_allowance, :allowance_per_delivery)
        """,
        salaries,
    )

    # 6. costs
    costs = read_csv_rows("costs.csv")
    for c in costs:
        c["amount_bdt"] = float(c["amount_bdt"])
    conn.executemany(
        "INSERT INTO costs (what, amount_bdt, when_charged) VALUES (:what, :amount_bdt, :when_charged)",
        costs,
    )

    # 7. rules
    rules = read_csv_rows("rules.csv")
    conn.executemany(
        "INSERT INTO rules (rule, value) VALUES (:rule, :value)",
        rules,
    )

    # 8. volume_forecast
    forecast = read_csv_rows("volume_forecast.csv")
    for vf in forecast:
        vf["expected_orders"] = int(vf["expected_orders"])
    conn.executemany(
        """
        INSERT INTO volume_forecast (hub_id, week_start, week_end, expected_orders)
        VALUES (:hub_id, :week_start, :week_end, :expected_orders)
        """,
        forecast,
    )

    conn.commit()

    # Validate
    fk_errors = conn.execute("PRAGMA foreign_key_check;").fetchall()
    print(f"Foreign key violations: {len(fk_errors)}")
    assert len(fk_errors) == 0, f"FK violations found: {fk_errors}"

    tables = [
        ("hubs", len(hubs)),
        ("agents", len(agents)),
        ("orders", len(orders)),
        ("order_logs", len(logs)),
        ("agent_salary", len(salaries)),
        ("costs", len(costs)),
        ("rules", len(rules)),
        ("volume_forecast", len(forecast)),
    ]
    print("\nLoaded table row counts:")
    for tbl, expected in tables:
        actual = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        assert actual == expected, f"Row mismatch on {tbl}: {actual} != {expected}"
        print(f"  {tbl:18s}: {actual:>6d} rows (OK)")

    # Cross-check NULL normalization and attempt pairing
    null_hr = conn.execute(
        "SELECT status, COUNT(*), SUM(CASE WHEN hold_reason IS NULL THEN 1 ELSE 0 END) FROM order_logs GROUP BY status"
    ).fetchall()
    print("\norder_logs hold_reason NULL check by status:")
    for status, total, nulls in null_hr:
        print(f"  {status:10s}: total={total:>6d}, null_hold_reason={nulls:>6d}")

    conn.close()
    print(f"\nDatabase built successfully at: {DB_PATH}")


if __name__ == "__main__":
    build_database()
