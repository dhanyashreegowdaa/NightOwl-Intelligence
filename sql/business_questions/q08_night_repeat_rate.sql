-- Q8: Night repeat rate — of customers with >= 1 night order since launch, what % placed >= 2?
WITH per_customer AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders_delivered_clean
    WHERE is_post_launch
      AND is_night
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers_1plus,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers_2plus,
    SUM(CASE WHEN night_orders = 1 THEN 1 ELSE 0 END) AS one_time_night_customers,
    (SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) * 100.0) / NULLIF(COUNT(*), 0) AS night_repeat_rate_pct
FROM per_customer;
