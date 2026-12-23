-- Phase 3: Core Unit Economics & Store-Night Profitability Tables (DuckDB SQL)
-- Uses cost_sheet_params (loaded dynamically from data/raw/cost_sheet.json).
-- Maintains full DOUBLE precision internally; round only at presentation layer.
-- Zero hardcoded answer values or magic cost numbers.

CREATE OR REPLACE TABLE order_unit_economics AS
WITH params AS (
    SELECT
        gross_margin_on_goods,
        packaging_cost_per_order,
        night_store_cost_per_store_per_night_inr
    FROM cost_sheet_params
    LIMIT 1
),
base AS (
    SELECT
        o.order_id,
        o.customer_id,
        o.store_id,
        o.rider_id,
        o.city,
        o.night_enabled_store,
        o.created_at_ist,
        o.order_date,
        o.order_hour,
        o.day_of_week,
        o.week_number,
        o.is_night,
        o.day_night_band,
        o.is_post_launch,
        o.launch_period,
        o.experiment_group,
        o.promo_code,
        o.promised_minutes,
        o.delivered_minutes,
        o.is_on_time,
        o.has_refund,
        o.refund_count,
        o.refund_type,
        o.gross_gmv,
        o.refund_amount,
        o.refund_gmv_signed,
        o.net_gmv,
        o.discount,
        o.delivery_fee,
        -- Official Scenario A revenue (pre-refund adjustment)
        (p.gross_margin_on_goods * (o.gross_gmv - o.discount) + o.delivery_fee) AS net_revenue_scenario_a,
        -- Variable costs (hourly rider cost lookup + packaging charged exactly once)
        h.rider_cost_per_order AS rider_cost,
        p.packaging_cost_per_order AS packaging_cost,
        (h.rider_cost_per_order + p.packaging_cost_per_order) AS variable_cost,
        -- Allocated fixed night store cost (ONLY post-launch night orders at enabled stores)
        CASE
            WHEN o.is_post_launch AND o.is_night THEN c.fixed_cost_per_order_inr
            ELSE 0.0
        END AS allocated_store_cost,
        p.gross_margin_on_goods AS margin_rate
    FROM orders_reconciled o
    CROSS JOIN params p
    INNER JOIN cost_rider_by_hour_clean h
        ON o.order_hour = h.hour
    LEFT JOIN night_store_calendar c
        ON o.store_id = c.store_id
       AND o.order_date = c.night_date
       AND o.is_post_launch
       AND o.is_night
)
SELECT
    order_id,
    customer_id,
    store_id,
    rider_id,
    city,
    night_enabled_store,
    created_at_ist,
    order_date,
    order_hour,
    day_of_week,
    week_number,
    is_night,
    day_night_band,
    is_post_launch,
    launch_period,
    experiment_group,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_on_time,
    has_refund,
    refund_count,
    refund_type,
    gross_gmv,
    refund_amount,
    refund_gmv_signed,
    net_gmv,
    discount,
    delivery_fee,
    -- Scenario A: Official delivered-order formula (before refund adjustment)
    net_revenue_scenario_a,
    rider_cost,
    packaging_cost,
    variable_cost,
    allocated_store_cost,
    (net_revenue_scenario_a - variable_cost) AS contribution_before_store_a,
    (net_revenue_scenario_a - variable_cost - allocated_store_cost) AS contribution_after_store_a,
    -- Scenario B: Goods-margin reversal (-22% of linked refund GMV)
    (net_revenue_scenario_a - margin_rate * refund_amount) AS net_revenue_scenario_b,
    (net_revenue_scenario_a - margin_rate * refund_amount - variable_cost) AS contribution_before_store_b,
    (net_revenue_scenario_a - margin_rate * refund_amount - variable_cost - allocated_store_cost) AS contribution_after_store_b,
    -- Scenario C: Full refund-loss stress test (-100% of linked refund GMV)
    (net_revenue_scenario_a - refund_amount) AS net_revenue_scenario_c,
    (net_revenue_scenario_a - refund_amount - variable_cost) AS contribution_before_store_c,
    (net_revenue_scenario_a - refund_amount - variable_cost - allocated_store_cost) AS contribution_after_store_c,
    -- Order-level profitability indicators
    ((net_revenue_scenario_a - variable_cost) > 0.0) AS is_profitable_before_store_a,
    ((net_revenue_scenario_a - variable_cost - allocated_store_cost) > 0.0) AS is_profitable_after_store_a,
    ((net_revenue_scenario_a - margin_rate * refund_amount - variable_cost - allocated_store_cost) > 0.0) AS is_profitable_after_store_b,
    ((net_revenue_scenario_a - refund_amount - variable_cost - allocated_store_cost) > 0.0) AS is_profitable_after_store_c
