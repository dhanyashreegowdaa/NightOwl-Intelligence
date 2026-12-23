-- Phase 3: Profitability Breakdowns & Refund Sensitivity Tables (DuckDB SQL)
-- All fixed night store costs are joined from night_store_calendar / store_night_profitability
-- at matching grain to guarantee zero multiplication and preserve zero-order store-nights.

-- 1. City profitability (post-launch, day vs night; zero double-counting across rows)
CREATE OR REPLACE TABLE city_profitability AS
WITH fixed_by_city AS (
    SELECT
        city,
        COUNT(*) AS store_nights,
        SUM(fixed_store_night_cost_inr) AS total_fixed_store_cost
    FROM night_store_calendar
    GROUP BY city
),
orders_agg AS (
    SELECT
        city,
        day_night_band,
        COUNT(*) AS delivered_orders,
        SUM(gross_gmv) AS gross_gmv,
        SUM(net_gmv) AS net_gmv,
        SUM(discount) AS discounts,
        SUM(delivery_fee) AS delivery_fees,
        SUM(refund_amount) AS refund_amount,
        SUM(net_revenue_scenario_a) AS net_revenue_a,
        SUM(net_revenue_scenario_b) AS net_revenue_b,
        SUM(net_revenue_scenario_c) AS net_revenue_c,
        SUM(rider_cost) AS rider_costs,
        SUM(packaging_cost) AS packaging_costs,
        SUM(variable_cost) AS variable_costs,
        SUM(contribution_before_store_a) AS contribution_before_store_a,
        SUM(contribution_before_store_b) AS contribution_before_store_b,
        SUM(contribution_before_store_c) AS contribution_before_store_c,
        SUM(CASE WHEN is_profitable_before_store_a THEN 1 ELSE 0 END) AS profitable_orders_before_store_a,
        SUM(CASE WHEN is_profitable_after_store_a THEN 1 ELSE 0 END) AS profitable_orders_after_store_a
    FROM order_unit_economics
    WHERE is_post_launch
    GROUP BY city, day_night_band
)
SELECT
    o.city,
    o.day_night_band,
    o.delivered_orders,
    o.gross_gmv,
    o.net_gmv,
    o.gross_gmv / NULLIF(o.delivered_orders, 0) AS aov_gross_gmv,
    o.discounts,
    o.delivery_fees,
    o.refund_amount,
    o.net_revenue_a,
    o.rider_costs,
    o.packaging_costs,
    CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END AS allocated_store_costs,
    CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.store_nights, 0) ELSE 0 END AS store_nights,
    o.contribution_before_store_a,
    (o.contribution_before_store_a - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) AS total_cm_after_store_a,
    (o.contribution_before_store_a - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) / NULLIF(o.delivered_orders, 0) AS cm_per_order_after_store_a,
    ((o.contribution_before_store_a - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) / NULLIF(o.net_revenue_a, 0.0)) * 100.0 AS cm_pct_net_rev_a,
    o.contribution_before_store_a / NULLIF(o.delivered_orders, 0) AS cm_per_order_before_store_a,
    -- Refund scenarios (post-store fixed cost)
    (o.contribution_before_store_b - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) AS total_cm_after_store_b,
    (o.contribution_before_store_b - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) / NULLIF(o.delivered_orders, 0) AS cm_per_order_after_store_b,
    ((o.contribution_before_store_b - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) / NULLIF(o.net_revenue_b, 0.0)) * 100.0 AS cm_pct_net_rev_b,
    (o.contribution_before_store_c - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) AS total_cm_after_store_c,
    (o.contribution_before_store_c - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) / NULLIF(o.delivered_orders, 0) AS cm_per_order_after_store_c,
    ((o.contribution_before_store_c - CASE WHEN o.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) / NULLIF(o.net_revenue_c, 0.0)) * 100.0 AS cm_pct_net_rev_c,
    o.profitable_orders_before_store_a,
    (o.profitable_orders_before_store_a * 100.0) / NULLIF(o.delivered_orders, 0) AS profitable_orders_before_store_pct_a,
    o.profitable_orders_after_store_a,
    (o.profitable_orders_after_store_a * 100.0) / NULLIF(o.delivered_orders, 0) AS profitable_orders_after_store_pct_a
