# Unit economics summary

## Financial waterfall and contribution

| Period | Delivered orders | GMV (INR) | Discounts (INR) | Refunds (INR) | Net revenue (INR) | Rider (INR) | Packaging (INR) | Store-night cost (INR) | Contribution margin (INR) | CM/order (INR) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Night | 29343 | 13940154.26 | 318078.94 | 379948.91 | 3252992.81 | 1692134.00 | 205401.00 | 2060800.00 | -705342.19 | -24.04 |
| Day | 144383 | 83063651.18 | 1693106.82 | 1511397.85 | 19734757.23 | 5054798.00 | 1010681.00 | 0.00 | 13669278.23 | 94.67 |

## Method

- Gross merchandise margin: 22% of GMV after discounts and linked refunds.
- Source-defined net revenue: gross merchandise margin plus delivery fees. Refunds reduce the merchandise margin; delivery fees are not reversed because the source does not identify fee refunds.
- Rider cost uses the hourly rate for estimated delivery-completion hour (order time plus delivered minutes); the dataset has no completed-at timestamp.
- Packaging is charged per delivered order.
- The complete store-night calendar includes 896 store-nights and totals INR 2,060,800.00.
- Zero-order store-night cost of INR 0.00 is retained in Night contribution and not assigned to a fictitious order.
- The source accounting formula differs from a simple GMV waterfall. Net GMV (GMV minus refunds) is reported separately; contribution uses the dataset's 22% merchandise margin definition.

## City performance

The accompanying `unit_economics_by_city_period.csv` ranks city/period contribution. Night city CM/order includes that city's zero-order store-night costs.
