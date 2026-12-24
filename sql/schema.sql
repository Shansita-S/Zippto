CREATE TABLE IF NOT EXISTS cleaned_orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    store_id TEXT NOT NULL,
    rider_id TEXT NOT NULL,
    city TEXT NOT NULL,
    created_at_ist TEXT NOT NULL,
    created_date_ist TEXT NOT NULL,
    hour_ist INTEGER NOT NULL,
    is_night INTEGER NOT NULL,
    status TEXT NOT NULL,
    gmv REAL NOT NULL,
    discount REAL NOT NULL,
    delivery_fee REAL NOT NULL,
    promised_minutes REAL NOT NULL,
    delivered_minutes REAL,
    refund_gmv REAL NOT NULL,
    refund_count INTEGER NOT NULL,
    net_gmv REAL NOT NULL,
    net_revenue REAL NOT NULL,
    rider_cost REAL NOT NULL,
    packaging_cost REAL NOT NULL,
    allocated_store_night_cost REAL NOT NULL,
    contribution_margin REAL NOT NULL,
    since_launch INTEGER NOT NULL,
    week_start TEXT NOT NULL,
    experiment_group TEXT
);

CREATE TABLE IF NOT EXISTS refunds (
    refund_id TEXT NOT NULL,
    parent_order_id TEXT NOT NULL,
    refund_gmv REAL NOT NULL,
    refund_timestamp_ist TEXT
);

CREATE TABLE IF NOT EXISTS assignments (
    customer_id TEXT PRIMARY KEY,
    experiment_group TEXT NOT NULL,
    assigned_at TEXT,
    city TEXT
);

CREATE TABLE IF NOT EXISTS store_night_costs (
    store_id TEXT NOT NULL,
    city TEXT NOT NULL,
    night_date TEXT NOT NULL,
    night_orders INTEGER NOT NULL,
    store_night_cost REAL NOT NULL,
    allocated_cost_per_order REAL NOT NULL,
    allocated_store_night_cost REAL NOT NULL,
    unallocated_zero_order_cost REAL NOT NULL,
    PRIMARY KEY (store_id, night_date)
);

CREATE TABLE IF NOT EXISTS data_quality_audit (
    issue TEXT NOT NULL,
    rows_before INTEGER NOT NULL,
    rows_affected INTEGER NOT NULL,
    fix_applied TEXT NOT NULL,
    rows_after INTEGER NOT NULL
);
