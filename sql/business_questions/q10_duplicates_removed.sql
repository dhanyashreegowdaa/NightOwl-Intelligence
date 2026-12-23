-- Q10: How many duplicate order rows did you remove?
-- Distinguishes exact raw duplicates, semantic city/tz duplicates, total duplicate order_ids,
-- test orders, and cancelled orders from the audited Phase 2 exclusion table.
WITH breakdown AS (
    SELECT
        SUM(CASE WHEN exclusion_reason = 'exact_duplicate_all_15_columns' THEN 1 ELSE 0 END) AS exact_duplicate_rows_removed,
        SUM(CASE WHEN exclusion_reason = 'semantic_duplicate_city_or_tz_variant' THEN 1 ELSE 0 END) AS semantic_duplicate_rows_removed,
        SUM(CASE WHEN exclusion_reason IN ('exact_duplicate_all_15_columns', 'semantic_duplicate_city_or_tz_variant') THEN 1 ELSE 0 END) AS total_duplicate_order_rows_removed,
        SUM(CASE WHEN exclusion_reason = 'is_test_true_qa_order' THEN 1 ELSE 0 END) AS unique_test_orders_excluded,
        SUM(CASE WHEN exclusion_reason = 'status_cancelled_excluded_from_delivered_kpis' THEN 1 ELSE 0 END) AS unique_cancelled_orders_excluded
    FROM orders_excluded_audit
)
SELECT
    exact_duplicate_rows_removed,
    semantic_duplicate_rows_removed,
    total_duplicate_order_rows_removed,
    unique_test_orders_excluded,
    unique_cancelled_orders_excluded,
    (SELECT COUNT(*) FROM refund_transactions) AS legitimate_refunds_preserved
FROM breakdown;
