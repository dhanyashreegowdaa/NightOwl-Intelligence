-- Phase 4: SQL-Backed ITT Summary Tables (Overall & City)
-- Always uses full assigned-customer denominator per group (including zero-order users).

CREATE OR REPLACE TABLE experiment_itt_summary AS
SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    SUM(CASE WHEN is_zero_delivered_full THEN 1 ELSE 0 END) AS zero_delivered_full,
    SUM(CASE WHEN is_zero_delivered_post_launch THEN 1 ELSE 0 END) AS zero_delivered_post_launch,
    SUM(CASE WHEN is_zero_delivered_post_launch_night THEN 1 ELSE 0 END) AS zero_delivered_post_launch_night,
    SUM(night_converted) AS night_converted_users,
    AVG(night_converted * 1.0) AS night_conversion_rate,
    SUM(post_night_orders) AS total_night_orders,
    AVG(post_night_orders * 1.0) AS night_orders_per_user,
    SUM(post_day_orders) AS total_day_orders,
    AVG(post_day_orders * 1.0) AS day_orders_per_user,
    SUM(post_total_orders) AS total_post_orders,
    AVG(post_total_orders * 1.0) AS post_orders_per_user,
    SUM(post_night_gmv) AS total_night_gmv,
    AVG(post_night_gmv) AS night_gmv_per_user,
    SUM(post_night_net_gmv) AS total_night_net_gmv,
    AVG(post_night_net_gmv) AS night_net_gmv_per_user,
    SUM(post_night_delivery_fees) AS total_night_delivery_fees,
    AVG(post_night_delivery_fees) AS night_delivery_fees_per_user,
    SUM(post_night_refund_amount) AS total_night_refunds,
    AVG(post_night_refund_amount) AS night_refunds_per_user,
    SUM(post_night_net_revenue_a) AS total_night_net_revenue_a,
    AVG(post_night_net_revenue_a) AS night_net_revenue_a_per_user,
    SUM(post_night_cm_before_store_a) AS total_night_cm_before_store_a,
    AVG(post_night_cm_before_store_a) AS night_cm_before_store_a_per_user,
    SUM(post_night_cm_after_store_a) AS total_night_cm_after_store_a,
    AVG(post_night_cm_after_store_a) AS night_cm_after_store_a_per_user,
    AVG(post_total_cm_before_store_a) AS post_total_cm_before_store_a_per_user,
    AVG(post_total_cm_after_store_a) AS post_total_cm_after_store_a_per_user,
    SUM(CASE WHEN is_night_fee_compliant IS FALSE THEN 1 ELSE 0 END) AS non_compliant_night_users
FROM experiment_user_metrics
GROUP BY experiment_group
ORDER BY experiment_group;


CREATE OR REPLACE TABLE experiment_city_summary AS
SELECT
    city,
    experiment_group,
    COUNT(*) AS assigned_users,
    SUM(CASE WHEN is_zero_delivered_post_launch_night THEN 1 ELSE 0 END) AS zero_night_users,
    SUM(night_converted) AS night_converted_users,
    AVG(night_converted * 1.0) AS night_conversion_rate,
    SUM(post_night_orders) AS total_night_orders,
    AVG(post_night_orders * 1.0) AS night_orders_per_user,
    AVG(post_night_gmv) AS night_gmv_per_user,
    AVG(post_night_delivery_fees) AS night_delivery_fees_per_user,
    AVG(post_night_cm_before_store_a) AS night_cm_before_store_a_per_user,
    AVG(post_night_cm_after_store_a) AS night_cm_after_store_a_per_user,
    AVG(post_day_orders * 1.0) AS day_orders_per_user,
    AVG(post_total_orders * 1.0) AS post_total_orders_per_user
FROM experiment_user_metrics
GROUP BY city, experiment_group
ORDER BY city, experiment_group;
