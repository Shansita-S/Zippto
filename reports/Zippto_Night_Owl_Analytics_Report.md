# Zippto Night Owl Analytics Report

## 1. Executive summary

**Recommendation: Discontinue.** Every observed city has negative fully allocated night contribution. Free delivery increases night-order frequency, but its incremental contribution margin per assigned user is negative.

After launch, night deliveries had 29,343 orders, GMV of INR 13,940,154.26, source-defined net revenue of INR 3,252,992.81, and contribution margin of INR -705,342.19 (INR -24.04 per night order). The full store-night cost calendar includes INR 2,060,800.00, including INR 0.00 on nights with no order.

The randomized free-delivery group generated 0.7467 night orders per assigned user versus 0.6501 in control, a 14.85% lift. The customer-level 95% CI for the difference was [0.0682, 0.1261] night orders per assigned user (p=1.661e-10). However, the treatment contribution-margin effect was INR -14.42 per assigned user (95% CI [-20.13, -8.90]).

Worst night city by CM/order: **Hyderabad** at INR -54.35. Cities with positive night CM/order: none.

## 2. Business context, objective, and dataset

Zippto launched midnight-to-4 AM delivery on 28 September 2026. The evaluation covers four cities, 16 weeks of order history, customer/store/rider dimensions, assignment of 42,000 users, and operating/rider cost sheets. The raw archive is downloaded by `python -m src.download_data` and remains unchanged in the ignored `data/raw/` directory.

The analysis distinguishes GMV, net GMV (GMV less refunds), source-defined net revenue, and contribution margin. Night means order creation from 00:00 inclusive to 04:00 exclusive Asia/Kolkata.

## 3. Data model and quality

- Raw order rows: 340,249; cleaned delivered orders: 316,981.
- Repeated non-refund order-ID rows removed: 3,579; duplicate refund transaction rows removed after city normalization: 73.
- Test rows excluded after order-key deduplication: 900; invalid delivered records excluded: 0.
- Raw UTC-stamped records: 102,224. Source `legacy_pos` stamps timestamps with `Z`; source `app` timestamps are naive and the dataset README specifies IST.
- City aliases were trimmed/canonicalized; order-city values agree with store city after normalization.
- Refund rows are negative and carry an `-R` suffix. The suffix is removed to link the refund transaction to its delivered parent; refund amounts are aggregated once per parent.
- Discount-greater-than-GMV records retained and flagged: 0; values were not silently capped.

| issue                                                      |   rows_before |   rows_affected | fix_applied                                                                                                                                                |   rows_after |
|:-----------------------------------------------------------|--------------:|----------------:|:-----------------------------------------------------------------------------------------------------------------------------------------------------------|-------------:|
| Raw order rows                                             |        340249 |               0 | Source file retained unchanged.                                                                                                                            |       340249 |
| UTC-stamped timestamps                                     |        340249 |          102224 | legacy_pos values ending in Z were parsed as UTC and converted to Asia/Kolkata; app naive values were interpreted as IST.                                  |       340249 |
| City spelling variants                                     |        340249 |          102359 | Trimmed whitespace and mapped known aliases to Bengaluru, Mumbai, Gurugram, or Hyderabad.                                                                  |       340249 |
| Refund transaction rows                                    |        340249 |           10128 | Separated negative REFUNDED rows from order records; removed exact duplicate refund transactions only; linked the -R refund ID suffix to its parent order. |       330121 |
| Duplicate refund transaction rows after city normalization |         10128 |              73 | Removed repeated source rows after canonicalizing city aliases; distinct refund amounts/events were retained.                                              |        10055 |
| Repeated non-refund order IDs                              |        330121 |            3579 | Kept one source record per order_id after canonicalizing timestamps/cities; preferred app then earliest source row.                                        |       326542 |
| Test orders                                                |        326542 |             900 | Excluded is_test=true records before business KPI calculations.                                                                                            |       325642 |
| Non-delivered statuses                                     |        325642 |            8661 | Only DELIVERED records are included in business KPIs.                                                                                                      |       316981 |
| Invalid required delivered-order fields                    |        316981 |               0 | Excluded rows missing order ID/IST timestamp or with invalid GMV/promised minutes.                                                                         |       316981 |
| Discount exceeds GMV                                       |        316981 |               0 | Retained and flagged; source values are not silently capped or rewritten.                                                                                  |       316981 |
| Unmatched dimension keys                                   |        316981 |               0 | Retained for audit; unmatched customer=0, store=0, rider=0.                                                                                                |       316981 |
| Refunds without retained delivered parent                  |         10055 |               0 | Retained in the refund ledger and excluded from delivered-order refund aggregates.                                                                         |        10055 |

