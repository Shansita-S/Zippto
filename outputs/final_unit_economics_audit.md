# Final unit-economics audit

## Accounting definition

The supplied cost sheet is authoritative: recognized merchandise contribution is `22% * (GMV - discount - linked refunded GMV)` plus delivery-fee revenue. Net GMV is reported separately as `GMV - refunds`. This differs from a simple `GMV - discounts - refunds` revenue definition; the source does not provide a 100% merchandise take rate. Refund fee reversals are not identified, so delivery fees are not reversed.

Rider cost uses the hourly cost rate for estimated completion hour (`created_at_ist + delivered_minutes`) because no completion timestamp is supplied. Packaging is INR 7/order. Night store cost is INR 2,300 per night-enabled store-night from 2026-09-28 to 2026-11-22.

## Reconciled post-launch waterfall

| Period | Orders | GMV | Discounts | Refunds | Net GMV | Net revenue | Rider | Packaging | Store-night | Contribution | CM/order |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Night | 29,343 | INR 13,940,154.26 | INR 318,078.94 | INR 379,948.91 | INR 13,560,205.35 | INR 3,252,992.81 | INR 1,692,134.00 | INR 205,401.00 | INR 2,060,800.00 | **INR -705,342.19** | **INR -24.04** |
| Day | 144,383 | INR 83,063,651.18 | INR 1,693,106.82 | INR 1,511,397.85 | INR 81,552,253.33 | INR 19,734,757.23 | INR 5,054,798.00 | INR 1,010,681.00 | INR 0.00 | **INR 13,669,278.23** | **INR 94.67** |

Reconciliation: each contribution total equals source-defined net revenue less rider, packaging and store-night costs. Packaging equals order count times INR 7. The 24-hour rider-rate file has one rate per hour. Night fixed cost is 16 enabled stores x 56 nights x INR 2,300 = **INR 2,060,800**. The calendar contains **896 store-nights**; **zero** were empty in the observed data, so no fixed cost sat outside the order-level allocation. The zero-order-night test separately confirms that empty nights are included when present.

## City and hour findings

| City | Night orders | Night total contribution | Night CM/order |
|---|---:|---:|---:|
| Bengaluru | 10,070 | INR -43,870.36 | INR -4.36 |
| Mumbai | 8,973 | INR -108,176.15 | INR -12.06 |
| Gurugram | 5,239 | INR -278,243.27 | INR -53.11 |
| Hyderabad | 5,061 | INR -275,052.42 | **INR -54.35** |

Bengaluru is least negative, not profitable; Hyderabad is worst per order. Across the four night hours, pooled CM/order is negative in every hour. 01:00 is worst pooled at **INR -24.42/order**; the hour-level output is available in `unit_economics_by_hour.csv`. Positive day contribution does not make night operations sustainable: post-launch total night contribution remains INR -705k after the fixed calendar, despite 29,343 night orders.

The free-delivery experiment added night orders per assigned user but reduced contribution margin per assigned user by INR 14.42 (95% CI -20.13 to -8.90). Volume lift alone is not a basis to retain the subsidy.

## Limitations and decision

The conclusion applies to the supplied period and cost model, not a complete accounting P&L. Rider hours are estimated; refund-related delivery-fee reversals are unknown. The correct action from this evidence is to discontinue the current night service/subsidy unless a specific cost or density change is tested and shown to improve full contribution.
