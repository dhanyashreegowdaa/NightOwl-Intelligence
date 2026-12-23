-- Q12: Experiment — night delivered orders per assigned user (free_delivery vs control) and % lift.
-- Uses full Intent-to-Treat denominator (all 42,000 assigned users, including zero-order users).
WITH grp AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(post_night_orders) AS night_delivered_orders,
        (SUM(post_night_orders) * 1.0) / NULLIF(COUNT(*), 0) AS night_orders_per_assigned_user
    FROM experiment_user_metrics
    GROUP BY experiment_group
),
pivoted AS (
    SELECT
        MAX(CASE WHEN experiment_group = 'control' THEN assigned_users END) AS control_assigned_users,
        MAX(CASE WHEN experiment_group = 'control' THEN night_delivered_orders END) AS control_night_orders,
        MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_assigned_user END) AS control_rate,
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN assigned_users END) AS free_delivery_assigned_users,
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_delivered_orders END) AS free_delivery_night_orders,
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_assigned_user END) AS free_delivery_rate
    FROM grp
)
SELECT
    control_assigned_users,
    control_night_orders,
    control_rate AS control_night_orders_per_user,
    free_delivery_assigned_users,
    free_delivery_night_orders,
    free_delivery_rate AS free_delivery_night_orders_per_user,
    (free_delivery_rate - control_rate) AS abs_diff_orders_per_user,
    CASE
        WHEN control_rate > 0 THEN ((free_delivery_rate - control_rate) * 100.0) / control_rate
        ELSE NULL
    END AS relative_lift_pct
FROM pivoted;