See `outputs/data_dictionary.csv`, `outputs/data_profiling_report.md`, `outputs/schema_relationships.md`, and `outputs/data_quality_audit.csv`.

## 4. Cleaning methodology

Timestamps from the app are localized as IST; UTC-suffixed legacy POS values are parsed as UTC and converted to Asia/Kolkata. We deduplicate non-refund transactions by `order_id` after verifying repeated rows resolve to the same normalized city and timestamp, preferring the app source where both source systems exist. We retain the source’s test-order flag, include only delivered non-test orders in business KPIs, and keep negative refund transactions in a separate ledger.

All cleanup steps are reproducible in `src/cleaning.py`; complete extracts are written locally but ignored by Git because they include record-level IDs.

## 5. Exploratory data analysis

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


![Weekly delivered orders](../outputs/orders_by_week.png)

![Orders by IST hour](../outputs/orders_by_hour.png)

## 6. Unit economics and methodology

The cost sheet defines net revenue as `22% × (GMV − discount) + delivery fee`. Linked refunds reduce the merchandise base: `22% × (GMV − discount − refunded GMV) + delivery fee`. Net GMV is separately reported as `GMV − refunds`; it is not mislabeled as revenue.

Rider cost uses the hourly rate for estimated delivery-completion hour (`created_at_ist + delivered_minutes`) because the source has no delivery completion timestamp. Packaging is INR 7.00 per delivered order. The night fixed-cost calendar spans 2026-09-28 through 2026-11-22 for 16 night-enabled stores; every eligible store-night is included, including zero-order nights.

| period   |   orders |         gmv |   discounts |    refunds |     net_gmv |   net_revenue |   rider_cost |   packaging_cost |   store_night_cost |   contribution_margin |   cm_per_order |   store_night_cost_total_calendar |
|:---------|---------:|------------:|------------:|-----------:|------------:|--------------:|-------------:|-----------------:|-------------------:|----------------------:|---------------:|----------------------------------:|
| Day      |   144383 | 83063651.18 |  1693106.82 | 1511397.85 | 81552253.33 |   19734757.23 |   5054798.00 |       1010681.00 |               0.00 |           13669278.23 |          94.67 |                              0.00 |
| Night    |    29343 | 13940154.26 |   318078.94 |  379948.91 | 13560205.35 |    3252992.81 |   1692134.00 |        205401.00 |         2060800.00 |            -705342.19 |         -24.04 |                        2060800.00 |

### City-level night contribution

| city      |   orders |        gmv |   refunds |   net_revenue |   rider_cost |   packaging_cost |   store_night_cost |   contribution_margin |   cm_per_order |
|:----------|---------:|-----------:|----------:|--------------:|-------------:|-----------------:|-------------------:|----------------------:|---------------:|
| Hyderabad |     5061 | 2420228.80 |  58201.10 |     567464.58 |    291890.00 |         35427.00 |          515200.00 |            -275052.42 |         -54.35 |
| Gurugram  |     5239 | 2469618.56 |  67560.53 |     575491.73 |    301862.00 |         36673.00 |          515200.00 |            -278243.27 |         -53.11 |
| Mumbai    |     8973 | 4243680.65 | 120048.03 |     987612.85 |    517778.00 |         62811.00 |          515200.00 |            -108176.15 |         -12.06 |
| Bengaluru |    10070 | 4806626.25 | 134139.25 |    1122423.64 |    580604.00 |         70490.00 |          515200.00 |             -43870.36 |          -4.36 |

## 7. Twelve business questions

| question_id   | business_question                                                                              | answer                                                                                                                     |
|:--------------|:-----------------------------------------------------------------------------------------------|:---------------------------------------------------------------------------------------------------------------------------|
| Q1            | How many delivered orders remain after cleaning across all 16 weeks?                           | 316,981 delivered orders                                                                                                   |
| Q2            | What is net GMV (GMV minus refunds) by city since launch, ranked highest to lowest?            | Bengaluru: INR 32,121,169.32; Mumbai: INR 29,161,178.50; Gurugram: INR 17,015,338.94; Hyderabad: INR 16,814,771.92         |
| Q3            | What share of delivered orders since launch are night orders?                                  | 16.89%                                                                                                                     |
| Q4            | What is average GMV for night and day orders since launch?                                     | Night: INR 475.08; Day: INR 575.30                                                                                         |
| Q5            | What is the on-time delivery percentage for night and day orders since launch?                 | Night: 80.31%; Day: 66.58%                                                                                                 |
| Q6            | What is contribution margin per order for night and day since launch?                          | Night: INR -24.04/order; Day: INR 94.67/order                                                                              |
| Q7            | Which city has the most negative night contribution margin per order?                          | Hyderabad: INR -54.35/night order                                                                                          |
| Q8            | Among customers with a night order since launch, what percentage placed at least two?          | 85.72%                                                                                                                     |
| Q9            | What is refunded GMV as a percentage of GMV for night and day orders?                          | Night: 2.73%; Day: 1.82%                                                                                                   |
| Q10           | How many duplicate non-refund order rows were removed?                                         | 3,579 duplicate non-refund order rows                                                                                      |
| Q11           | How many raw order rows were stamped in UTC?                                                   | 102,224 raw UTC-stamped rows                                                                                               |
| Q12           | How many night orders per assigned user did treatment and control place, and what is the lift? | free_delivery: 0.7467 orders/user (21,098 assigned); control: 0.6501 orders/user (20,902 assigned); treatment lift: 14.85% |

