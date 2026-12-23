-- Phase 3: Break-Even Analysis (DuckDB SQL)
-- Computes weighted metrics across OVERALL_NIGHT, each CITY, and each night-enabled STORE.
-- Never averages unweighted store-level averages.
-- Zero or negative unit contribution before fixed costs is explicitly flagged UNATTAINABLE.

CREATE OR REPLACE TABLE break_even_analysis AS
WITH params AS (
    SELECT gross_margin_on_goods AS margin_rate
    FROM cost_sheet_params
    LIMIT 1
),
rolled AS (
    SELECT
        'OVERALL' AS level_type,
        'ALL_NIGHT_ENABLED' AS entity_id,
        'ALL' AS city,
        COUNT(*) AS store_nights,
        SUM(delivered_orders) AS total_night_orders,
        SUM(gross_gmv) AS total_gross_gmv,
        SUM(discounts) AS total_discounts,
        SUM(delivery_fees) AS total_delivery_fees,
        SUM(net_revenue_a) AS total_net_revenue_a,
        SUM(variable_costs) AS total_variable_costs,
        SUM(fixed_store_cost) AS total_fixed_store_cost,
        SUM(contribution_before_store_a) AS total_cm_before_store_a,
        SUM(contribution_after_store_a) AS total_cm_after_store_a
    FROM store_night_profitability
    UNION ALL
    SELECT
        'CITY' AS level_type,
        city AS entity_id,
        city,
        COUNT(*) AS store_nights,
        SUM(delivered_orders),
        SUM(gross_gmv),
        SUM(discounts),
        SUM(delivery_fees),
        SUM(net_revenue_a),
        SUM(variable_costs),
        SUM(fixed_store_cost),
        SUM(contribution_before_store_a),
        SUM(contribution_after_store_a)
    FROM store_night_profitability
    GROUP BY city
    UNION ALL
    SELECT
        'STORE' AS level_type,
        store_id AS entity_id,
        city,
        COUNT(*) AS store_nights,
        SUM(delivered_orders),
        SUM(gross_gmv),
        SUM(discounts),
        SUM(delivery_fees),
        SUM(net_revenue_a),
        SUM(variable_costs),
        SUM(fixed_store_cost),
        SUM(contribution_before_store_a),
        SUM(contribution_after_store_a)
    FROM store_night_profitability
    GROUP BY store_id, city
),
unit_metrics AS (
    SELECT
        r.*,
        (r.total_night_orders * 1.0 / NULLIF(r.store_nights, 0)) AS avg_orders_per_store_night,
        (r.total_fixed_store_cost / NULLIF(r.store_nights, 0)) AS fixed_cost_per_store_night,
        (r.total_gross_gmv / NULLIF(r.total_night_orders, 0)) AS avg_basket_value_gross_gmv,
        (r.total_discounts / NULLIF(r.total_night_orders, 0)) AS avg_discount_per_order,
        (r.total_delivery_fees / NULLIF(r.total_night_orders, 0)) AS avg_delivery_fee_per_order,
        (r.total_net_revenue_a / NULLIF(r.total_night_orders, 0)) AS avg_revenue_per_order_a,
        (r.total_variable_costs / NULLIF(r.total_night_orders, 0)) AS avg_variable_cost_per_order,
        (r.total_cm_before_store_a / NULLIF(r.total_night_orders, 0)) AS avg_cm_before_store_per_order_a,
        (r.total_cm_after_store_a / NULLIF(r.total_night_orders, 0)) AS avg_cm_after_store_per_order_a,
        p.margin_rate
    FROM rolled r
    CROSS JOIN params p
)
SELECT
    level_type,
    entity_id,
    city,
    store_nights,
    total_night_orders,
    avg_orders_per_store_night,
    fixed_cost_per_store_night,
    avg_basket_value_gross_gmv,
    avg_discount_per_order,
    avg_delivery_fee_per_order,
    avg_revenue_per_order_a,
    avg_variable_cost_per_order,
    avg_cm_before_store_per_order_a,
    avg_cm_after_store_per_order_a,
    CASE
        WHEN avg_cm_before_store_per_order_a > 0.0
        THEN fixed_cost_per_store_night / avg_cm_before_store_per_order_a
        ELSE NULL
    END AS break_even_orders_continuous,
    CASE
        WHEN avg_cm_before_store_per_order_a > 0.0 AND avg_orders_per_store_night > 0.0
        THEN ((fixed_cost_per_store_night / avg_cm_before_store_per_order_a) - avg_orders_per_store_night) * 100.0 / avg_orders_per_store_night
        ELSE NULL
    END AS pct_volume_increase_continuous,
    CASE
        WHEN avg_cm_before_store_per_order_a > 0.0
        THEN CAST(CEIL(fixed_cost_per_store_night / avg_cm_before_store_per_order_a) AS BIGINT)
        ELSE NULL
    END AS break_even_orders_per_store_night,
    CASE
        WHEN avg_cm_before_store_per_order_a > 0.0 AND avg_orders_per_store_night > 0.0
        THEN (CEIL(fixed_cost_per_store_night / avg_cm_before_store_per_order_a) - avg_orders_per_store_night) * 100.0 / avg_orders_per_store_night
        ELSE NULL
    END AS pct_volume_increase_rounded,
    CASE
        WHEN avg_cm_before_store_per_order_a > 0.0 THEN 'ATTAINABLE'
        ELSE 'UNATTAINABLE_NON_POSITIVE_CONTRIBUTION'
    END AS break_even_status,
    CASE
        WHEN avg_cm_before_store_per_order_a > 0.0
        THEN avg_orders_per_store_night - CEIL(fixed_cost_per_store_night / avg_cm_before_store_per_order_a)
        ELSE NULL
    END AS gap_orders_vs_break_even,
    CASE
        WHEN total_night_orders > 0
        THEN ((fixed_cost_per_store_night / avg_orders_per_store_night) + avg_variable_cost_per_order - avg_delivery_fee_per_order) / margin_rate + avg_discount_per_order
        ELSE NULL
    END AS break_even_avg_basket_value_inr,
    CASE
        WHEN total_night_orders > 0
        THEN avg_basket_value_gross_gmv - (
            ((fixed_cost_per_store_night / avg_orders_per_store_night) + avg_variable_cost_per_order - avg_delivery_fee_per_order) / margin_rate + avg_discount_per_order
        )
        ELSE NULL
    END AS gap_basket_value_inr
FROM unit_metrics
ORDER BY
    CASE level_type WHEN 'OVERALL' THEN 1 WHEN 'CITY' THEN 2 ELSE 3 END,
    city,
    entity_id;
