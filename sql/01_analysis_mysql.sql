-- ============================================================================
-- Delivery - On The Go (CarryBee Express Ltd)
-- Task 1: SQL Assessment (Q1 - Q7) — MySQL 8.0+
-- ============================================================================
-- Key Data Rules Applied:
--   1. Week 1: 2026-10-13 to 2026-10-19 | Week 2: 2026-10-20 to 2026-10-26
--   2. Forecast: 2026-10-27 to 2026-11-23 (4 weeks x 7 operating days)
--   3. Every 'Assigned' event = 1 delivery attempt, paired with 1 outcome
--      ('Delivered', 'Hold', or 'Returned') on the same date & attempt_no.
--   4. Agent-side hold reasons: 'Late Dispatch', 'Not Attempted',
--      'Agent Time Shortage'. All others are customer-side.
--   5. Inactive agents (A1011, A1064) worked Week 1 and left at end of Week 1.
-- ============================================================================

USE carrybee_assessment;

-- ----------------------------------------------------------------------------
-- Q1. Daily Agent Productivity
-- ----------------------------------------------------------------------------
-- Part A: Daily table per agent (first 20 rows for PDF display)
WITH daily_agent_productivity AS (
    SELECT
        DATE(l.event_time) AS work_date,
        a.hub_id,
        h.hub_name,
        l.agent_id,
        a.agent_name,
        a.salary_type,
        SUM(CASE WHEN l.status = 'Assigned'  THEN 1 ELSE 0 END) AS assigned_attempts,
        SUM(CASE WHEN l.status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_attempts,
        SUM(CASE WHEN l.status = 'Hold'      THEN 1 ELSE 0 END) AS hold_attempts,
        SUM(CASE WHEN l.status = 'Returned'  THEN 1 ELSE 0 END) AS returned_attempts
    FROM order_logs l
    JOIN agents a ON l.agent_id = a.agent_id
    JOIN hubs h   ON a.hub_id = h.hub_id
    GROUP BY
        DATE(l.event_time),
        a.hub_id,
        h.hub_name,
        l.agent_id,
        a.agent_name,
        a.salary_type
)
SELECT *
FROM daily_agent_productivity
ORDER BY work_date ASC, hub_id ASC, agent_id ASC
LIMIT 20;

-- Part B: Full hub summary (average deliveries per working agent per day)
WITH daily_agent_productivity AS (
    SELECT
        DATE(l.event_time) AS work_date,
        a.hub_id,
        l.agent_id,
        SUM(CASE WHEN l.status = 'Assigned'  THEN 1 ELSE 0 END) AS assigned_attempts,
        SUM(CASE WHEN l.status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_attempts,
        SUM(CASE WHEN l.status = 'Hold'      THEN 1 ELSE 0 END) AS hold_attempts,
        SUM(CASE WHEN l.status = 'Returned'  THEN 1 ELSE 0 END) AS returned_attempts
    FROM order_logs l
    JOIN agents a ON l.agent_id = a.agent_id
    GROUP BY DATE(l.event_time), a.hub_id, l.agent_id
)
SELECT
    h.hub_id,
    h.hub_name,
    h.cluster,
    COUNT(*) AS worked_agent_days,
    SUM(d.assigned_attempts)  AS total_assigned,
    SUM(d.delivered_attempts) AS total_delivered,
    SUM(d.hold_attempts)      AS total_hold,
    SUM(d.returned_attempts)  AS total_returned,
    ROUND(AVG(d.delivered_attempts), 2) AS avg_deliveries_per_agent_day,
    ROUND(AVG(d.assigned_attempts), 2)  AS avg_attempts_per_agent_day
FROM daily_agent_productivity d
JOIN hubs h ON d.hub_id = h.hub_id
GROUP BY h.hub_id, h.hub_name, h.cluster
ORDER BY h.hub_id;


-- ----------------------------------------------------------------------------
-- Q2. Hub Utilisation in Week 1 and Week 2
-- ----------------------------------------------------------------------------
-- Utilisation Definition:
--   Utilisation (%) = Actual Weekly Attempts / (Available Agents x 7 days x Standard Daily Attempts)
--   - Standard workload = 40 attempts/agent/day; Planning target = 85% (34 attempts/agent/day).
--   - Week 1 includes all agents on roster (Inactive agents left at end of Week 1).
--   - Week 2 includes only Active agents.
WITH params AS (
    SELECT
        MAX(CASE WHEN rule = 'Standard attempts per agent per day' THEN CAST(value AS DECIMAL(10,2)) END) AS std_attempts_per_day,
        MAX(CASE WHEN rule = 'Target utilisation' THEN CAST(value AS DECIMAL(10,4)) END) AS target_util
    FROM rules
),
hub_headcount AS (
    SELECT
        hub_id,
        COUNT(*) AS w1_agents,
        SUM(CASE WHEN active_status = 'Active' THEN 1 ELSE 0 END) AS w2_agents
    FROM agents
    GROUP BY hub_id
),
hub_attempts AS (
    SELECT
        a.hub_id,
        SUM(CASE WHEN DATE(l.event_time) BETWEEN '2026-10-13' AND '2026-10-19' AND l.status = 'Assigned' THEN 1 ELSE 0 END) AS w1_attempts,
        SUM(CASE WHEN DATE(l.event_time) BETWEEN '2026-10-20' AND '2026-10-26' AND l.status = 'Assigned' THEN 1 ELSE 0 END) AS w2_attempts
    FROM order_logs l
    JOIN agents a ON l.agent_id = a.agent_id
    GROUP BY a.hub_id
)
SELECT
    h.hub_id,
    h.hub_name,
    h.cluster,
    hh.w1_agents,
    ha.w1_attempts,
    ROUND(ha.w1_attempts * 100.0 / (hh.w1_agents * 7 * p.std_attempts_per_day), 2) AS w1_utilisation_pct,
    hh.w2_agents,
    ha.w2_attempts,
    ROUND(ha.w2_attempts * 100.0 / (hh.w2_agents * 7 * p.std_attempts_per_day), 2) AS w2_utilisation_pct,
    ROUND(
        (ha.w2_attempts * 100.0 / (hh.w2_agents * 7 * p.std_attempts_per_day))
      - (ha.w1_attempts * 100.0 / (hh.w1_agents * 7 * p.std_attempts_per_day)),
      2
    ) AS util_change_pct_pts,
    CASE
        WHEN (ha.w2_attempts * 1.0 / (hh.w2_agents * 7 * p.std_attempts_per_day)) > p.target_util
        THEN 'Above Target (>85%)'
        ELSE 'Within Target (<=85%)'
    END AS w2_target_flag
FROM hubs h
JOIN hub_headcount hh ON h.hub_id = hh.hub_id
JOIN hub_attempts ha  ON h.hub_id = ha.hub_id
CROSS JOIN params p
ORDER BY h.hub_id;


-- ----------------------------------------------------------------------------
-- Q3. Hold Reasons (Week 2: 2026-10-20 to 2026-10-26)
-- ----------------------------------------------------------------------------
WITH w2_holds AS (
    SELECT
        a.hub_id,
        l.hold_reason,
        CASE
            WHEN l.hold_reason IN ('Late Dispatch', 'Not Attempted', 'Agent Time Shortage') THEN 1
            ELSE 0
        END AS is_agent_side
    FROM order_logs l
    JOIN agents a ON l.agent_id = a.agent_id
    WHERE l.status = 'Hold'
      AND DATE(l.event_time) BETWEEN '2026-10-20' AND '2026-10-26'
),
hub_hold_summary AS (
    SELECT
        hub_id,
        COUNT(*) AS total_holds,
        SUM(is_agent_side) AS agent_side_holds,
        COUNT(*) - SUM(is_agent_side) AS customer_side_holds,
        ROUND(SUM(is_agent_side) * 100.0 / COUNT(*), 2) AS agent_side_pct
    FROM w2_holds
    GROUP BY hub_id
),
ranked_reasons AS (
    SELECT
        hub_id,
        hold_reason,
        COUNT(*) AS reason_count,
        ROW_NUMBER() OVER (PARTITION BY hub_id ORDER BY COUNT(*) DESC, hold_reason ASC) AS rn
    FROM w2_holds
    GROUP BY hub_id, hold_reason
)
SELECT
    h.hub_id,
    h.hub_name,
    s.total_holds,
    s.agent_side_holds,
    s.customer_side_holds,
    s.agent_side_pct,
    MAX(CASE WHEN r.rn = 1 THEN CONCAT(r.hold_reason, ' (', r.reason_count, ', ', ROUND(r.reason_count * 100.0 / s.total_holds, 1), '%)') END) AS top_1_hold_reason,
    MAX(CASE WHEN r.rn = 2 THEN CONCAT(r.hold_reason, ' (', r.reason_count, ', ', ROUND(r.reason_count * 100.0 / s.total_holds, 1), '%)') END) AS top_2_hold_reason
FROM hubs h
JOIN hub_hold_summary s ON h.hub_id = s.hub_id
JOIN ranked_reasons r   ON h.hub_id = r.hub_id AND r.rn <= 2
GROUP BY h.hub_id, h.hub_name, s.total_holds, s.agent_side_holds, s.customer_side_holds, s.agent_side_pct
ORDER BY h.hub_id;


-- ----------------------------------------------------------------------------
-- Q4. What Happens to Held Orders (Distinct Order Level)
-- ----------------------------------------------------------------------------
WITH held_orders AS (
    -- Distinct order_id ensures orders held multiple times are counted once
    SELECT DISTINCT order_id
    FROM order_logs
    WHERE status = 'Hold'
)
SELECT
    h.hub_id,
    h.hub_name,
    COUNT(*) AS total_held_orders,
    SUM(CASE WHEN o.final_status = 'Delivered' THEN 1 ELSE 0 END) AS finally_delivered,
    ROUND(SUM(CASE WHEN o.final_status = 'Delivered' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS pct_delivered,
    SUM(CASE WHEN o.final_status = 'Returned'  THEN 1 ELSE 0 END) AS finally_returned,
    ROUND(SUM(CASE WHEN o.final_status = 'Returned'  THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS pct_returned,
    SUM(CASE WHEN o.final_status = 'Hold'      THEN 1 ELSE 0 END) AS still_on_hold,
    ROUND(SUM(CASE WHEN o.final_status = 'Hold'      THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS pct_still_on_hold
FROM held_orders ho
JOIN orders o ON ho.order_id = o.order_id
JOIN hubs h   ON o.hub_id = h.hub_id
GROUP BY h.hub_id, h.hub_name
ORDER BY h.hub_id;


-- ----------------------------------------------------------------------------
-- Q5. High-Return Agents (Tenure > 30 days on 2026-10-26, Return Ratio > 15%)
-- ----------------------------------------------------------------------------
-- Return Ratio Definition:
--   Return Ratio (%) = Returned Attempts / Total Assigned Attempts x 100
--   (Attempt-level grain matches agent responsibility per delivery attempt.)
SELECT
    a.agent_id,
    a.agent_name,
    a.hub_id,
    h.hub_name,
    a.salary_type,
    a.joining_date,
    DATEDIFF('2026-10-26', a.joining_date) AS tenure_days_on_oct26,
    a.active_status,
    SUM(CASE WHEN l.status = 'Assigned'  THEN 1 ELSE 0 END) AS assigned_attempts,
    SUM(CASE WHEN l.status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_attempts,
    SUM(CASE WHEN l.status = 'Hold'      THEN 1 ELSE 0 END) AS hold_attempts,
    SUM(CASE WHEN l.status = 'Returned'  THEN 1 ELSE 0 END) AS returned_attempts,
    ROUND(
        SUM(CASE WHEN l.status = 'Returned' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN l.status = 'Assigned' THEN 1 ELSE 0 END), 0),
        2
    ) AS return_ratio_pct
FROM agents a
JOIN hubs h       ON a.hub_id = h.hub_id
JOIN order_logs l ON a.agent_id = l.agent_id
WHERE DATEDIFF('2026-10-26', a.joining_date) > 30
GROUP BY
    a.agent_id, a.agent_name, a.hub_id, h.hub_name,
    a.salary_type, a.joining_date, a.active_status
HAVING
    SUM(CASE WHEN l.status = 'Returned' THEN 1 ELSE 0 END) * 1.0
    / NULLIF(SUM(CASE WHEN l.status = 'Assigned' THEN 1 ELSE 0 END), 0) > 0.15
ORDER BY return_ratio_pct DESC;


-- ----------------------------------------------------------------------------
-- Q6. Cost per Delivered Order (Week 1 and Week 2)
-- ----------------------------------------------------------------------------
-- Cost Methodology (from agent_salary, costs, rules):
--   - Fixed Agent: (monthly_salary / working_days_per_month) = 650 BDT per worked day
--   - Variable Agent: 300 BDT per worked day + 14 BDT per delivered order
--   - Hold Penalty: 30 BDT per Hold event
--   - Return Penalty: 55 BDT per Returned event
--   - Sliced by activity week (order_logs.event_time)
WITH working_days_rule AS (
    SELECT CAST(value AS DECIMAL(10,2)) AS working_days_per_month
    FROM rules
    WHERE rule = 'Working days per month'
),
unit_costs AS (
    SELECT
        MAX(CASE WHEN what = 'A hold'   THEN amount_bdt END) AS hold_cost_bdt,
        MAX(CASE WHEN what = 'A return' THEN amount_bdt END) AS return_cost_bdt
    FROM costs
),
agent_week_activity AS (
    SELECT
        a.hub_id,
        CASE
            WHEN DATE(l.event_time) BETWEEN '2026-10-13' AND '2026-10-19' THEN 'Week 1 (Oct 13-19)'
            ELSE 'Week 2 (Oct 20-26)'
        END AS week_label,
        a.agent_id,
        a.salary_type,
        COUNT(DISTINCT DATE(l.event_time)) AS days_worked,
        SUM(CASE WHEN l.status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
        SUM(CASE WHEN l.status = 'Hold'      THEN 1 ELSE 0 END) AS hold_events,
        SUM(CASE WHEN l.status = 'Returned'  THEN 1 ELSE 0 END) AS return_events
    FROM order_logs l
    JOIN agents a ON l.agent_id = a.agent_id
    GROUP BY
        a.hub_id,
        CASE
            WHEN DATE(l.event_time) BETWEEN '2026-10-13' AND '2026-10-19' THEN 'Week 1 (Oct 13-19)'
            ELSE 'Week 2 (Oct 20-26)'
        END,
        a.agent_id,
        a.salary_type
),
agent_week_costs AS (
    SELECT
        aw.hub_id,
        aw.week_label,
        aw.delivered_orders,
        CASE
            WHEN aw.salary_type = 'Fixed'
            THEN aw.days_worked * (s.monthly_salary / wdr.working_days_per_month)
            ELSE aw.days_worked * s.daily_allowance + aw.delivered_orders * s.allowance_per_delivery
        END AS labor_cost_bdt,
        aw.hold_events * uc.hold_cost_bdt     AS hold_cost_bdt,
        aw.return_events * uc.return_cost_bdt AS return_cost_bdt
    FROM agent_week_activity aw
    JOIN agent_salary s ON aw.salary_type = s.salary_type
    CROSS JOIN working_days_rule wdr
    CROSS JOIN unit_costs uc
)
SELECT
    h.hub_id,
    h.hub_name,
    awc.week_label,
    SUM(awc.delivered_orders) AS delivered_orders,
    ROUND(SUM(awc.labor_cost_bdt), 2)  AS labor_cost_bdt,
    ROUND(SUM(awc.hold_cost_bdt), 2)   AS hold_cost_bdt,
    ROUND(SUM(awc.return_cost_bdt), 2) AS return_cost_bdt,
    ROUND(SUM(awc.labor_cost_bdt + awc.hold_cost_bdt + awc.return_cost_bdt), 2) AS total_cost_bdt,
    ROUND(
        SUM(awc.labor_cost_bdt + awc.hold_cost_bdt + awc.return_cost_bdt)
        / NULLIF(SUM(awc.delivered_orders), 0),
        2
    ) AS cost_per_delivered_order_bdt
FROM agent_week_costs awc
JOIN hubs h ON awc.hub_id = h.hub_id
GROUP BY h.hub_id, h.hub_name, awc.week_label
ORDER BY awc.week_label, h.hub_id;


-- ----------------------------------------------------------------------------
-- Q7. Agents Needed for the Forecast (4 Weeks: 2026-10-27 to 2026-11-23)
-- ----------------------------------------------------------------------------
-- Staffing & Workload Methodology:
--   - Planning capacity per active agent per week = 40 * 0.85 * 7 = 238 attempts/week.
--   - Inactive agents (A1011 in H01, A1064 in H06) left at end of Week 1, so only
--     Active agents remain available for the forecast.
--   - Expected Attempts = expected_orders * hub's 14-day attempts-per-order ratio
--     (accounts for reattempts triggered by holds, notably 1.3509x at Riverside H03).
WITH params AS (
    SELECT
        MAX(CASE WHEN rule = 'Standard attempts per agent per day' THEN CAST(value AS DECIMAL(10,2)) END) AS std_attempts,
        MAX(CASE WHEN rule = 'Target utilisation' THEN CAST(value AS DECIMAL(10,4)) END) AS target_util
    FROM rules
),
active_headcount AS (
    SELECT
        hub_id,
        SUM(CASE WHEN active_status = 'Active' THEN 1 ELSE 0 END) AS available_agents
    FROM agents
    GROUP BY hub_id
),
hub_attempt_ratio AS (
    SELECT
        o.hub_id,
        COUNT(DISTINCT o.order_id) AS hist_orders,
        SUM(CASE WHEN l.status = 'Assigned' THEN 1 ELSE 0 END) AS hist_attempts,
        SUM(CASE WHEN l.status = 'Assigned' THEN 1 ELSE 0 END) * 1.0 / COUNT(DISTINCT o.order_id) AS attempts_per_order
    FROM orders o
    JOIN order_logs l ON o.order_id = l.order_id
    GROUP BY o.hub_id
)
SELECT
    vf.hub_id,
    h.hub_name,
    h.cluster,
    vf.week_start,
    vf.week_end,
    vf.expected_orders,
    ROUND(har.attempts_per_order, 4) AS hist_attempts_per_order,
    ROUND(vf.expected_orders * har.attempts_per_order, 0) AS expected_attempts,
    ROUND(p.std_attempts * p.target_util * 7, 0) AS target_attempts_per_agent_wk,
    ROUND((vf.expected_orders * har.attempts_per_order) / (p.std_attempts * p.target_util * 7), 2) AS required_agents_exact,
    CEIL((vf.expected_orders * har.attempts_per_order) / (p.std_attempts * p.target_util * 7)) AS required_agents_ceil,
    ah.available_agents,
    CEIL((vf.expected_orders * har.attempts_per_order) / (p.std_attempts * p.target_util * 7)) - ah.available_agents AS staffing_gap
FROM volume_forecast vf
JOIN hubs h              ON vf.hub_id = h.hub_id
JOIN active_headcount ah ON vf.hub_id = ah.hub_id
JOIN hub_attempt_ratio har ON vf.hub_id = har.hub_id
CROSS JOIN params p
ORDER BY vf.hub_id, vf.week_start;