Each answer’s executable SQLite query is included in `outputs/12_business_answers_with_queries.md` and `sql/12_business_questions.sql`. The SQL result for every question is cross-checked against an independent Python calculation; the output CSV contains validation status.

## 8. Randomized experiment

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


## 9. Customer behavior and daytime cross-shopping

The customer-level experiment extract includes all assigned users with zero-order users retained. The dashboard reports privacy-safe segments for no night orders, one night order, and repeat night customers, along with whether each segment also ordered during the day. These are descriptive associations; night activity is not randomized, so it does not establish that night ordering caused daytime frequency to change.

## 10. Four-week demand forecast

# Four-week night-demand forecast

## Forecast

| week_start   |   predicted_night_orders |   lower_95 |   upper_95 | model                   |
|:-------------|-------------------------:|-----------:|-----------:|:------------------------|
| 2026-11-23   |                   3570.0 |     3529.8 |     3610.2 | four-week mean baseline |
| 2026-11-30   |                   3570.0 |     3529.8 |     3610.2 | four-week mean baseline |
| 2026-12-07   |                   3570.0 |     3529.8 |     3610.2 | four-week mean baseline |
| 2026-12-14   |                   3570.0 |     3529.8 |     3610.2 | four-week mean baseline |

## Holdout comparison

- Post-launch weekly observations: 8.
- Time-based holdout: the final 2 week(s).
- Four-week mean baseline holdout MAE: 79.0 night orders/week.
- Holt additive-trend holdout MAE: 127.3 night orders/week.
- Selected model: **four-week mean baseline**.
- Prediction bands use the selected model's small holdout residual sample and are indicative, not calibrated guarantees.

## Limitations

Only 8 post-launch weeks are available. This is insufficient to identify robust annual or weekly seasonality. The forecast is an operational planning baseline, not a causal estimate, and should be refreshed as more observations accumulate.


## 11. CFO recommendation and next steps

**Recommendation: Discontinue.** Every observed city has negative fully allocated night contribution. Free delivery increases night-order frequency, but its incremental contribution margin per assigned user is negative.

1. Use city-level contribution after full store-night allocation to decide where to maintain service; current positive night CM/order cities: none.
2. Treat the free-delivery result as an intent-to-treat effect, not as proof that the service itself is profitable. Keep delivery-fee subsidy decisions separate from city/store operating decisions.
3. Review order density and zero-order store-nights weekly; fixed night costs are INR 2,300 per night-enabled store-night.
4. Recompute rider cost with actual delivery completion timestamps if they become available.
5. Reassess after four additional weeks; the current forecast and novelty assessment use only 8 post-launch weekly observations.

## 12. AI use, validation, and limitations

AI assisted with code, SQL drafting, report structure, and validation planning. Outputs were checked against source schemas, rerun from the raw archive, and SQL answers were compared with independent Python calculations.

**A genuine incorrect assumption corrected during analysis:** the first refund-link check compared refund `order_id` directly with delivered `order_id` and found no exact matches. Inspecting the actual key format showed each refund ID has the `-R` suffix; stripping that transaction suffix mapped refunds to their parent order IDs. The cleaning pipeline now tests and records that linkage explicitly.

Limitations: the dataset has no actual delivery-completion timestamp, so rider cost uses an estimated completion hour. Source accounting specifies a gross-margin contribution formula rather than a full accounting P&L. The post-launch novelty window is eight weeks, so weekly trajectories cannot distinguish novelty from calendar/cohort effects. Refund fee reversals are not separately identified, so delivery fees are not reversed on refund rows.

## 13. Reproducibility and deployment

Run `python -m src.download_data`, then `python -m src.run_pipeline`, then `streamlit run app.py`. The deployed dashboard reads only aggregated, non-identifying CSVs; source data and customer/order-level extracts are excluded from Git.
