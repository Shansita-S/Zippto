from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


EXPECTED_FILES = {
    "orders": "orders.csv",
    "customers": "customers.csv",
    "stores": "stores.csv",
    "riders": "riders.csv",
    "assignments": "experiment_assignment.csv",
    "rider_rates": "cost_rider_by_hour.csv",
    "questions": "questions.md",
    "readme": "README.md",
    "cost_sheet": "cost_sheet.json",
}

DEFINITIONS = {
    "orders.order_id": "Order business key; refund transaction IDs use the -R suffix and map to the parent order ID.",
    "orders.created_at": "Source timestamp; app timestamps are naive IST and legacy_pos timestamps carry Z (UTC).",
    "orders.gmv": "Gross merchandise value in INR; refund transactions are negative and stored separately from delivered orders.",
    "orders.discount": "Discount applied to the order in INR.",
    "orders.delivery_fee": "Delivery-fee revenue in INR.",
    "orders.promised_minutes": "Promised delivery duration in minutes.",
    "orders.delivered_minutes": "Observed delivery duration in minutes.",
    "orders.is_test": "Source-provided flag identifying test orders.",
    "customers.signup_date": "Customer signup date.",
    "stores.night_enabled": "Whether the store incurs the supplied fixed night operating cost.",
    "assignments.experiment_group": "Randomized assignment group: free_delivery or control.",
    "rider_rates.rider_cost_per_order": "Rider cost per order for the specified hour.",
}


