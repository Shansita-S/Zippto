# Data profiling report

## Source inventory

| File | Rows | Columns |
|---|---:|---:|
| `orders.csv` | 340,249 | 15 |

### `orders.csv`

- Shape: 340,249 rows x 15 columns.
- Null counts: `promo_code` 280,899, `delivered_minutes` 18,921
- Duplicate `order_id` rows: 3,702.
- Status counts: DELIVERED=321,328, REFUNDED=10,128, CANCELLED=8,793.
- Source systems: app=238,025, legacy_pos=102,224.
- Raw city values: Bengaluru=80,300, Mumbai=72,839, Gurugram=42,640, Hyderabad=42,111, Bombay=15,687, mumbai=15,577, bengaluru =11,624, Bangalore=11,578, BLR=11,501, Gurgaon=9,228, gurugram=9,088, hyderabad =9,041, Hyd=9,035.
- Exact duplicate rows: 1,133; UTC-stamped rows ending in `Z`: 102,224.
- Negative GMV rows: 10,128; positive `REFUNDED` records are included in the source status audit.
| `customers.csv` | 42,000 | 3 |

### `customers.csv`

- Shape: 42,000 rows x 3 columns.
- Null counts: none.
- Duplicate `customer_id` rows: 0.
| `stores.csv` | 28 | 3 |

### `stores.csv`

- Shape: 28 rows x 3 columns.
- Null counts: none.
- Duplicate `store_id` rows: 0.
| `riders.csv` | 240 | 2 |

### `riders.csv`

- Shape: 240 rows x 2 columns.
- Null counts: none.
- Duplicate `rider_id` rows: 0.
| `experiment_assignment.csv` | 42,000 | 3 |

### `experiment_assignment.csv`

- Shape: 42,000 rows x 3 columns.
- Null counts: none.
- Duplicate `customer_id` rows: 0.
| `cost_rider_by_hour.csv` | 24 | 2 |

### `cost_rider_by_hour.csv`

- Shape: 24 rows x 2 columns.
- Null counts: none.

## Interpretation notes

- The source README identifies app timestamps as IST and legacy POS timestamps as UTC; raw records confirm naive app values and UTC `Z` suffixes for legacy POS.
- City values include documented spelling/case/whitespace aliases; order-city values agree with their store city after normalization.
- Refund transaction IDs end in `-R`; removing this suffix maps them to delivered order IDs. They are negative GMV transaction rows, not additional orders.
- The cost sheet specifies a 22% gross merchandise margin, INR 7 packaging per order, INR 2,300 per night-enabled store-night, and 24 hourly rider rates.
- `questions.md` defines night as 00:00 inclusive to 04:00 exclusive IST and launch as 28 September 2026, 00:00 IST.