FROM orders_agg o
LEFT JOIN fixed_by_city f ON o.city = f.city
ORDER BY o.day_night_band, o.city;


-- 2. Hourly profitability (post-launch, all 24 IST hours 0..23)
-- Note: Night fixed store cost is NOT split artificially across individual hours 0-3
-- because the store is staffed for the entire 4-hour block; allocated_store_costs
-- sums each order's store-night share so SUM across hours 0-3 equals INR 2,060,800.
CREATE OR REPLACE TABLE hourly_profitability AS
WITH hours AS (
    SELECT hour, rider_cost_per_order, is_night_hour
    FROM cost_rider_by_hour_clean
),
agg AS (
    SELECT
        order_hour,
        COUNT(*) AS delivered_orders,
        SUM(gross_gmv) AS gross_gmv,
        SUM(net_gmv) AS net_gmv,
        SUM(discount) AS discounts,
        SUM(delivery_fee) AS delivery_fees,
        SUM(refund_amount) AS refund_amount,
        SUM(net_revenue_scenario_a) AS net_revenue_a,
        SUM(net_revenue_scenario_b) AS net_revenue_b,
        SUM(net_revenue_scenario_c) AS net_revenue_c,
        SUM(rider_cost) AS rider_costs,
        SUM(packaging_cost) AS packaging_costs,
        SUM(allocated_store_cost) AS allocated_store_costs,
        SUM(contribution_before_store_a) AS contribution_before_store_a,
        SUM(contribution_after_store_a) AS total_cm_after_store_a,
        SUM(contribution_after_store_b) AS total_cm_after_store_b,
        SUM(contribution_after_store_c) AS total_cm_after_store_c,
        SUM(CASE WHEN is_profitable_after_store_a THEN 1 ELSE 0 END) AS profitable_orders_after_store_a
    FROM order_unit_economics
    WHERE is_post_launch
    GROUP BY order_hour
)
SELECT
    h.hour AS order_hour,
    CASE WHEN h.is_night_hour THEN 'night' ELSE 'day' END AS day_night_band,
    h.rider_cost_per_order AS unit_rider_cost,
    COALESCE(a.delivered_orders, 0) AS delivered_orders,
    COALESCE(a.gross_gmv, 0.0) AS gross_gmv,
    COALESCE(a.net_gmv, 0.0) AS net_gmv,
    a.gross_gmv / NULLIF(a.delivered_orders, 0) AS aov_gross_gmv,
    COALESCE(a.discounts, 0.0) AS discounts,
    COALESCE(a.delivery_fees, 0.0) AS delivery_fees,
    COALESCE(a.refund_amount, 0.0) AS refund_amount,
    COALESCE(a.net_revenue_a, 0.0) AS net_revenue_a,
    COALESCE(a.rider_costs, 0.0) AS rider_costs,
    COALESCE(a.packaging_costs, 0.0) AS packaging_costs,
    COALESCE(a.allocated_store_costs, 0.0) AS allocated_store_costs,
    COALESCE(a.contribution_before_store_a, 0.0) AS contribution_before_store_a,
    a.contribution_before_store_a / NULLIF(a.delivered_orders, 0) AS cm_per_order_before_store_a,
    COALESCE(a.total_cm_after_store_a, 0.0) AS total_cm_after_store_a,
    a.total_cm_after_store_a / NULLIF(a.delivered_orders, 0) AS cm_per_order_after_store_a,
    (a.total_cm_after_store_a / NULLIF(a.net_revenue_a, 0.0)) * 100.0 AS cm_pct_net_rev_a,
    COALESCE(a.total_cm_after_store_b, 0.0) AS total_cm_after_store_b,
    a.total_cm_after_store_b / NULLIF(a.delivered_orders, 0) AS cm_per_order_after_store_b,
    COALESCE(a.total_cm_after_store_c, 0.0) AS total_cm_after_store_c,
    a.total_cm_after_store_c / NULLIF(a.delivered_orders, 0) AS cm_per_order_after_store_c,
    COALESCE(a.profitable_orders_after_store_a, 0) AS profitable_orders_after_store_a,
    (COALESCE(a.profitable_orders_after_store_a, 0) * 100.0) / NULLIF(a.delivered_orders, 0) AS profitable_orders_after_store_pct_a
