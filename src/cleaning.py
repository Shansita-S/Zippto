from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.transformations import add_ist_time_dimensions

IST = "Asia/Kolkata"
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz=IST)
CITY_MAP = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "blr": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad",
}


def normalize_city(values: pd.Series) -> pd.Series:
    normalized = values.astype("string").str.strip().str.casefold()
    mapped = normalized.map(CITY_MAP)
    return mapped.where(mapped.notna(), values.astype("string").str.strip())


def _parse_source_timestamps(orders: pd.DataFrame) -> tuple[pd.Series, int]:
    raw = orders["created_at"].astype("string")
    legacy = orders["source_system"].astype("string").str.casefold().eq("legacy_pos")
    is_zulu = raw.str.endswith("Z", na=False)
    utc_rows = int((legacy & is_zulu).sum())

    utc_values = pd.Series(pd.NaT, index=orders.index, dtype="datetime64[ns, UTC]")
    legacy_values = pd.to_datetime(raw.loc[legacy], errors="coerce", utc=True)
    utc_values.loc[legacy] = legacy_values

    app = ~legacy
    local_values = pd.to_datetime(raw.loc[app], errors="coerce")
    if isinstance(local_values.dtype, pd.DatetimeTZDtype):
        local_utc = local_values.dt.tz_convert(IST).dt.tz_convert("UTC")
    else:
        local_utc = local_values.dt.tz_localize(
            IST, ambiguous="NaT", nonexistent="NaT"
        ).dt.tz_convert("UTC")
    utc_values.loc[app] = local_utc
    return utc_values.dt.tz_convert(IST), utc_rows


