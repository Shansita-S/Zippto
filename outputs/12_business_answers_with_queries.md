# 12 business questions and answers

## Q1. How many delivered orders remain after cleaning across all 16 weeks?

**Answer:** 316,981 delivered orders

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
SELECT COUNT(*) AS delivered_orders
FROM cleaned_orders
```

## Q2. What is net GMV (GMV minus refunds) by city since launch, ranked highest to lowest?

**Answer:** Bengaluru: INR 32,121,169.32; Mumbai: INR 29,161,178.50; Gurugram: INR 17,015,338.94; Hyderabad: INR 16,814,771.92

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
SELECT city,
       SUM(gmv - refund_gmv) AS net_gmv_inr
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv_inr DESC
```

## Q3. What share of delivered orders since launch are night orders?

**Answer:** 16.89%

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
SELECT 100.0 * SUM(is_night) / NULLIF(COUNT(*), 0) AS night_order_share_pct
FROM cleaned_orders
WHERE since_launch = 1
```

## Q4. What is average GMV for night and day orders since launch?

**Answer:** Night: INR 475.08; Day: INR 575.30

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS average_order_value_inr
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC
```

## Q5. What is the on-time delivery percentage for night and day orders since launch?

**Answer:** Night: 80.31%; Day: 66.58%

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END)
       / NULLIF(COUNT(*), 0) AS on_time_pct
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC
```

## Q6. What is contribution margin per order for night and day since launch?

**Answer:** Night: INR -24.04/order; Day: INR 94.67/order

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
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
ORDER BY CASE period WHEN 'Night' THEN 0 ELSE 1 END
```

## Q7. Which city has the most negative night contribution margin per order?

**Answer:** Hyderabad: INR -54.35/night order

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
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
LIMIT 1
```

## Q8. Among customers with a night order since launch, what percentage placed at least two?

**Answer:** 85.72%

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
WITH customer_nights AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM cleaned_orders
    WHERE since_launch = 1
      AND is_night = 1
    GROUP BY customer_id
)
SELECT 100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END)
       / NULLIF(COUNT(*), 0) AS night_repeat_rate_pct
FROM customer_nights
```

## Q9. What is refunded GMV as a percentage of GMV for night and day orders?

**Answer:** Night: 2.73%; Day: 1.82%

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       100.0 * SUM(refund_gmv) / NULLIF(SUM(gmv), 0) AS refunded_gmv_pct
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC
```

## Q10. How many duplicate non-refund order rows were removed?

**Answer:** 3,579 duplicate non-refund order rows

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
SELECT rows_affected AS duplicate_order_rows_removed
FROM data_quality_audit
WHERE issue = 'Repeated non-refund order IDs'
```

## Q11. How many raw order rows were stamped in UTC?

**Answer:** 102,224 raw UTC-stamped rows

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
SELECT rows_affected AS raw_utc_timestamp_rows
FROM data_quality_audit
WHERE issue = 'UTC-stamped timestamps'
```

## Q12. How many night orders per assigned user did treatment and control place, and what is the lift?

**Answer:** free_delivery: 0.7467 orders/user (21,098 assigned); control: 0.6501 orders/user (20,902 assigned); treatment lift: 14.85%

**Validation:** Passed: SQL result matches an independent Python calculation.

```sql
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
ORDER BY CASE experiment_group WHEN 'free_delivery' THEN 0 ELSE 1 END
```
