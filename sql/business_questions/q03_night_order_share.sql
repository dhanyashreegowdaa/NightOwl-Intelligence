-- Q3: What share of orders since launch are night orders (%)?
WITH counts AS (
    SELECT
        COUNT(*) AS total_post_launch_orders,
        SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
        SUM(CASE WHEN NOT is_night THEN 1 ELSE 0 END) AS day_orders
    FROM orders_delivered_clean
    WHERE is_post_launch
)
SELECT
    night_orders,
    day_orders,
    total_post_launch_orders,
    (night_orders * 100.0) / NULLIF(total_post_launch_orders, 0) AS night_order_share_pct,
    (day_orders * 100.0) / NULLIF(total_post_launch_orders, 0) AS day_order_share_pct
FROM counts;
