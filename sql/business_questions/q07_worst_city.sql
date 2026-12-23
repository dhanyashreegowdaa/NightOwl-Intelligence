-- Q7: Which city has the most negative contribution margin per night order?
-- Ordered ascending by Scenario A cm_per_order_after_store_a (rank 1 = most negative).
SELECT
    ROW_NUMBER() OVER (ORDER BY cm_per_order_after_store_a ASC) AS loss_rank,
    city,
    delivered_orders,
    store_nights,
    allocated_store_costs,
    total_cm_after_store_a,
    cm_per_order_after_store_a AS cm_per_order_a,
    cm_per_order_after_store_b AS cm_per_order_b_22pct_refund,
    cm_per_order_after_store_c AS cm_per_order_c_100pct_refund
FROM city_profitability
WHERE day_night_band = 'night'
ORDER BY loss_rank;
