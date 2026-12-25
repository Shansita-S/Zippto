# Final randomized-experiment audit

## Design, sample and balance

Customer assignment is the analysis unit. Assignment and customer joins enforce one-to-one keys; all **42,000** assigned users are included, including zero-order customers: **21,098 treatment** and **20,902 control**. Outcomes are grouped by user before inference, not treated as independent orders.

| Pre-treatment feature | Treatment | Control | SMD | p-value |
|---|---:|---:|---:|---:|
| Customer tenure days | 253.62 | 256.57 | -0.0255 | 0.00885 |
| Pre-period delivered orders | 3.408 | 3.414 | -0.0021 | 0.826 |
| Pre-period GMV | INR 1,961.78 | INR 1,972.91 | -0.0061 | 0.534 |
| Pre-period night orders | 0.000 | 0.000 | 0.0000 | 1.000 |

City indicator SMDs are all under 0.009 in absolute value. The largest absolute SMD overall is 0.0255 for tenure; this is small in magnitude despite its unadjusted p-value. No pre-experiment night ordering exists. No evidence of duplicate assignment IDs was observed.

## Intent-to-treat outcomes

| Metric | Treatment | Control | Difference / lift | 95% CI for difference | p-value |
|---|---:|---:|---:|---:|---:|
| Night conversion | 21.53% | 21.18% | +0.35 pp (+1.67% relative) | [-0.43 pp, +1.14 pp] | 0.377 |
| Night orders / assigned user | 0.7467 | 0.6501 | +0.0966 (+14.85%) | [0.0682, 0.1261] | 1.66e-10 |
| Total orders / assigned user | 4.2006 | 4.0714 | +0.1292 (+3.17%) | [0.0698, 0.1932] | 0.000115 |
| Day orders / assigned user | 3.4539 | 3.4213 | +0.0326 (+0.95%) | [-0.0266, 0.0933] | 0.275 |
| GMV / assigned user | INR 2,346.43 | INR 2,272.46 | +INR 73.97 (+3.25%) | [36.37, 114.78] | 0.000135 |
| Net revenue / assigned user | INR 547.28 | INR 547.38 | -INR 0.10 (-0.02%) | [-9.21, 9.03] | 0.982 |
| Contribution / assigned user | INR 301.49 | INR 315.91 | **-INR 14.42 (-4.57%)** | **[-20.13, -8.90]** | **3.86e-06** |

Conversion uses a two-proportion z-test. Continuous per-user outcomes use Welch tests and 1,000 seeded customer-level bootstrap draws for confidence intervals. Statistical evidence for additional order frequency is strong; the contribution loss is both statistically and economically meaningful. The conversion difference itself is not statistically significant.

Night repeat among night customers is 88.11% treatment and 83.26% control; this is a descriptive subgroup metric, not a randomized causal estimate of habit.

## Weekly pattern and causal limits

The reported weekly treatment lift in night orders/user falls from **36.57%** in the first observed week to **-0.03%** in the eighth. The weekly plots keep the full assigned-user denominator. This is attenuation in the observed trajectory, not proof of novelty: calendar conditions and cohort behavior are not separated with only eight post-launch weeks.

The assignment supports an intent-to-treat estimate for the free-delivery offer, assuming assignment was honored. The supplied files do not show offer exposure, cross-contamination, customer attrition, or experiment power calculations; those cannot be verified. Multiple outcomes are tested without a family-wise/FDR correction, so secondary p-values should be treated as exploratory. Primary business interpretation should emphasize night orders/user and contribution/user.

## Conclusion

Free delivery increased night ordering frequency but did not improve customer-level contribution. Maintain the recommendation to discontinue the current subsidy/service pending a test with revised economics; do not claim that increased frequency proves habit formation.
