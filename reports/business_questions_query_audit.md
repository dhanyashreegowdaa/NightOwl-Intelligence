# Business Questions SQL Query Audit (Phase 5)

| ID | SQL File | Data Source | Rows Returned | Columns | Status |
| --- | --- | --- | ---: | --- | --- |
| Q1 | `sql/business_questions/q01_total_delivered_orders.sql` | `orders_delivered_clean` | 1 | `total_delivered_orders, unique_delivered_order_ids, first_order_date_ist, last_order_date_ist` | **OK** |
| Q2 | `sql/business_questions/q02_net_gmv_by_city.sql` | `orders_reconciled` | 4 | `city_rank, city, delivered_orders, gross_gmv, refund_amount, net_gmv` | **OK** |
| Q3 | `sql/business_questions/q03_night_order_share.sql` | `orders_delivered_clean` | 1 | `night_orders, day_orders, total_post_launch_orders, night_order_share_pct, day_order_share_pct` | **OK** |
| Q4 | `sql/business_questions/q04_average_order_value.sql` | `orders_delivered_clean` | 2 | `day_night_band, delivered_orders, total_gross_gmv, order_weighted_aov_gmv` | **OK** |
| Q5 | `sql/business_questions/q05_on_time_delivery.sql` | `orders_delivered_clean` | 2 | `day_night_band, total_delivered_orders, missing_promised_minutes_orders, missing_delivered_minutes_orders, orders_with_valid_sla_pair, avg_promised_minutes, avg_delivered_minutes, on_time_orders, on_time_pct` | **OK** |
| Q6 | `sql/business_questions/q06_contribution_margin.sql` | `order_unit_economics, night_store_calendar, cost_sheet_params` | 2 | `day_night_band, delivered_orders, net_revenue_a, rider_costs, packaging_costs, allocated_store_costs, store_nights, cm_before_store_a, total_cm_after_store_a, cm_per_order_a, cm_per_order_b_22pct_refund, cm_per_order_c_100pct_refund` | **OK** |
| Q7 | `sql/business_questions/q07_worst_city.sql` | `city_profitability` | 4 | `loss_rank, city, delivered_orders, store_nights, allocated_store_costs, total_cm_after_store_a, cm_per_order_a, cm_per_order_b_22pct_refund, cm_per_order_c_100pct_refund` | **OK** |
| Q8 | `sql/business_questions/q08_night_repeat_rate.sql` | `orders_delivered_clean` | 1 | `night_customers_1plus, repeat_night_customers_2plus, one_time_night_customers, night_repeat_rate_pct` | **OK** |
| Q9 | `sql/business_questions/q09_refund_rate.sql` | `orders_reconciled` | 2 | `day_night_band, delivered_orders, refunded_orders, gross_gmv, refunded_gmv, refund_rate_gmv_pct` | **OK** |
| Q10 | `sql/business_questions/q10_duplicates_removed.sql` | `orders_excluded_audit, refund_transactions` | 1 | `exact_duplicate_rows_removed, semantic_duplicate_rows_removed, total_duplicate_order_rows_removed, unique_test_orders_excluded, unique_cancelled_orders_excluded, legitimate_refunds_preserved` | **OK** |
| Q11 | `sql/business_questions/q11_raw_utc_rows.sql` | `data/raw/orders.csv (direct read_csv)` | 1 | `total_raw_rows, raw_utc_timestamp_rows, raw_ist_naive_rows, raw_legacy_pos_rows, raw_app_rows, utc_non_legacy_pos_mismatch_rows, non_utc_legacy_pos_mismatch_rows, raw_utc_share_pct` | **OK** |
| Q12 | `sql/business_questions/q12_experiment_lift.sql` | `experiment_user_metrics` | 1 | `control_assigned_users, control_night_orders, control_night_orders_per_user, free_delivery_assigned_users, free_delivery_night_orders, free_delivery_night_orders_per_user, abs_diff_orders_per_user, relative_lift_pct` | **OK** |
