-- ============================================================================
-- Delivery - On The Go (CarryBee Express Ltd)
-- MySQL 8.0+ Database Schema
-- ============================================================================

CREATE DATABASE IF NOT EXISTS carrybee_assessment
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE carrybee_assessment;

DROP TABLE IF EXISTS order_logs;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS agents;
DROP TABLE IF EXISTS volume_forecast;
DROP TABLE IF EXISTS hubs;
DROP TABLE IF EXISTS agent_salary;
DROP TABLE IF EXISTS costs;
DROP TABLE IF EXISTS rules;

CREATE TABLE hubs (
    hub_id   VARCHAR(10) PRIMARY KEY,
    hub_name VARCHAR(100) NOT NULL,
    cluster  VARCHAR(50) NOT NULL
);

CREATE TABLE agents (
    agent_id      VARCHAR(20) PRIMARY KEY,
    agent_name    VARCHAR(100) NOT NULL,
    hub_id        VARCHAR(10) NOT NULL,
    salary_type   ENUM('Fixed', 'Variable') NOT NULL,
    joining_date  DATE NOT NULL,
    active_status ENUM('Active', 'Inactive') NOT NULL,
    CONSTRAINT fk_agents_hub FOREIGN KEY (hub_id) REFERENCES hubs(hub_id)
);

CREATE TABLE orders (
    order_id        VARCHAR(30) PRIMARY KEY,
    hub_id          VARCHAR(10) NOT NULL,
    created_at      DATETIME NOT NULL,
    final_status    ENUM('Delivered', 'Hold', 'Returned') NOT NULL,
    cod_amount      DECIMAL(10, 2) NOT NULL CHECK (cod_amount >= 0),
    delivery_charge DECIMAL(10, 2) NOT NULL CHECK (delivery_charge >= 0),
    CONSTRAINT fk_orders_hub FOREIGN KEY (hub_id) REFERENCES hubs(hub_id)
);

CREATE TABLE order_logs (
    log_id      VARCHAR(20) PRIMARY KEY,
    order_id    VARCHAR(30) NOT NULL,
    agent_id    VARCHAR(20) NOT NULL,
    status      ENUM('Assigned', 'Delivered', 'Hold', 'Returned') NOT NULL,
    hold_reason VARCHAR(100) NULL,
    event_time  DATETIME NOT NULL,
    attempt_no  TINYINT NOT NULL CHECK (attempt_no BETWEEN 1 AND 3),
    CONSTRAINT fk_logs_order FOREIGN KEY (order_id) REFERENCES orders(order_id),
    CONSTRAINT fk_logs_agent FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
);

CREATE TABLE agent_salary (
    salary_type            ENUM('Fixed', 'Variable') PRIMARY KEY,
    monthly_salary         DECIMAL(10, 2) NOT NULL,
    daily_allowance        DECIMAL(10, 2) NOT NULL,
    allowance_per_delivery DECIMAL(10, 2) NOT NULL
);

CREATE TABLE costs (
    what         VARCHAR(100) PRIMARY KEY,
    amount_bdt   DECIMAL(10, 2) NOT NULL,
    when_charged VARCHAR(100) NOT NULL
);

CREATE TABLE rules (
    rule  VARCHAR(150) PRIMARY KEY,
    value VARCHAR(50) NOT NULL
);

CREATE TABLE volume_forecast (
    hub_id          VARCHAR(10) NOT NULL,
    week_start      DATE NOT NULL,
    week_end        DATE NOT NULL,
    expected_orders INT NOT NULL CHECK (expected_orders >= 0),
    PRIMARY KEY (hub_id, week_start),
    CONSTRAINT fk_forecast_hub FOREIGN KEY (hub_id) REFERENCES hubs(hub_id)
);

-- Indexes for analytical query performance
CREATE INDEX idx_agents_hub ON agents(hub_id, active_status);
CREATE INDEX idx_orders_hub_created ON orders(hub_id, created_at);
CREATE INDEX idx_logs_order_attempt ON order_logs(order_id, attempt_no);
CREATE INDEX idx_logs_agent_time ON order_logs(agent_id, event_time);
CREATE INDEX idx_logs_status_time ON order_logs(status, event_time);
