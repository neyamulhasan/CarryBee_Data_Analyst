-- ============================================================================
-- Delivery - On The Go (CarryBee Express Ltd)
-- Schema Definition (SQLite 3)
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS order_logs;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS agents;
DROP TABLE IF EXISTS volume_forecast;
DROP TABLE IF EXISTS hubs;
DROP TABLE IF EXISTS agent_salary;
DROP TABLE IF EXISTS costs;
DROP TABLE IF EXISTS rules;

CREATE TABLE hubs (
    hub_id   TEXT PRIMARY KEY,
    hub_name TEXT NOT NULL,
    cluster  TEXT NOT NULL
);

CREATE TABLE agents (
    agent_id      TEXT PRIMARY KEY,
    agent_name    TEXT NOT NULL,
    hub_id        TEXT NOT NULL REFERENCES hubs(hub_id),
    salary_type   TEXT NOT NULL CHECK (salary_type IN ('Fixed', 'Variable')),
    joining_date  TEXT NOT NULL, -- YYYY-MM-DD
    active_status TEXT NOT NULL CHECK (active_status IN ('Active', 'Inactive'))
);

CREATE TABLE orders (
    order_id        TEXT PRIMARY KEY,
    hub_id          TEXT NOT NULL REFERENCES hubs(hub_id),
    created_at      TEXT NOT NULL, -- YYYY-MM-DD HH:MM:SS
    final_status    TEXT NOT NULL CHECK (final_status IN ('Delivered', 'Hold', 'Returned')),
    cod_amount      REAL NOT NULL CHECK (cod_amount >= 0),
    delivery_charge REAL NOT NULL CHECK (delivery_charge >= 0)
);

CREATE TABLE order_logs (
    log_id      TEXT PRIMARY KEY,
    order_id    TEXT NOT NULL REFERENCES orders(order_id),
    agent_id    TEXT NOT NULL REFERENCES agents(agent_id),
    status      TEXT NOT NULL CHECK (status IN ('Assigned', 'Delivered', 'Hold', 'Returned')),
    hold_reason TEXT, -- NULL when status != 'Hold'
    event_time  TEXT NOT NULL, -- YYYY-MM-DD HH:MM:SS
    attempt_no  INTEGER NOT NULL CHECK (attempt_no BETWEEN 1 AND 3)
);

CREATE TABLE agent_salary (
    salary_type            TEXT PRIMARY KEY,
    monthly_salary         REAL NOT NULL,
    daily_allowance        REAL NOT NULL,
    allowance_per_delivery REAL NOT NULL
);

CREATE TABLE costs (
    what         TEXT PRIMARY KEY,
    amount_bdt   REAL NOT NULL,
    when_charged TEXT NOT NULL
);

CREATE TABLE rules (
    rule  TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE volume_forecast (
    hub_id          TEXT NOT NULL REFERENCES hubs(hub_id),
    week_start      TEXT NOT NULL, -- YYYY-MM-DD
    week_end        TEXT NOT NULL, -- YYYY-MM-DD
    expected_orders INTEGER NOT NULL CHECK (expected_orders >= 0),
    PRIMARY KEY (hub_id, week_start)
);

-- Indexes for analytical query performance
CREATE INDEX idx_agents_hub ON agents(hub_id, active_status);
CREATE INDEX idx_orders_hub_created ON orders(hub_id, created_at);
CREATE INDEX idx_logs_order_attempt ON order_logs(order_id, attempt_no);
CREATE INDEX idx_logs_agent_time ON order_logs(agent_id, event_time);
CREATE INDEX idx_logs_status_time ON order_logs(status, event_time);
