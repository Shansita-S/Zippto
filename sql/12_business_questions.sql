-- All queries use cleaned delivered orders and IST-derived `is_night`.
-- Since-launch filter: 2026-09-28 00:00 IST; store-night fixed costs include zero-order nights.

-- Q1: How many delivered orders remain after cleaning across all 16 weeks?
SELECT COUNT(*) AS delivered_orders
FROM cleaned_orders;

-- Q2: Net GMV (GMV minus linked refunds) by city since launch, highest first.
SELECT city,
       SUM(gmv - refund_gmv) AS net_gmv_inr
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv_inr DESC;

-- Q3: What share of delivered orders since launch occurred from 00:00 to 04:00 IST?
SELECT 100.0 * SUM(is_night) / NULLIF(COUNT(*), 0) AS night_order_share_pct
FROM cleaned_orders
WHERE since_launch = 1;

-- Q4: Average GMV per night and day order since launch.
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS average_order_value_inr
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q5: On-time share by night/day; delivered within promised minutes.
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END)
       / NULLIF(COUNT(*), 0) AS on_time_pct
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q6: CM/order by period. Zero-order fixed costs remain in the night numerator.
WITH period_order_cm AS (
    SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
           COUNT(*) AS orders,
           SUM(contribution_margin) AS allocated_order_cm,
           SUM(allocated_store_night_cost) AS allocated_store_cost
    FROM cleaned_orders
    WHERE since_launch = 1
    GROUP BY is_night
),
zero_order_cost AS (
    SELECT COALESCE(SUM(unallocated_zero_order_cost), 0) AS amount
    FROM store_night_costs
    WHERE night_date >= '2026-09-28'
      AND night_orders = 0
)
SELECT period,
       orders,
       (allocated_order_cm - CASE WHEN period = 'Night' THEN (SELECT amount FROM zero_order_cost) ELSE 0 END)
       / NULLIF(orders, 0) AS contribution_margin_per_order_inr,
       allocated_store_cost + CASE WHEN period = 'Night' THEN (SELECT amount FROM zero_order_cost) ELSE 0 END
       AS store_night_cost_inr
FROM period_order_cm
ORDER BY CASE period WHEN 'Night' THEN 0 ELSE 1 END;

-- Q7: City with the most negative night CM per night order, including empty store-nights.
WITH city_night AS (
    SELECT city,
           COUNT(*) AS night_orders,
           SUM(contribution_margin) AS order_cm
    FROM cleaned_orders
    WHERE since_launch = 1
      AND is_night = 1
    GROUP BY city
),
city_empty_cost AS (
    SELECT city, SUM(unallocated_zero_order_cost) AS cost
    FROM store_night_costs
    WHERE night_date >= '2026-09-28'
      AND night_orders = 0
    GROUP BY city
)
SELECT c.city,
       c.night_orders,
       (c.order_cm - COALESCE(z.cost, 0)) / NULLIF(c.night_orders, 0)
       AS night_contribution_margin_per_order_inr
FROM city_night c
LEFT JOIN city_empty_cost z ON z.city = c.city
ORDER BY night_contribution_margin_per_order_inr ASC
LIMIT 1;

-- Q8: Of customers with at least one post-launch night order, what share placed at least two?
WITH customer_nights AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM cleaned_orders
    WHERE since_launch = 1
      AND is_night = 1
    GROUP BY customer_id
)
SELECT 100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END)
       / NULLIF(COUNT(*), 0) AS night_repeat_rate_pct
FROM customer_nights;

-- Q9: Refunded GMV as a share of GMV for night and day orders since launch.
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       100.0 * SUM(refund_gmv) / NULLIF(SUM(gmv), 0) AS refunded_gmv_pct
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q10: Number of repeated non-refund order-ID rows removed by cleaning.
SELECT rows_affected AS duplicate_order_rows_removed
FROM data_quality_audit
WHERE issue = 'Repeated non-refund order IDs';

-- Q11: Number of raw order rows stamped in UTC (legacy_pos timestamps ending in Z).
SELECT rows_affected AS raw_utc_timestamp_rows
FROM data_quality_audit
WHERE issue = 'UTC-stamped timestamps';

-- Q12: Night orders per assigned user and relative lift; all assigned users are in the denominator.
WITH user_orders AS (
    SELECT a.experiment_group,
           a.customer_id,
           COUNT(CASE WHEN o.since_launch = 1 AND o.is_night = 1 THEN 1 END) AS night_orders
    FROM assignments a
    LEFT JOIN cleaned_orders o ON o.customer_id = a.customer_id
    GROUP BY a.experiment_group, a.customer_id
),
group_rates AS (
    SELECT experiment_group,
           COUNT(*) AS assigned_users,
           SUM(night_orders) AS night_orders,
           1.0 * SUM(night_orders) / NULLIF(COUNT(*), 0) AS night_orders_per_assigned_user
    FROM user_orders
    GROUP BY experiment_group
)
SELECT experiment_group,
       assigned_users,
       night_orders,
       night_orders_per_assigned_user,
       100.0 * (
           MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_assigned_user END)
           OVER ()
           - MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_assigned_user END)
           OVER ()
       ) / NULLIF(
           MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_assigned_user END)
           OVER (), 0
       ) AS treatment_lift_pct
FROM group_rates
ORDER BY CASE experiment_group WHEN 'free_delivery' THEN 0 ELSE 1 END;
