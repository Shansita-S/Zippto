# Schema relationships

```text
customers.customer_id 1 ─── * orders.customer_id
customers.customer_id 1 ─── 0..1 experiment_assignment.customer_id
stores.store_id       1 ─── * orders.store_id
riders.rider_id       1 ─── * orders.rider_id
orders.order_id       1 ─── 0..* refund transactions (refund order_id = parent order_id + "-R")
cost_rider_by_hour.hour 1 ─── * estimated delivery-completion hour
stores.store_id       1 ─── * store-night operating-cost calendar rows
```

`customers`, `stores`, `riders`, and `experiment_assignment` are dimension/assignment sources. The `orders` source includes delivered, cancelled, test, and refund transaction rows; the cleaning pipeline separates transaction types before building delivered-order facts. Store-night costs are modeled as a complete store/date fact table so zero-order nights remain in financial totals.

The hourly cost sheet has one rate for each hour of day. No completed-at timestamp is supplied, so rider cost uses order creation IST plus recorded delivered minutes to estimate delivery-completion hour. All keys are checked after excluding source-flagged test orders; unresolved keys remain in the audit rather than being silently dropped.