def clean_sources(
    raw_orders: pd.DataFrame,
    raw_customers: pd.DataFrame,
    raw_stores: pd.DataFrame,
    raw_riders: pd.DataFrame,
    raw_assignments: pd.DataFrame,
    cost_sheet: dict[str, Any],
) -> dict[str, Any]:
    orders = raw_orders.copy()
    orders["_raw_row"] = range(len(orders))
    orders["status"] = orders["status"].astype("string").str.strip().str.upper()
    orders["city_original"] = orders["city"].astype("string")
    orders["city"] = normalize_city(orders["city"])
    orders["created_at_ist"], utc_rows = _parse_source_timestamps(orders)
    orders = add_ist_time_dimensions(orders)

    refund_mask = orders["status"].eq("REFUNDED")
    refund_raw = orders.loc[refund_mask].copy()
    refund_duplicate_count = int(
        refund_raw.duplicated(subset=raw_orders.columns).sum()
    )
    refunds = refund_raw.drop_duplicates(subset=raw_orders.columns).copy()
    refunds["refund_id"] = refunds["order_id"].astype("string")
    refunds["parent_order_id"] = refunds["refund_id"].str.replace(r"-R$", "", regex=True)
    refunds["refund_gmv"] = pd.to_numeric(refunds["gmv"], errors="coerce").abs()
    refunds["refund_timestamp_ist"] = refunds["created_at_ist"]
    refunds = refunds[
        ["refund_id", "parent_order_id", "refund_gmv", "refund_timestamp_ist", "city"]
    ]

    non_refunds = orders.loc[~refund_mask].copy()
    duplicate_order_ids = int(non_refunds["order_id"].duplicated().sum())
    duplicate_rows = non_refunds.loc[
        non_refunds["order_id"].duplicated(keep=False)
    ]
    duplicate_facts = [
        column
        for column in [
            "customer_id",
            "store_id",
            "rider_id",
            "city",
            "created_at_ist",
            "status",
            "gmv",
            "discount",
            "delivery_fee",
            "promo_code",
            "promised_minutes",
            "delivered_minutes",
            "is_test",
        ]
        if column in duplicate_rows.columns
    ]
    conflicting_duplicate_groups = (
        duplicate_rows.groupby("order_id", dropna=False)[duplicate_facts]
        .nunique(dropna=False)
        .gt(1)
        .any(axis=1)
    )
    conflicting_duplicate_count = int(conflicting_duplicate_groups.sum())
    if conflicting_duplicate_count:
        raise ValueError(
            f"Found {conflicting_duplicate_count:,} conflicting duplicate order IDs "
            "after normalizing city and IST timestamps; resolve these records before "
            "deduplication."
        )
    non_refunds["_source_rank"] = (
        non_refunds["source_system"].astype("string").str.casefold().ne("app")
    ).astype("int8")
    non_refunds = non_refunds.sort_values(
        ["order_id", "_source_rank", "_raw_row"], kind="stable"
    )
    deduped = non_refunds.drop_duplicates("order_id", keep="first").copy()
    test_mask = deduped["is_test"].fillna(False).astype(bool)
    test_orders = int(test_mask.sum())
    not_test = deduped.loc[~test_mask].copy()
    non_delivered = int((~not_test["status"].eq("DELIVERED")).sum())
    delivered = not_test.loc[not_test["status"].eq("DELIVERED")].copy()

    invalid_order_id = delivered["order_id"].isna()
    invalid_timestamp = delivered["created_at_ist"].isna()
    invalid_gmv = pd.to_numeric(delivered["gmv"], errors="coerce").isna() | (
        pd.to_numeric(delivered["gmv"], errors="coerce") < 0
    )
    invalid_promised = pd.to_numeric(
        delivered["promised_minutes"], errors="coerce"
    ).isna() | (pd.to_numeric(delivered["promised_minutes"], errors="coerce") <= 0)
    invalid_required = invalid_order_id | invalid_timestamp | invalid_gmv | invalid_promised
    invalid_rows = int(invalid_required.sum())
    delivered = delivered.loc[~invalid_required].copy()

    delivered["gmv"] = pd.to_numeric(delivered["gmv"], errors="coerce")
    delivered["discount"] = pd.to_numeric(delivered["discount"], errors="coerce").fillna(0)
    delivered["delivery_fee"] = pd.to_numeric(
        delivered["delivery_fee"], errors="coerce"
    ).fillna(0)
    delivered["promised_minutes"] = pd.to_numeric(
        delivered["promised_minutes"], errors="coerce"
    )
    delivered["delivered_minutes"] = pd.to_numeric(
        delivered["delivered_minutes"], errors="coerce"
    )

    customer_ids = set(raw_customers["customer_id"].dropna().astype(str))
    store_ids = set(raw_stores["store_id"].dropna().astype(str))
    rider_ids = set(raw_riders["rider_id"].dropna().astype(str))
    unmatched_customers = int((~delivered["customer_id"].astype(str).isin(customer_ids)).sum())
    unmatched_stores = int((~delivered["store_id"].astype(str).isin(store_ids)).sum())
    unmatched_riders = int((~delivered["rider_id"].astype(str).isin(rider_ids)).sum())

    refund_parent = refunds.groupby("parent_order_id", as_index=False).agg(
        refund_gmv=("refund_gmv", "sum"),
        refund_count=("refund_id", "size"),
    )
    delivered = delivered.merge(
        refund_parent,
        left_on="order_id",
        right_on="parent_order_id",
        how="left",
        validate="one_to_one",
    )
    delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0.0)
    delivered["refund_count"] = delivered["refund_count"].fillna(0).astype(int)
    unmatched_refunds = int(
        (~refunds["parent_order_id"].isin(delivered["order_id"])).sum()
    )

    customers = raw_customers.copy()
    customers["city_original"] = customers["city"].astype("string")
    customers["city"] = normalize_city(customers["city"])
    customers["signup_date"] = pd.to_datetime(customers["signup_date"], errors="coerce")
    stores = raw_stores.copy()
    stores["city"] = normalize_city(stores["city"])
    riders = raw_riders.copy()
    riders["city"] = normalize_city(riders["city"])
    assignments = raw_assignments.copy()
    assignments["assigned_at"] = pd.to_datetime(assignments["assigned_at"], errors="coerce")

    city_changes = int((orders["city_original"].str.strip() != orders["city"]).sum())
    discount_exceeds_gmv = int(delivered["discount"].gt(delivered["gmv"]).sum())
    audit = [
        ("Raw order rows", len(raw_orders), 0, "Source file retained unchanged.", len(raw_orders)),
        (
            "UTC-stamped timestamps",
            len(raw_orders),
            utc_rows,
            "legacy_pos values ending in Z were parsed as UTC and converted to Asia/Kolkata; app naive values were interpreted as IST.",
            len(raw_orders),
        ),
        (
            "City spelling variants",
            len(raw_orders),
            city_changes,
            "Trimmed whitespace and mapped known aliases to Bengaluru, Mumbai, Gurugram, or Hyderabad.",
            len(raw_orders),
        ),
        (
            "Refund transaction rows",
            len(raw_orders),
            len(refund_raw),
            "Separated negative REFUNDED rows from order records; removed exact duplicate refund transactions only; linked the -R refund ID suffix to its parent order.",
            len(non_refunds),
        ),
        (
            "Duplicate refund transaction rows after city normalization",
            len(refund_raw),
            refund_duplicate_count,
            "Removed repeated source rows after canonicalizing city aliases; distinct refund amounts/events were retained.",
            len(refunds),
        ),
        (
            "Conflicting duplicate order IDs after normalization",
            int(duplicate_rows["order_id"].nunique()),
            conflicting_duplicate_count,
            "Compared customer, store, rider, normalized city/IST timestamp, status, amounts, delivery fields, promo code, and test flag; conflicting groups stop cleaning.",
            int(duplicate_rows["order_id"].nunique()) - conflicting_duplicate_count,
        ),
        (
            "Repeated non-refund order IDs",
            len(non_refunds),
            duplicate_order_ids,
            "Validated matching business fields after canonicalizing timestamps/cities; kept one row per order_id, preferring app then earliest source row.",
            len(deduped),
        ),
        (
            "Test orders",
            len(deduped),
            test_orders,
            "Excluded is_test=true records before business KPI calculations.",
            len(not_test),
        ),
        (
            "Non-delivered statuses",
            len(not_test),
            non_delivered,
            "Only DELIVERED records are included in business KPIs.",
            len(not_test) - non_delivered,
        ),
        (
            "Invalid required delivered-order fields",
            len(not_test) - non_delivered,
            invalid_rows,
            "Excluded rows missing order ID/IST timestamp or with invalid GMV/promised minutes.",
            len(delivered),
        ),
        (
            "Discount exceeds GMV",
            len(delivered),
            discount_exceeds_gmv,
            "Retained and flagged; source values are not silently capped or rewritten.",
            len(delivered),
        ),
        (
            "Unmatched dimension keys",
            len(delivered),
            unmatched_customers + unmatched_stores + unmatched_riders,
            f"Retained for audit; unmatched customer={unmatched_customers}, store={unmatched_stores}, rider={unmatched_riders}.",
            len(delivered),
        ),
        (
            "Refunds without retained delivered parent",
            len(refunds),
            unmatched_refunds,
            "Retained in the refund ledger and excluded from delivered-order refund aggregates.",
            len(refunds) - unmatched_refunds,
        ),
    ]
    audit_df = pd.DataFrame(
        audit,
        columns=["issue", "rows_before", "rows_affected", "fix_applied", "rows_after"],
    )
    summary = {
        "raw_order_rows": int(len(raw_orders)),
        "source_status_counts": {
            str(k): int(v) for k, v in raw_orders["status"].value_counts(dropna=False).items()
        },
        "raw_test_rows": int(raw_orders["is_test"].fillna(False).astype(bool).sum()),
        "utc_timestamp_rows": utc_rows,
        "duplicate_refund_rows_removed": refund_duplicate_count,
        "duplicate_nonrefund_order_rows_removed": duplicate_order_ids,
        "conflicting_duplicate_order_ids": conflicting_duplicate_count,
        "test_rows_removed_after_order_deduplication": test_orders,
        "non_delivered_rows_removed": non_delivered,
        "invalid_delivered_rows_removed": invalid_rows,
        "clean_delivered_orders": int(len(delivered)),
        "delivered_orders_missing_delivery_minutes": int(
            delivered["delivered_minutes"].isna().sum()
        ),
        "city_rows_standardized": city_changes,
        "discount_exceeds_gmv_rows_retained": discount_exceeds_gmv,
        "unmatched_customers": unmatched_customers,
        "unmatched_stores": unmatched_stores,
        "unmatched_riders": unmatched_riders,
        "refund_rows_after_duplicate_cleanup": int(len(refunds)),
        "unmatched_refund_rows": unmatched_refunds,
        "launch_date_ist": str(LAUNCH_DATE.date()),
        "timezone_policy": "app naive timestamps interpreted as IST; legacy_pos Z timestamps converted from UTC to IST",
        "accounting_policy": cost_sheet.get("notes", ""),
    }
    return {
        "orders": delivered,
        "customers": customers,
        "stores": stores,
        "riders": riders,
        "assignments": assignments,
        "refunds": refunds,
        "audit": audit_df,
        "summary": summary,
        "utc_rows": utc_rows,
    }


def write_cleaning_outputs(cleaned: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    order_export = cleaned["orders"].copy()
    order_export["created_at_ist"] = order_export["created_at_ist"].astype(str)
    order_export.drop(columns=["_raw_row", "_source_rank"], errors="ignore").to_csv(
        output_dir / "cleaned_orders.csv", index=False
    )
    cleaned["customers"].to_csv(output_dir / "cleaned_customers.csv", index=False)
    cleaned["audit"].to_csv(output_dir / "data_quality_audit.csv", index=False)
    (output_dir / "cleaning_summary.json").write_text(
        json.dumps(cleaned["summary"], indent=2), encoding="utf-8"
    )
