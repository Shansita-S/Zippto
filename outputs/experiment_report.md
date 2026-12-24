# Randomized experiment analysis

## Design and denominator

Free-delivery treatment was compared with control using the assigned customer as the unit of analysis. All 42,000 assigned customers are included, including customers with no delivered orders after launch. The treatment group has 21,098 users and control has 20,902.

## Randomization balance

Standardized mean differences (SMD) are reported rather than relying only on p-values. Values near zero indicate closer balance.

| feature              |   treatment_mean |   control_mean |   standardized_mean_difference |   p_value |
|:---------------------|-----------------:|---------------:|-------------------------------:|----------:|
| customer_tenure_days |       254        |     257        |                      -0.0255   |   0.00885 |
| pre_orders           |         3.41     |       3.41     |                      -0.00215  |   0.826   |
| pre_gmv              |         1.96e+03 |       1.97e+03 |                      -0.00607  |   0.534   |
| pre_night_orders     |         0        |       0        |                       0        |   1       |
| city=Bengaluru       |         0.173    |       0.17     |                       0.0086   |   0.478   |
| city=Gurugram        |         0.0888   |       0.0904   |                      -0.00575  |   0.185   |
| city=Hyderabad       |         0.0887   |       0.0888   |                      -0.000335 |   0.62    |
| city=Mumbai          |         0.152    |       0.149    |                       0.00886  |   0.431   |

## Intent-to-treat metrics

The primary outcome is night orders per assigned user. The free-delivery group recorded 0.7467 night orders per assigned user versus 0.6501 in control, a relative lift of 14.85%.

| experiment_group   |   assigned_users |   night_order_conversion_rate |   night_orders_per_assigned_user |   total_orders_per_assigned_user |   day_orders_per_assigned_user |   average_order_value_inr |   gmv_per_assigned_user_inr |   net_gmv_per_assigned_user_inr |   net_revenue_per_assigned_user_inr |   contribution_margin_per_assigned_user_inr |   night_repeat_rate_among_night_customers |
|:-------------------|-----------------:|------------------------------:|---------------------------------:|---------------------------------:|-------------------------------:|--------------------------:|----------------------------:|--------------------------------:|------------------------------------:|--------------------------------------------:|------------------------------------------:|
| free_delivery      |            21098 |                        0.2153 |                           0.7467 |                           4.2006 |                         3.4539 |                  558.5882 |                   2346.4252 |                       2300.7530 |                            547.2761 |                                    301.4869 |                                    0.8811 |
| control            |            20902 |                        0.2118 |                           0.6501 |                           4.0714 |                         3.4213 |                  558.1477 |                   2272.4585 |                       2228.0726 |                            547.3792 |                                    315.9107 |                                    0.8326 |

## Treatment-effect intervals

Binary night conversion uses a two-proportion z-test. Continuous outcomes use customer-level Welch tests and customer bootstrap confidence intervals; repeat orders are not treated as independent randomization units.

| metric                                    |   treatment_mean |   control_mean |   absolute_difference |   relative_lift_pct |   ci_95_lower |   ci_95_upper |   p_value | test                                                        |
|:------------------------------------------|-----------------:|---------------:|----------------------:|--------------------:|--------------:|--------------:|----------:|:------------------------------------------------------------|
| night_order_conversion_rate               |           0.2153 |         0.2118 |              0.003531 |             1.668   |     -0.004307 |       0.01137 | 0.3773    | two-proportion z-test; assigned users are the analysis unit |
| night_orders_per_assigned_user            |           0.7467 |         0.6501 |              0.09658  |            14.85    |      0.0682   |       0.1261  | 1.661e-10 | Welch t-test and 1000-replicate customer-level bootstrap CI |
| total_orders_per_assigned_user            |           4.201  |         4.071  |              0.1292   |             3.173   |      0.06977  |       0.1932  | 0.0001155 | Welch t-test and 1000-replicate customer-level bootstrap CI |
| day_orders_per_assigned_user              |           3.454  |         3.421  |              0.03263  |             0.9537  |     -0.02665  |       0.09332 | 0.2752    | Welch t-test and 1000-replicate customer-level bootstrap CI |
| gmv_per_assigned_user_inr                 |        2346      |      2272      |             73.97     |             3.255   |     36.37     |     114.8     | 0.0001353 | Welch t-test and 1000-replicate customer-level bootstrap CI |
| net_revenue_per_assigned_user_inr         |         547.3    |       547.4    |             -0.1031   |            -0.01884 |     -9.214    |       9.032   | 0.982     | Welch t-test and 1000-replicate customer-level bootstrap CI |
| contribution_margin_per_assigned_user_inr |         301.5    |       315.9    |            -14.42     |            -4.566   |    -20.13     |      -8.895   | 3.865e-06 | Welch t-test and 1000-replicate customer-level bootstrap CI |

## Novelty and interpretation

Weekly rates use the full assigned-user denominator for each group. Treat weekly patterns as descriptive, not as proof of a novelty effect: only eight post-launch weeks are present, so calendar trends and cohort changes cannot be separated with confidence.

The assignment table supports an intent-to-treat comparison. Cost and GMV outcomes are analyzed at customer level; order rows are not treated as independent randomized units.

Night store costs that occur on zero-order nights are shared fixed costs, allocated evenly across all assigned users for group-level contribution reporting (INR 0.00 per assigned user). This avoids incorrectly attributing the entire company-level fixed-cost pool to orderers only.

At the beginning of the observed period (2026-09-28), the night-order/user lift was 36.57%; in the final observed week (2026-11-16), it was -0.03%. This attenuation is consistent with a waning observed effect but does not isolate novelty from calendar and cohort changes.
