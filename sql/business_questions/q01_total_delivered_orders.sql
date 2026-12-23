-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT
    COUNT(*) AS total_delivered_orders,
    COUNT(DISTINCT order_id) AS unique_delivered_order_ids,
    MIN(order_date) AS first_order_date_ist,
    MAX(order_date) AS last_order_date_ist
FROM orders_delivered_clean
WHERE status = 'DELIVERED';
