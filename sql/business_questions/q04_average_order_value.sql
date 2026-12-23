-- Q4: What is the average order value (GMV) of night orders and of day orders since launch?
-- Strictly order-weighted: SUM(gross_gmv) / COUNT(delivered orders).
SELECT
    day_night_band,
    COUNT(*) AS delivered_orders,
    SUM(gross_gmv) AS total_gross_gmv,
    SUM(gross_gmv) / NULLIF(COUNT(*), 0) AS order_weighted_aov_gmv
FROM orders_delivered_clean
WHERE is_post_launch
GROUP BY day_night_band
ORDER BY CASE day_night_band WHEN 'night' THEN 1 ELSE 2 END;
