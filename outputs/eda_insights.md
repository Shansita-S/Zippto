# Exploratory data analysis

## Demand and customer patterns

- The cleaned delivered-order population contains 316,981 orders from 2026-08-03 through 2026-11-22 IST.
- There are 4 normalized cities and 40,334 distinct customers with delivered orders.
- Night orders (00:00-04:00 IST) total 29,343; day orders total 287,638.
- Night AOV is INR 475.08; day AOV is INR 576.04.
- Of 8,968 customers with at least one night order, 85.7% placed at least two night orders.
- Delivered night orders before the 28 September launch date: 0; on/after launch: 29,343. Pre-launch 00:00-04:00 orders are included in historical behavior but do not imply the launched night-delivery service was operating.

## City and delivery quality

| city      | period   |   delivered_orders |         gmv |   customers |
|:----------|:---------|-------------------:|------------:|------------:|
| Bengaluru | Day      |              97065 | 55873550.04 |       13614 |
| Bengaluru | Night    |              10070 |  4806626.25 |        3089 |
| Gurugram  | Day      |              51533 | 29801155.29 |        7155 |
| Gurugram  | Night    |               5239 |  2469618.56 |        1583 |
| Hyderabad | Day      |              50983 | 29304310.17 |        7105 |
| Hyderabad | Night    |               5061 |  2420228.80 |        1560 |
| Mumbai    | Day      |              88057 | 50712036.44 |       11975 |
| Mumbai    | Night    |               8973 |  4243680.65 |        2736 |

| period   |   delivered_orders |   on_time_orders |   average_delivery_minutes |    aov |   refunded_gmv |          gmv |   on_time_pct |   refund_rate_pct |
|:---------|-------------------:|-----------------:|---------------------------:|-------:|---------------:|-------------:|--------------:|------------------:|
| Day      |             287638 |           191420 |                       9.12 | 576.04 |     3010443.59 | 165691051.94 |         66.55 |              1.82 |
| Night    |              29343 |            23566 |                      12.51 | 475.08 |      379948.91 |  13940154.26 |         80.31 |              2.73 |

## Weekly pattern

| week_start   |   Day |   Night |
|:-------------|------:|--------:|
| 2026-08-03   | 17931 |       0 |
| 2026-08-10   | 17841 |       0 |
| 2026-08-17   | 17889 |       0 |
| 2026-08-24   | 17993 |       0 |
| 2026-08-31   | 17958 |       0 |
| 2026-09-07   | 17813 |       0 |
| 2026-09-14   | 17698 |       0 |
| 2026-09-21   | 18132 |       0 |
| 2026-09-28   | 18008 |    3946 |
| 2026-10-05   | 18143 |    3766 |
| 2026-10-12   | 18177 |    3791 |
| 2026-10-19   | 18097 |    3560 |
| 2026-10-26   | 17884 |    3538 |
| 2026-11-02   | 18157 |    3637 |
| 2026-11-09   | 17981 |    3567 |
| 2026-11-16   | 17936 |    3538 |

## Interpretation

The day/night comparison is descriptive. Customers who place night orders may differ from other customers, and the observed weekly changes combine calendar effects, service launch, and changing cohorts. The randomized assignment analysis is used separately for causal estimates of free delivery.

See `eda_orders_by_week.csv`, `eda_orders_by_city.csv`, `eda_orders_by_hour.csv`, and the two chart images for the underlying aggregates.