def load_sources(source_dir: Path) -> dict[str, Any]:
    missing = [name for name in EXPECTED_FILES.values() if not (source_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Dataset files are missing from {source_dir}: {', '.join(missing)}. "
            "Download and extract the source archive first."
        )
    return {
        "orders": pd.read_csv(source_dir / EXPECTED_FILES["orders"]),
        "customers": pd.read_csv(source_dir / EXPECTED_FILES["customers"]),
        "stores": pd.read_csv(source_dir / EXPECTED_FILES["stores"]),
        "riders": pd.read_csv(source_dir / EXPECTED_FILES["riders"]),
        "assignments": pd.read_csv(source_dir / EXPECTED_FILES["assignments"]),
        "rider_rates": pd.read_csv(source_dir / EXPECTED_FILES["rider_rates"]),
        "cost_sheet": json.loads(
            (source_dir / EXPECTED_FILES["cost_sheet"]).read_text(encoding="utf-8")
        ),
        "questions": (source_dir / EXPECTED_FILES["questions"]).read_text(encoding="utf-8"),
        "readme": (source_dir / EXPECTED_FILES["readme"]).read_text(encoding="utf-8"),
    }


def write_discovery_outputs(sources: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    table_names = {
        "orders": "orders.csv",
        "customers": "customers.csv",
        "stores": "stores.csv",
        "riders": "riders.csv",
        "assignments": "experiment_assignment.csv",
        "rider_rates": "cost_rider_by_hour.csv",
    }
    dictionary_rows: list[dict[str, Any]] = []
    profile_lines = [
        "# Data profiling report",
        "",
        "## Source inventory",
        "",
        "| File | Rows | Columns |",
        "|---|---:|---:|",
    ]
    for key, filename in table_names.items():
        table = sources[key]
        profile_lines.append(f"| `{filename}` | {len(table):,} | {len(table.columns)} |")
        for column in table.columns:
            dictionary_rows.append(
                {
                    "table": key,
                    "column": column,
                    "dtype": str(table[column].dtype),
                    "non_null_rows": int(table[column].notna().sum()),
                    "null_rows": int(table[column].isna().sum()),
                    "distinct_non_null": int(table[column].nunique(dropna=True)),
                    "definition": DEFINITIONS.get(f"{key}.{column}", ""),
                }
            )
        profile_lines.extend(
            [
                "",
                f"### `{filename}`",
                "",
                f"- Shape: {len(table):,} rows x {len(table.columns)} columns.",
                "- Null counts: "
                + ", ".join(
                    f"`{column}` {int(count):,}"
                    for column, count in table.isna().sum().items()
                    if count
                )
                if table.isna().any().any()
                else "- Null counts: none.",
            ]
        )
        if key in {"orders", "customers", "stores", "riders", "assignments"}:
            key_column = {
                "orders": "order_id",
                "customers": "customer_id",
                "stores": "store_id",
                "riders": "rider_id",
                "assignments": "customer_id",
            }[key]
            profile_lines.append(
                f"- Duplicate `{key_column}` rows: {int(table[key_column].duplicated().sum()):,}."
            )
        if key == "orders":
            profile_lines.append(
                "- Status counts: "
                + ", ".join(
                    f"{name}={count:,}"
                    for name, count in table["status"].value_counts(dropna=False).items()
                )
                + "."
            )
            profile_lines.append(
                "- Source systems: "
                + ", ".join(
                    f"{name}={count:,}"
                    for name, count in table["source_system"].value_counts(dropna=False).items()
                )
                + "."
            )
            profile_lines.append(
                "- Raw city values: "
                + ", ".join(
                    f"{name}={count:,}"
                    for name, count in table["city"].value_counts(dropna=False).items()
                )
                + "."
            )
            profile_lines.append(
                f"- Exact duplicate rows: {int(table.duplicated().sum()):,}; UTC-stamped rows ending in `Z`: {int(table['created_at'].astype('string').str.endswith('Z', na=False).sum()):,}."
            )
            profile_lines.append(
                f"- Negative GMV rows: {int(table['gmv'].lt(0).sum()):,}; positive `REFUNDED` records are included in the source status audit."
            )
    profile_lines.extend(
        [
            "",
            "## Interpretation notes",
            "",
            "- The source README identifies app timestamps as IST and legacy POS timestamps as UTC; raw records confirm naive app values and UTC `Z` suffixes for legacy POS.",
            "- City values include documented spelling/case/whitespace aliases; order-city values agree with their store city after normalization.",
            "- Refund transaction IDs end in `-R`; removing this suffix maps them to delivered order IDs. They are negative GMV transaction rows, not additional orders.",
            "- The cost sheet specifies a 22% gross merchandise margin, INR 7 packaging per order, INR 2,300 per night-enabled store-night, and 24 hourly rider rates.",
            "- `questions.md` defines night as 00:00 inclusive to 04:00 exclusive IST and launch as 28 September 2026, 00:00 IST.",
        ]
    )
    pd.DataFrame(dictionary_rows).to_csv(output_dir / "data_dictionary.csv", index=False)
    (output_dir / "data_profiling_report.md").write_text(
        "\n".join(profile_lines) + "\n", encoding="utf-8"
    )
    (output_dir / "schema_relationships.md").write_text(
        """# Schema relationships

```text
customers.customer_id 1 ─── * orders.customer_id
customers.customer_id 1 ─── 0..1 experiment_assignment.customer_id
stores.store_id       1 ─── * orders.store_id
riders.rider_id       1 ─── * orders.rider_id
orders.order_id       1 ─── 0..* refund transactions (refund order_id = parent order_id + \"-R\")
cost_rider_by_hour.hour 1 ─── * estimated delivery-completion hour
stores.store_id       1 ─── * store-night operating-cost calendar rows
```

`customers`, `stores`, `riders`, and `experiment_assignment` are dimension/assignment sources. The `orders` source includes delivered, cancelled, test, and refund transaction rows; the cleaning pipeline separates transaction types before building delivered-order facts. Store-night costs are modeled as a complete store/date fact table so zero-order nights remain in financial totals.

The hourly cost sheet has one rate for each hour of day. No completed-at timestamp is supplied, so rider cost uses order creation IST plus recorded delivered minutes to estimate delivery-completion hour. All keys are checked after excluding source-flagged test orders; unresolved keys remain in the audit rather than being silently dropped.
""",
        encoding="utf-8",
    )
