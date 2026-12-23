-- Q5: What is the on-time % (delivered within promised minutes) for night and day orders since launch?
-- On-time defined as delivered_minutes <= promised_minutes.
-- Checks missing promised_minutes and delivered_minutes separately; excludes missing pairs from denominator.
SELECT
    day_night_band,
    COUNT(*) AS total_delivered_orders,
    SUM(CASE WHEN promised_minutes IS NULL THEN 1 ELSE 0 END) AS missing_promised_minutes_orders,
    SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END) AS missing_delivered_minutes_orders,
    SUM(CASE WHEN delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL THEN 1 ELSE 0 END) AS orders_with_valid_sla_pair,
    AVG(promised_minutes) AS avg_promised_minutes,
    AVG(delivered_minutes) AS avg_delivered_minutes,
    SUM(CASE WHEN delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL AND delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    (
        SUM(CASE WHEN delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL AND delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) * 100.0
    ) / NULLIF(SUM(CASE WHEN delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL THEN 1 ELSE 0 END), 0) AS on_time_pct
FROM orders_delivered_clean
WHERE is_post_launch
GROUP BY day_night_band
ORDER BY CASE day_night_band WHEN 'night' THEN 1 ELSE 2 END;