FROM hours h
LEFT JOIN agg a ON h.hour = a.order_hour
ORDER BY h.hour;


-- 3. Weekly profitability (all 16 weeks, by launch_period and day_night_band)
CREATE OR REPLACE TABLE weekly_profitability AS
WITH fixed_by_week AS (
    SELECT
        week_number,
        COUNT(*) AS store_nights,
        SUM(fixed_store_night_cost_inr) AS total_fixed_store_cost
    FROM night_store_calendar
    GROUP BY week_number
),
agg AS (
    SELECT
        week_number,
        launch_period,
        day_night_band,
        MIN(order_date) AS week_start_date,
        MAX(order_date) AS week_end_date,
        COUNT(*) AS delivered_orders,
        SUM(gross_gmv) AS gross_gmv,
        SUM(net_gmv) AS net_gmv,
        SUM(discount) AS discounts,
        SUM(delivery_fee) AS delivery_fees,
        SUM(refund_amount) AS refund_amount,
        SUM(net_revenue_scenario_a) AS net_revenue_a,
        SUM(net_revenue_scenario_b) AS net_revenue_b,
        SUM(net_revenue_scenario_c) AS net_revenue_c,
        SUM(rider_cost) AS rider_costs,
        SUM(packaging_cost) AS packaging_costs,
        SUM(contribution_before_store_a) AS contribution_before_store_a,
        SUM(contribution_before_store_b) AS contribution_before_store_b,
        SUM(contribution_before_store_c) AS contribution_before_store_c
    FROM order_unit_economics
    GROUP BY week_number, launch_period, day_night_band
)
SELECT
    a.week_number,
    a.launch_period,
    a.day_night_band,
    a.week_start_date,
    a.week_end_date,
    a.delivered_orders,
    a.gross_gmv,
    a.net_gmv,
    a.gross_gmv / NULLIF(a.delivered_orders, 0) AS aov_gross_gmv,
    a.discounts,
    a.delivery_fees,
    a.refund_amount,
    a.net_revenue_a,
    a.rider_costs,
    a.packaging_costs,
    CASE WHEN a.launch_period = 'post_launch' AND a.day_night_band = 'night'
         THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END AS allocated_store_costs,
    CASE WHEN a.launch_period = 'post_launch' AND a.day_night_band = 'night'
         THEN COALESCE(f.store_nights, 0) ELSE 0 END AS store_nights,
    a.contribution_before_store_a,
    (a.contribution_before_store_a - CASE WHEN a.launch_period = 'post_launch' AND a.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) AS total_cm_after_store_a,
    (a.contribution_before_store_a - CASE WHEN a.launch_period = 'post_launch' AND a.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) / NULLIF(a.delivered_orders, 0) AS cm_per_order_after_store_a,
    ((a.contribution_before_store_a - CASE WHEN a.launch_period = 'post_launch' AND a.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) / NULLIF(a.net_revenue_a, 0.0)) * 100.0 AS cm_pct_net_rev_a,
    (a.contribution_before_store_b - CASE WHEN a.launch_period = 'post_launch' AND a.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) AS total_cm_after_store_b,
    (a.contribution_before_store_c - CASE WHEN a.launch_period = 'post_launch' AND a.day_night_band = 'night' THEN COALESCE(f.total_fixed_store_cost, 0.0) ELSE 0.0 END) AS total_cm_after_store_c
FROM agg a
LEFT JOIN fixed_by_week f ON a.week_number = f.week_number
ORDER BY a.week_number, a.day_night_band;