FROM base;


-- Complete post-launch night store operating profitability (preserves zero-order store-nights!)
CREATE OR REPLACE TABLE store_night_profitability AS
WITH night_agg AS (
    SELECT
        store_id,
        order_date AS night_date,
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
        SUM(CASE WHEN is_profitable_after_store_a THEN 1 ELSE 0 END) AS profitable_orders_after_store_a
    FROM order_unit_economics
    WHERE is_post_launch AND is_night
    GROUP BY store_id, order_date
)
SELECT
    c.store_id,
    c.city,
    c.night_date,
    c.week_number,
    c.night_enabled,
    COALESCE(n.delivered_orders, 0) AS delivered_orders,
    (COALESCE(n.delivered_orders, 0) = 0) AS has_zero_orders,
    COALESCE(n.gross_gmv, 0.0) AS gross_gmv,
    COALESCE(n.net_gmv, 0.0) AS net_gmv,
    COALESCE(n.discounts, 0.0) AS discounts,
    COALESCE(n.delivery_fees, 0.0) AS delivery_fees,
    COALESCE(n.refund_amount, 0.0) AS refund_amount,
    COALESCE(n.net_revenue_a, 0.0) AS net_revenue_a,
    COALESCE(n.net_revenue_b, 0.0) AS net_revenue_b,
    COALESCE(n.net_revenue_c, 0.0) AS net_revenue_c,
    COALESCE(n.rider_costs, 0.0) AS rider_costs,
    COALESCE(n.packaging_costs, 0.0) AS packaging_costs,
    COALESCE(n.variable_costs, 0.0) AS variable_costs,
    c.fixed_store_night_cost_inr AS fixed_store_cost,
    COALESCE(n.contribution_before_store_a, 0.0) AS contribution_before_store_a,
    (COALESCE(n.contribution_before_store_a, 0.0) - c.fixed_store_night_cost_inr) AS contribution_after_store_a,
    (COALESCE(n.contribution_before_store_b, 0.0) - c.fixed_store_night_cost_inr) AS contribution_after_store_b,
    (COALESCE(n.contribution_before_store_c, 0.0) - c.fixed_store_night_cost_inr) AS contribution_after_store_c,
    CASE WHEN COALESCE(n.delivered_orders, 0) > 0
         THEN (COALESCE(n.contribution_before_store_a, 0.0) - c.fixed_store_night_cost_inr) / n.delivered_orders
         ELSE NULL END AS cm_per_order_after_store_a,
    CASE WHEN COALESCE(n.net_revenue_a, 0.0) <> 0.0
         THEN ((COALESCE(n.contribution_before_store_a, 0.0) - c.fixed_store_night_cost_inr) / n.net_revenue_a) * 100.0
         ELSE NULL END AS cm_pct_net_rev_after_store_a,
    COALESCE(n.profitable_orders_after_store_a, 0) AS profitable_orders_after_store_a,
    ((COALESCE(n.contribution_before_store_a, 0.0) - c.fixed_store_night_cost_inr) > 0.0) AS is_profitable_after_store_a,
    ((COALESCE(n.contribution_before_store_b, 0.0) - c.fixed_store_night_cost_inr) > 0.0) AS is_profitable_after_store_b,
    ((COALESCE(n.contribution_before_store_c, 0.0) - c.fixed_store_night_cost_inr) > 0.0) AS is_profitable_after_store_c
FROM night_store_calendar c
LEFT JOIN night_agg n
    ON c.store_id = n.store_id
   AND c.night_date = n.night_date
ORDER BY c.night_date, c.store_id;
