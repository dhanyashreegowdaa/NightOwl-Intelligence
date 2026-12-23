-- Phase 4: Customer-Level Intent-to-Treat (ITT) Experiment Table (DuckDB SQL)
-- Starts from COMPLETE experiment_assignments_clean (42,000 customers) and LEFT JOINs
-- customer-level aggregated outcomes. Preserves ALL zero-order assigned users!
-- Additive outcomes default to 0; conditional averages remain NULL when orders = 0.

CREATE OR REPLACE TABLE experiment_user_metrics AS
WITH pre_launch_agg AS (
    SELECT
        customer_id,
        COUNT(*) AS pre_launch_orders,
        SUM(gross_gmv) AS pre_launch_gmv,
        SUM(discount) AS pre_launch_discounts,
        SUM(net_revenue_scenario_a) AS pre_launch_net_revenue_a,
        SUM(contribution_before_store_a) AS pre_launch_cm_a,
        SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS pre_launch_on_time_orders
    FROM order_unit_economics
    WHERE NOT is_post_launch
    GROUP BY customer_id
),
post_day_agg AS (
    SELECT
        customer_id,
        COUNT(*) AS post_day_orders,
        SUM(gross_gmv) AS post_day_gmv,
        SUM(net_gmv) AS post_day_net_gmv,
        SUM(discount) AS post_day_discounts,
        SUM(delivery_fee) AS post_day_delivery_fees,
        SUM(refund_amount) AS post_day_refund_amount,
        SUM(net_revenue_scenario_a) AS post_day_net_revenue_a,
        SUM(variable_cost) AS post_day_variable_cost,
        SUM(contribution_before_store_a) AS post_day_cm_a,
        SUM(contribution_before_store_b) AS post_day_cm_b,
        SUM(contribution_before_store_c) AS post_day_cm_c,
        SUM(delivered_minutes) AS post_day_delivered_min_sum,
        SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS post_day_on_time_orders
    FROM order_unit_economics
    WHERE is_post_launch AND NOT is_night
    GROUP BY customer_id
),
post_night_agg AS (
    SELECT
        customer_id,
        COUNT(*) AS post_night_orders,
        SUM(gross_gmv) AS post_night_gmv,
        SUM(net_gmv) AS post_night_net_gmv,
        SUM(discount) AS post_night_discounts,
        SUM(delivery_fee) AS post_night_delivery_fees,
        SUM(refund_amount) AS post_night_refund_amount,
        SUM(net_revenue_scenario_a) AS post_night_net_revenue_a,
        SUM(net_revenue_scenario_b) AS post_night_net_revenue_b,
        SUM(net_revenue_scenario_c) AS post_night_net_revenue_c,
        SUM(rider_cost) AS post_night_rider_cost,
        SUM(packaging_cost) AS post_night_packaging_cost,
        SUM(variable_cost) AS post_night_variable_cost,
        SUM(allocated_store_cost) AS post_night_allocated_store_cost,
        SUM(contribution_before_store_a) AS post_night_cm_before_store_a,
        SUM(contribution_before_store_b) AS post_night_cm_before_store_b,
        SUM(contribution_before_store_c) AS post_night_cm_before_store_c,
        SUM(contribution_after_store_a) AS post_night_cm_after_store_a,
        SUM(contribution_after_store_b) AS post_night_cm_after_store_b,
        SUM(contribution_after_store_c) AS post_night_cm_after_store_c,
        SUM(delivered_minutes) AS post_night_delivered_min_sum,
        SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS post_night_on_time_orders,
        COUNT(DISTINCT delivery_fee) AS post_night_distinct_fees,
        MIN(delivery_fee) AS post_night_min_fee,
        MAX(delivery_fee) AS post_night_max_fee
    FROM order_unit_economics
    WHERE is_post_launch AND is_night
    GROUP BY customer_id
)
SELECT
    e.customer_id,
    e.experiment_group,
    e.assigned_at,
    c.city,
    c.signup_date,
    DATEDIFF('day', c.signup_date, e.assigned_at) AS tenure_days_at_launch,
    -- Pre-treatment covariates (strictly pre-launch; safe for balance & CUPED)
    COALESCE(pre.pre_launch_orders, 0) AS pre_launch_orders,
    COALESCE(pre.pre_launch_gmv, 0.0) AS pre_launch_gmv,
    COALESCE(pre.pre_launch_discounts, 0.0) AS pre_launch_discounts,
    COALESCE(pre.pre_launch_net_revenue_a, 0.0) AS pre_launch_net_revenue_a,
    COALESCE(pre.pre_launch_cm_a, 0.0) AS pre_launch_cm_a,
    COALESCE(pre.pre_launch_on_time_orders, 0) AS pre_launch_on_time_orders,
    CASE WHEN COALESCE(pre.pre_launch_orders, 0) > 0
         THEN pre.pre_launch_on_time_orders * 1.0 / pre.pre_launch_orders
         ELSE NULL END AS pre_launch_on_time_rate,
    -- Post-launch day outcomes (additive: 0 when no orders)
    COALESCE(pd.post_day_orders, 0) AS post_day_orders,
    COALESCE(pd.post_day_gmv, 0.0) AS post_day_gmv,
    COALESCE(pd.post_day_net_gmv, 0.0) AS post_day_net_gmv,
    COALESCE(pd.post_day_discounts, 0.0) AS post_day_discounts,
    COALESCE(pd.post_day_delivery_fees, 0.0) AS post_day_delivery_fees,
    COALESCE(pd.post_day_refund_amount, 0.0) AS post_day_refund_amount,
    COALESCE(pd.post_day_net_revenue_a, 0.0) AS post_day_net_revenue_a,
    COALESCE(pd.post_day_variable_cost, 0.0) AS post_day_variable_cost,
    COALESCE(pd.post_day_cm_a, 0.0) AS post_day_cm_a,
    COALESCE(pd.post_day_cm_b, 0.0) AS post_day_cm_b,
    COALESCE(pd.post_day_cm_c, 0.0) AS post_day_cm_c,
    -- Post-launch night outcomes (additive: 0 when no orders)
    COALESCE(pn.post_night_orders, 0) AS post_night_orders,
    CASE WHEN COALESCE(pn.post_night_orders, 0) > 0 THEN 1 ELSE 0 END AS night_converted,
    COALESCE(pn.post_night_gmv, 0.0) AS post_night_gmv,
    COALESCE(pn.post_night_net_gmv, 0.0) AS post_night_net_gmv,
    COALESCE(pn.post_night_discounts, 0.0) AS post_night_discounts,
    COALESCE(pn.post_night_delivery_fees, 0.0) AS post_night_delivery_fees,
    COALESCE(pn.post_night_refund_amount, 0.0) AS post_night_refund_amount,
    COALESCE(pn.post_night_net_revenue_a, 0.0) AS post_night_net_revenue_a,
    COALESCE(pn.post_night_net_revenue_b, 0.0) AS post_night_net_revenue_b,
    COALESCE(pn.post_night_net_revenue_c, 0.0) AS post_night_net_revenue_c,
    COALESCE(pn.post_night_rider_cost, 0.0) AS post_night_rider_cost,
    COALESCE(pn.post_night_packaging_cost, 0.0) AS post_night_packaging_cost,
    COALESCE(pn.post_night_variable_cost, 0.0) AS post_night_variable_cost,
    COALESCE(pn.post_night_allocated_store_cost, 0.0) AS post_night_allocated_store_cost,
    COALESCE(pn.post_night_cm_before_store_a, 0.0) AS post_night_cm_before_store_a,
    COALESCE(pn.post_night_cm_before_store_b, 0.0) AS post_night_cm_before_store_b,
    COALESCE(pn.post_night_cm_before_store_c, 0.0) AS post_night_cm_before_store_c,
    COALESCE(pn.post_night_cm_after_store_a, 0.0) AS post_night_cm_after_store_a,
    COALESCE(pn.post_night_cm_after_store_b, 0.0) AS post_night_cm_after_store_b,
    COALESCE(pn.post_night_cm_after_store_c, 0.0) AS post_night_cm_after_store_c,
    COALESCE(pn.post_night_on_time_orders, 0) AS post_night_on_time_orders,
    -- Total post-launch outcomes (day + night)
    (COALESCE(pd.post_day_orders, 0) + COALESCE(pn.post_night_orders, 0)) AS post_total_orders,
    (COALESCE(pd.post_day_gmv, 0.0) + COALESCE(pn.post_night_gmv, 0.0)) AS post_total_gmv,
    (COALESCE(pd.post_day_net_gmv, 0.0) + COALESCE(pn.post_night_net_gmv, 0.0)) AS post_total_net_gmv,
    (COALESCE(pd.post_day_refund_amount, 0.0) + COALESCE(pn.post_night_refund_amount, 0.0)) AS post_total_refund_amount,
    (COALESCE(pd.post_day_cm_a, 0.0) + COALESCE(pn.post_night_cm_before_store_a, 0.0)) AS post_total_cm_before_store_a,
    (COALESCE(pd.post_day_cm_a, 0.0) + COALESCE(pn.post_night_cm_after_store_a, 0.0)) AS post_total_cm_after_store_a,
    (COALESCE(pd.post_day_cm_b, 0.0) + COALESCE(pn.post_night_cm_after_store_b, 0.0)) AS post_total_cm_after_store_b,
    (COALESCE(pd.post_day_cm_c, 0.0) + COALESCE(pn.post_night_cm_after_store_c, 0.0)) AS post_total_cm_after_store_c,
    -- Conditional descriptive metrics (NULL when customer has no qualifying orders!)
    CASE WHEN COALESCE(pn.post_night_orders, 0) > 0
         THEN pn.post_night_gmv / pn.post_night_orders
         ELSE NULL END AS night_aov_gross_gmv,
    CASE WHEN COALESCE(pn.post_night_orders, 0) > 0
         THEN pn.post_night_delivered_min_sum / pn.post_night_orders
         ELSE NULL END AS night_avg_delivered_minutes,
    CASE WHEN COALESCE(pn.post_night_orders, 0) > 0
         THEN pn.post_night_on_time_orders * 1.0 / pn.post_night_orders
         ELSE NULL END AS night_on_time_rate,
    CASE WHEN COALESCE(pd.post_day_orders, 0) > 0
         THEN pd.post_day_gmv / pd.post_day_orders
         ELSE NULL END AS post_day_aov_gross_gmv,
    -- Explicit zero-order indicators
    (e.delivered_order_count = 0) AS is_zero_delivered_full,
    ((COALESCE(pd.post_day_orders, 0) + COALESCE(pn.post_night_orders, 0)) = 0) AS is_zero_delivered_post_launch,
    (COALESCE(pn.post_night_orders, 0) = 0) AS is_zero_delivered_post_launch_night,
    -- Treatment compliance check columns
    COALESCE(pn.post_night_distinct_fees, 0) AS post_night_distinct_fees,
    pn.post_night_min_fee,
    pn.post_night_max_fee,
    CASE
        WHEN COALESCE(pn.post_night_orders, 0) = 0 THEN NULL
        WHEN e.experiment_group = 'free_delivery' THEN (pn.post_night_min_fee = 0.0 AND pn.post_night_max_fee = 0.0)
        WHEN e.experiment_group = 'control' THEN (pn.post_night_min_fee = 25.0 AND pn.post_night_max_fee = 25.0)
        ELSE FALSE
    END AS is_night_fee_compliant
FROM experiment_assignments_clean e
INNER JOIN customers_clean c
    ON e.customer_id = c.customer_id
LEFT JOIN pre_launch_agg pre
    ON e.customer_id = pre.customer_id
LEFT JOIN post_day_agg pd
    ON e.customer_id = pd.customer_id
LEFT JOIN post_night_agg pn
    ON e.customer_id = pn.customer_id
ORDER BY e.customer_id;