-- 4. Experiment group descriptive profitability (NOT causal A/B inference; Phase 4 owns testing!)
CREATE OR REPLACE TABLE experiment_group_profitability AS
WITH assigned AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(CASE WHEN delivered_order_count = 0 THEN 1 ELSE 0 END) AS zero_delivered_full_users,
        SUM(CASE WHEN post_launch_night_delivered_orders = 0 THEN 1 ELSE 0 END) AS zero_post_launch_night_users
    FROM experiment_assignments_clean
    GROUP BY experiment_group
),
ord AS (
    SELECT
        experiment_group,
        day_night_band,
        COUNT(*) AS delivered_orders,
        COUNT(DISTINCT customer_id) AS ordering_users,
        SUM(gross_gmv) AS gross_gmv,
        SUM(net_gmv) AS net_gmv,
        SUM(discount) AS discounts,
        SUM(delivery_fee) AS delivery_fees,
        SUM(refund_amount) AS refund_amount,
        SUM(net_revenue_scenario_a) AS net_revenue_a,
        SUM(rider_cost) AS rider_costs,
        SUM(packaging_cost) AS packaging_costs,
        SUM(allocated_store_cost) AS allocated_store_costs,
        SUM(contribution_before_store_a) AS contribution_before_store_a,
        SUM(contribution_after_store_a) AS total_cm_after_store_a,
        SUM(contribution_after_store_b) AS total_cm_after_store_b,
        SUM(contribution_after_store_c) AS total_cm_after_store_c
    FROM order_unit_economics
    WHERE is_post_launch
    GROUP BY experiment_group, day_night_band
)
SELECT
    o.experiment_group,
    o.day_night_band,
    a.assigned_users,
    a.zero_delivered_full_users,
    a.zero_post_launch_night_users,
    o.ordering_users,
    o.delivered_orders,
    o.gross_gmv,
    o.net_gmv,
    o.gross_gmv / NULLIF(o.delivered_orders, 0) AS aov_gross_gmv,
    o.discounts,
    o.delivery_fees,
    o.refund_amount,
    o.net_revenue_a,
    o.rider_costs,
    o.packaging_costs,
    o.allocated_store_costs,
    o.contribution_before_store_a,
    o.total_cm_after_store_a,
    o.total_cm_after_store_a / NULLIF(o.delivered_orders, 0) AS cm_per_order_after_store_a,
    (o.total_cm_after_store_a / NULLIF(o.net_revenue_a, 0.0)) * 100.0 AS cm_pct_net_rev_a,
    o.total_cm_after_store_b,
    o.total_cm_after_store_b / NULLIF(o.delivered_orders, 0) AS cm_per_order_after_store_b,
    o.total_cm_after_store_c,
    o.total_cm_after_store_c / NULLIF(o.delivered_orders, 0) AS cm_per_order_after_store_c
FROM ord o
INNER JOIN assigned a ON o.experiment_group = a.experiment_group
ORDER BY o.day_night_band, o.experiment_group;


