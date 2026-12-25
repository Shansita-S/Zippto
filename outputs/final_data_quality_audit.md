# Final data-quality audit

## Source and reconciliation

The supplied v1.1 source has 340,249 order rows. Raw tables are read without modification. Cleaning order is deliberate: separate refund transactions, remove exact duplicate refund rows, validate and deduplicate non-refund order IDs, exclude source-flagged tests, retain delivered status only, then validate required delivered-order fields.

| Data issue | Raw/stage rows | Rows affected | Cleaning action | Final rows | Validation |
|---|---:|---:|---|---:|---|
| Raw order rows | 340,249 | 0 | Read-only source input | 340,249 | Pipeline count matches source |
| REFUNDED transaction rows | 340,249 | 10,128 | Split into refund ledger; not order facts | 330,121 non-refund rows continue | All refunds use negative GMV and the observed `-R` parent suffix |
| Duplicate refund transactions | 10,128 refunds | 73 | Remove exact repeats after city normalization | 10,055 refund rows | 73 removed; zero refund rows without a retained delivered parent |
| Repeated non-refund order IDs | 330,121 | 3,579 duplicate rows | Normalize city and IST timestamp; compare all business fields; prefer `app`, then earliest source row | 326,542 unique non-refund rows | Independent raw grouping found 3,579 duplicate groups and no conflicting business fields; cleaner now raises if a conflict is found |
| Source-flagged tests | 326,542 deduplicated non-refund rows | 900 | Exclude `is_test=true` after deduplication | 325,642 | Raw flag count is 917; 17 flagged rows overlap the duplicate-row exclusions, so counts are not added twice |
| Non-delivered statuses | 325,642 | 8,661 | Retain `DELIVERED` only | 316,981 | Remaining statuses in source were `CANCELLED`; no invalid status label observed |
| Invalid required delivered fields | 316,981 | 0 | Exclude missing order ID/IST timestamp or invalid GMV/promised minutes | 316,981 | Zero invalid required rows |

Row conservation, with overlapping exclusions handled sequentially:

`340,249 = 10,128 refund transactions + 330,121 non-refund rows`

`330,121 = 3,579 repeated rows + 326,542 deduplicated rows`

`326,542 = 900 test rows + 325,642 non-test rows`

`325,642 = 8,661 non-delivered rows + 316,981 clean delivered orders`

The refund side is separate: `10,128 = 73 duplicate refund rows + 10,055 retained refund ledger rows`. These figures do not double-count raw rows.

## Independent checks

- **Duplicate keys/conflicts:** 3,579 repeated non-refund rows across 3,579 repeated IDs. Independent comparison after city/time normalization found no variation across customer, store, rider, city, timestamp, status, amounts, promo, delivery fields or test flag. Cleaned data contains 316,981 unique order IDs. The cleaner now refuses to silently choose a row if such conflicts arise.
- **City variants:** 13 distinct raw spellings/case/whitespace forms map to four cities: Bengaluru (`BLR`, `Bangalore`, `Bengaluru`, `bengaluru `), Mumbai (`Bombay`, `Mumbai`, `mumbai`), Gurugram (`Gurgaon`, `Gurugram`, `gurugram`), and Hyderabad (`Hyd`, `Hyderabad`, `hyderabad `). No fifth city appeared; 102,359 order rows were standardized.
- **Timezones:** the dataset README documents naive `app` timestamps as IST and `legacy_pos` `Z` values as UTC. Independent count of `legacy_pos` values ending in `Z` is 102,224; total `Z`-suffixed rows is also 102,224. All cleaned analytic timestamps are timezone-aware `Asia/Kolkata`; local night status is computed after conversion. Unit tests cover 23:59 (Day), 00:00 (Night), 03:59 (Night), 04:00 (Day). A cross-source duplicate at UTC 18:30 and local 00:00 resolves to the same IST instant.
- **Refunds:** refund transactions are excluded from delivered orders and linked by removing `-R`; 10,055 unique refund transactions link to retained delivered parents. Refund GMV is aggregated once by parent and deducted once in net GMV / merchandise contribution.
- **Missing/invalid values:** raw orders have no missing order, customer, status, GMV or promised-minute keys. There are 18,921 raw rows without a delivery duration; none of the 316,981 cleaned delivered orders is missing `delivered_minutes`. The source does not supply an actual completion timestamp; completion hour is estimated. No negative non-refund GMV, invalid status, discount-greater-than-GMV, invalid delivered GMV, or unmatched customer/store/rider keys were observed.
- **Other exclusions:** 8,793 raw cancelled rows, 917 raw source-flagged test rows, 10,128 refund transactions, and 3,579 duplicate non-refund rows are classified separately in the reconciliation above. Test rows after deduplication are 900.

## Conclusion

Raw-to-clean row counts reconcile without double-counting; refund transactions are not order facts; time conversion and night boundaries are validated. No unexplained records remain in the clean delivered-order population. Raw data and customer/order-level extracts remain Git-ignored.
