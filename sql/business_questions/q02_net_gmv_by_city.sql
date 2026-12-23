-- Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
WITH city_totals AS (
    SELECT
        city,
        COUNT(*) AS delivered_orders,
        SUM(gross_gmv) AS gross_gmv,
        SUM(refund_amount) AS refund_amount,
        SUM(gross_gmv - refund_amount) AS net_gmv
    FROM orders_reconciled
    WHERE is_post_launch
    GROUP BY city
)
SELECT
    ROW_NUMBER() OVER (ORDER BY net_gmv DESC) AS city_rank,
    city,
    delivered_orders,
    gross_gmv,
    refund_amount,
    net_gmv
FROM city_totals
ORDER BY city_rank;