-- 5. Refund sensitivity analysis (Scenarios A, B, C across key post-launch segments)
CREATE OR REPLACE TABLE refund_sensitivity_analysis AS
WITH seg AS (
    SELECT 'ALL_POST_LAUNCH' AS segment, 'overall' AS day_night_band,
           COUNT(*) AS delivered_orders, SUM(gross_gmv) AS gross_gmv, SUM(net_gmv) AS net_gmv,
           SUM(discount) AS discounts, SUM(delivery_fee) AS delivery_fees, SUM(refund_amount) AS refund_amount,
           SUM(rider_cost) AS rider_costs, SUM(packaging_cost) AS packaging_costs,
           SUM(net_revenue_scenario_a) AS rev_a, SUM(net_revenue_scenario_b) AS rev_b, SUM(net_revenue_scenario_c) AS rev_c,
           SUM(contribution_before_store_a) AS cm_pre_a, SUM(contribution_before_store_b) AS cm_pre_b, SUM(contribution_before_store_c) AS cm_pre_c,
           (SELECT SUM(fixed_store_night_cost_inr) FROM night_store_calendar) AS fixed_store_cost
    FROM order_unit_economics WHERE is_post_launch
    UNION ALL
    SELECT 'POST_LAUNCH_DAY', 'day',
           COUNT(*), SUM(gross_gmv), SUM(net_gmv), SUM(discount), SUM(delivery_fee), SUM(refund_amount),
           SUM(rider_cost), SUM(packaging_cost),
           SUM(net_revenue_scenario_a), SUM(net_revenue_scenario_b), SUM(net_revenue_scenario_c),
           SUM(contribution_before_store_a), SUM(contribution_before_store_b), SUM(contribution_before_store_c),
           0.0
    FROM order_unit_economics WHERE is_post_launch AND NOT is_night
    UNION ALL
    SELECT 'POST_LAUNCH_NIGHT', 'night',
           COUNT(*), SUM(gross_gmv), SUM(net_gmv), SUM(discount), SUM(delivery_fee), SUM(refund_amount),
           SUM(rider_cost), SUM(packaging_cost),
           SUM(net_revenue_scenario_a), SUM(net_revenue_scenario_b), SUM(net_revenue_scenario_c),
           SUM(contribution_before_store_a), SUM(contribution_before_store_b), SUM(contribution_before_store_c),
           (SELECT SUM(fixed_store_night_cost_inr) FROM night_store_calendar)
    FROM order_unit_economics WHERE is_post_launch AND is_night
    UNION ALL
    SELECT 'CITY_NIGHT_' || UPPER(c.city), 'night',
           c.delivered_orders, c.gross_gmv, c.net_gmv, c.discounts, c.delivery_fees, c.refund_amount,
           c.rider_costs, c.packaging_costs,
           c.net_revenue_a,
           (c.net_revenue_a - (SELECT gross_margin_on_goods FROM cost_sheet_params LIMIT 1) * c.refund_amount),
           (c.net_revenue_a - c.refund_amount),
           c.contribution_before_store_a,
           (c.contribution_before_store_a - (SELECT gross_margin_on_goods FROM cost_sheet_params LIMIT 1) * c.refund_amount),
           (c.contribution_before_store_a - c.refund_amount),
           c.allocated_store_costs
    FROM city_profitability c
    WHERE c.day_night_band = 'night'
)
SELECT
    segment, day_night_band, 'A_OFFICIAL_PRE_REFUND' AS scenario,
    delivered_orders, gross_gmv, net_gmv, discounts, delivery_fees, refund_amount,
    rev_a AS net_revenue, rider_costs, packaging_costs, fixed_store_cost AS allocated_store_costs,
    cm_pre_a AS contribution_before_store,
    (cm_pre_a - fixed_store_cost) AS total_cm_after_store,
    (cm_pre_a - fixed_store_cost) / NULLIF(delivered_orders, 0) AS cm_per_order_after_store,
    ((cm_pre_a - fixed_store_cost) / NULLIF(rev_a, 0.0)) * 100.0 AS cm_pct_net_rev,
    ((cm_pre_a - fixed_store_cost) > 0.0) AS is_profitable
FROM seg
UNION ALL
SELECT
    segment, day_night_band, 'B_MARGIN_REVERSAL_22PCT',
    delivered_orders, gross_gmv, net_gmv, discounts, delivery_fees, refund_amount,
    rev_b, rider_costs, packaging_costs, fixed_store_cost,
    cm_pre_b,
    (cm_pre_b - fixed_store_cost),
    (cm_pre_b - fixed_store_cost) / NULLIF(delivered_orders, 0),
    ((cm_pre_b - fixed_store_cost) / NULLIF(rev_b, 0.0)) * 100.0,
    ((cm_pre_b - fixed_store_cost) > 0.0)
FROM seg
UNION ALL
SELECT
    segment, day_night_band, 'C_FULL_REFUND_LOSS_100PCT',
    delivered_orders, gross_gmv, net_gmv, discounts, delivery_fees, refund_amount,
    rev_c, rider_costs, packaging_costs, fixed_store_cost,
    cm_pre_c,
    (cm_pre_c - fixed_store_cost),
    (cm_pre_c - fixed_store_cost) / NULLIF(delivered_orders, 0),
    ((cm_pre_c - fixed_store_cost) / NULLIF(rev_c, 0.0)) * 100.0,
    ((cm_pre_c - fixed_store_cost) > 0.0)
FROM seg
ORDER BY segment, scenario;
