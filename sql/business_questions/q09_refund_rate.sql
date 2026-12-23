-- Q9: Refund rate (refunded GMV as % of gross GMV) for night and day orders since launch.
-- Uses orders_reconciled (1 row per delivered order, refunds pre-aggregated by parent_order_id).
SELECT
    day_night_band,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN has_refund THEN 1 ELSE 0 END) AS refunded_orders,
    SUM(gross_gmv) AS gross_gmv,
    SUM(refund_amount) AS refunded_gmv,
    (SUM(refund_amount) * 100.0) / NULLIF(SUM(gross_gmv), 0) AS refund_rate_gmv_pct
FROM orders_reconciled
WHERE is_post_launch
GROUP BY day_night_band
ORDER BY CASE day_night_band WHEN 'night' THEN 1 ELSE 2 END;
