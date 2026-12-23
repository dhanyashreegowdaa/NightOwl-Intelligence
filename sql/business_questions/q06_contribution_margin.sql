-- Q6: Contribution margin per order for night and day orders since launch.
-- Primary: official cost_sheet.json formula (Scenario A, before refund adjustment).
-- Fixed night store costs come directly from night_store_calendar (896 store-nights, incl. zero-order nights).
WITH params AS (
    SELECT gross_margin_on_goods AS margin_rate
    FROM cost_sheet_params
    LIMIT 1
),
fixed_night AS (
    SELECT
        COUNT(*) AS store_nights,
        SUM(fixed_store_night_cost_inr) AS total_fixed_store_cost
    FROM night_store_calendar
),
agg AS (
    SELECT
        day_night_band,
        COUNT(*) AS delivered_orders,
        SUM(net_revenue_scenario_a) AS net_revenue_a,
        SUM(rider_cost) AS rider_costs,
        SUM(packaging_cost) AS packaging_costs,
        SUM(refund_amount) AS refund_amount,
        SUM(contribution_before_store_a) AS cm_before_store_a
    FROM order_unit_economics
    WHERE is_post_launch
    GROUP BY day_night_band
)
SELECT
    a.day_night_band,
    a.delivered_orders,
    a.net_revenue_a,
    a.rider_costs,
    a.packaging_costs,
    CASE WHEN a.day_night_band = 'night' THEN f.total_fixed_store_cost ELSE 0.0 END AS allocated_store_costs,
    CASE WHEN a.day_night_band = 'night' THEN f.store_nights ELSE 0 END AS store_nights,
    a.cm_before_store_a,
    (a.cm_before_store_a - CASE WHEN a.day_night_band = 'night' THEN f.total_fixed_store_cost ELSE 0.0 END) AS total_cm_after_store_a,
    (a.cm_before_store_a - CASE WHEN a.day_night_band = 'night' THEN f.total_fixed_store_cost ELSE 0.0 END) / NULLIF(a.delivered_orders, 0) AS cm_per_order_a,
    ((a.cm_before_store_a - p.margin_rate * a.refund_amount) - CASE WHEN a.day_night_band = 'night' THEN f.total_fixed_store_cost ELSE 0.0 END) / NULLIF(a.delivered_orders, 0) AS cm_per_order_b_22pct_refund,
    ((a.cm_before_store_a - a.refund_amount) - CASE WHEN a.day_night_band = 'night' THEN f.total_fixed_store_cost ELSE 0.0 END) / NULLIF(a.delivered_orders, 0) AS cm_per_order_c_100pct_refund
FROM agg a
CROSS JOIN fixed_night f
CROSS JOIN params p
ORDER BY CASE a.day_night_band WHEN 'night' THEN 1 ELSE 2 END;
