from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.transformations import add_ist_time_dimensions


FINANCIAL_COLUMNS = [
    "orders",
    "gmv",
    "discounts",
    "refunds",
    "net_gmv",
    "net_revenue",
    "rider_cost",
    "packaging_cost",
    "store_night_cost",
    "contribution_margin",
]


def _financial_group(
    frame: pd.DataFrame, dimensions: list[str], *, count_col: str = "order_id"
) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=dimensions + FINANCIAL_COLUMNS + ["cm_per_order"])
    grouped = frame.groupby(dimensions, dropna=False, as_index=False).agg(
        orders=(count_col, "count"),
        gmv=("gmv", "sum"),
        discounts=("discount", "sum"),
        refunds=("refund_gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        store_night_cost=("allocated_store_night_cost", "sum"),
        contribution_margin=("contribution_margin", "sum"),
    )
    grouped["cm_per_order"] = grouped["contribution_margin"].div(
        grouped["orders"].replace(0, np.nan)
    )
    return grouped


def calculate_unit_economics(
    orders: pd.DataFrame,
    stores: pd.DataFrame,
    rider_rates: pd.DataFrame,
    cost_sheet: dict[str, Any],
    launch_date: pd.Timestamp,
) -> dict[str, pd.DataFrame | dict[str, Any]]:
    frame = orders.copy()
    frame["created_at_ist"] = pd.to_datetime(frame["created_at_ist"], errors="coerce")
    if frame["created_at_ist"].dt.tz is None:
        frame["created_at_ist"] = frame["created_at_ist"].dt.tz_localize("Asia/Kolkata")
    frame = add_ist_time_dimensions(frame)
    frame["period"] = np.where(frame["is_night"], "Night", "Day")
    frame["hour_band"] = np.where(frame["is_night"], "Night (00:00-04:00)", "Day (04:00-24:00)")
    frame["delivered_at_ist"] = frame["created_at_ist"] + pd.to_timedelta(
        pd.to_numeric(frame["delivered_minutes"], errors="coerce").fillna(0), unit="m"
    )
    frame["delivery_hour_ist"] = frame["delivered_at_ist"].dt.hour

    rates = rider_rates.copy()
    rates["hour"] = pd.to_numeric(rates["hour"], errors="raise").astype(int)
    rates["rider_cost_per_order"] = pd.to_numeric(
        rates["rider_cost_per_order"], errors="raise"
    )
    if rates["hour"].duplicated().any() or set(rates["hour"]) != set(range(24)):
        raise ValueError("Rider cost sheet must contain exactly one row for each hour 0-23.")
    frame = frame.merge(
        rates.rename(columns={"hour": "delivery_hour_ist"}),
        on="delivery_hour_ist",
        how="left",
        validate="many_to_one",
    )
    if frame["rider_cost_per_order"].isna().any():
        raise ValueError("At least one delivered order has no matching hourly rider rate.")

    store_calendar = stores.loc[stores["night_enabled"].astype(bool), ["store_id", "city"]].copy()
    store_calendar["city"] = store_calendar["city"].astype("string")
    last_date = frame["created_at_ist"].max().date()
    nights = pd.date_range(
        start=launch_date.date(), end=last_date, freq="D"
    ).strftime("%Y-%m-%d")
    calendar = store_calendar.assign(_join=1).merge(
        pd.DataFrame({"night_date": nights, "_join": 1}), on="_join", how="inner"
    ).drop(columns="_join")
    night_cost = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    calendar["store_night_cost"] = night_cost
    calendar["night_date"] = calendar["night_date"].astype(str)

    night_orders = frame.loc[
        frame["is_night"] & frame["created_at_ist"].ge(launch_date)
    ].groupby(["store_id", "created_date_ist"], as_index=False).agg(
        night_orders=("order_id", "count")
    )
    reconciliation = calendar.merge(
        night_orders,
        left_on=["store_id", "night_date"],
        right_on=["store_id", "created_date_ist"],
        how="left",
        validate="one_to_one",
    ).drop(columns="created_date_ist")
    reconciliation["night_orders"] = reconciliation["night_orders"].fillna(0).astype(int)
    reconciliation["allocated_cost_per_order"] = np.where(
        reconciliation["night_orders"].gt(0),
        reconciliation["store_night_cost"] / reconciliation["night_orders"],
        0.0,
    )
    reconciliation["allocated_store_night_cost"] = np.where(
        reconciliation["night_orders"].gt(0),
        reconciliation["store_night_cost"],
        0.0,
    )
    reconciliation["unallocated_zero_order_cost"] = np.where(
        reconciliation["night_orders"].eq(0),
        reconciliation["store_night_cost"],
        0.0,
    )

    allocation = reconciliation[
        [
            "store_id",
            "night_date",
            "allocated_cost_per_order",
            "night_orders",
            "unallocated_zero_order_cost",
        ]
    ]
    frame = frame.merge(
        allocation,
        left_on=["store_id", "created_date_ist"],
        right_on=["store_id", "night_date"],
        how="left",
        validate="many_to_one",
    )
    frame["allocated_store_night_cost"] = np.where(
        frame["is_night"] & frame["created_at_ist"].ge(launch_date),
        frame["allocated_cost_per_order"].fillna(0),
        0.0,
    )
    frame["allocated_store_night_cost"] = frame["allocated_store_night_cost"].astype(float)
    frame["rider_cost"] = frame["rider_cost_per_order"].astype(float)
    frame["packaging_cost"] = float(cost_sheet["packaging_cost_per_order"])
    frame["gmv"] = pd.to_numeric(frame["gmv"], errors="raise")
    frame["discount"] = pd.to_numeric(frame["discount"], errors="raise")
    frame["refund_gmv"] = pd.to_numeric(frame["refund_gmv"], errors="raise")
    margin_rate = float(cost_sheet["gross_margin_on_goods"])
    frame["net_gmv"] = frame["gmv"] - frame["refund_gmv"]
    frame["net_revenue"] = (
        margin_rate * (frame["gmv"] - frame["discount"] - frame["refund_gmv"])
        + pd.to_numeric(frame["delivery_fee"], errors="raise")
    )
    frame["contribution_margin"] = (
        frame["net_revenue"]
        - frame["rider_cost"]
        - frame["packaging_cost"]
        - frame["allocated_store_night_cost"]
    )
    frame["since_launch"] = frame["created_at_ist"].ge(launch_date)

    order_city = _financial_group(frame, ["city", "hour_band"])
    empty_costs = reconciliation.loc[
        reconciliation["night_orders"].eq(0)
    ].groupby("city", as_index=False).agg(
        store_night_cost=("unallocated_zero_order_cost", "sum")
    )
    if not empty_costs.empty:
        empty_costs["hour_band"] = "Night fixed cost (no orders)"
        empty_costs["orders"] = 0
        for column in [
            "gmv",
            "discounts",
            "refunds",
            "net_gmv",
            "net_revenue",
            "rider_cost",
            "packaging_cost",
            "contribution_margin",
        ]:
            empty_costs[column] = 0.0
        empty_costs["contribution_margin"] = -empty_costs["store_night_cost"]
        empty_costs["cm_per_order"] = np.nan
        order_city = pd.concat(
            [order_city, empty_costs[order_city.columns]], ignore_index=True
        )

    order_hour = _financial_group(frame, ["city", "hour_ist"])
    if not empty_costs.empty:
        empty_hour = empty_costs.copy()
        empty_hour["hour_ist"] = -1
        empty_hour["orders"] = 0
        empty_hour["contribution_margin"] = -empty_hour["store_night_cost"]
        order_hour = pd.concat(
            [order_hour, empty_hour[order_hour.columns]], ignore_index=True
        )

    postlaunch = frame.loc[frame["since_launch"]].copy()
    period_totals = _financial_group(postlaunch, ["period"])
    zero_cost_total = float(reconciliation["unallocated_zero_order_cost"].sum())
    night_total_cost = float(reconciliation["store_night_cost"].sum())
    night_mask = period_totals["period"].eq("Night")
    period_totals.loc[night_mask, "store_night_cost"] += zero_cost_total
    period_totals.loc[night_mask, "contribution_margin"] -= zero_cost_total
    period_totals["cm_per_order"] = period_totals["contribution_margin"].div(
        period_totals["orders"].replace(0, np.nan)
    )
    period_totals["store_night_cost_total_calendar"] = np.where(
        period_totals["period"].eq("Night"), night_total_cost, 0.0
    )

    city_totals = _financial_group(postlaunch, ["city", "period"])
    city_zero = reconciliation.loc[
        reconciliation["night_orders"].eq(0)
    ].groupby("city", as_index=False).agg(
        zero_order_cost=("unallocated_zero_order_cost", "sum")
    )
    city_totals = city_totals.merge(city_zero, on="city", how="left")
    city_totals["zero_order_cost"] = city_totals["zero_order_cost"].fillna(0.0)
    is_night_city = city_totals["period"].eq("Night")
    city_totals.loc[is_night_city, "store_night_cost"] += city_totals.loc[
        is_night_city, "zero_order_cost"
    ]
    city_totals.loc[is_night_city, "contribution_margin"] -= city_totals.loc[
        is_night_city, "zero_order_cost"
    ]
    city_totals["cm_per_order"] = city_totals["contribution_margin"].div(
        city_totals["orders"].replace(0, np.nan)
    )

    summary = {
        "gross_margin_on_goods": margin_rate,
        "packaging_cost_per_order_inr": float(cost_sheet["packaging_cost_per_order"]),
        "night_store_cost_per_store_per_night_inr": night_cost,
        "cost_calendar_start_ist": str(launch_date.date()),
        "cost_calendar_end_ist": str(last_date),
        "store_nights_in_calendar": int(len(reconciliation)),
        "night_enabled_stores": int(len(store_calendar)),
        "store_night_cost_total_inr": night_total_cost,
        "store_night_cost_on_zero_order_nights_inr": zero_cost_total,
        "rider_hour_basis": "IST hour of estimated delivery completion (created_at_ist + delivered_minutes); no completed-at timestamp is supplied.",
        "revenue_definition": "0.22 * (GMV - discount - refunded GMV) + delivery fee, following cost_sheet.json; net GMV is separately reported as GMV - refunds.",
        "fixed_cost_allocation": "Each store-night fixed cost is split evenly over that store's delivered night orders. Zero-order store-nights remain as an unallocated cost and are deducted from night totals.",
    }
    return {
        "orders": frame,
        "store_night_reconciliation": reconciliation,
        "by_city_hour_band": order_city,
        "by_city_hour": order_hour,
        "by_period": period_totals,
        "by_city_period": city_totals,
        "summary": summary,
    }


def write_unit_economics_outputs(result: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    result["by_city_hour_band"].to_csv(output_dir / "unit_economics_by_city.csv", index=False)
    result["by_city_hour"].to_csv(output_dir / "unit_economics_by_hour.csv", index=False)
    result["by_city_period"].to_csv(output_dir / "unit_economics_by_city_period.csv", index=False)
    result["by_period"].to_csv(output_dir / "unit_economics_by_period.csv", index=False)
    result["store_night_reconciliation"].to_csv(
        output_dir / "store_night_cost_reconciliation.csv", index=False
    )
    private = result["orders"].copy()
    private["created_at_ist"] = private["created_at_ist"].astype(str)
    private.to_csv(output_dir / "dashboard_orders_private.csv", index=False)

    period = result["by_period"].set_index("period")
    lines = [
        "# Unit economics summary",
        "",
        "## Financial waterfall and contribution",
        "",
        "| Period | Delivered orders | GMV (INR) | Discounts (INR) | Refunds (INR) | Net revenue (INR) | Rider (INR) | Packaging (INR) | Store-night cost (INR) | Contribution margin (INR) | CM/order (INR) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("Night", "Day"):
        if name not in period.index:
            continue
        row = period.loc[name]
        lines.append(
            "| {} | {} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} |".format(
                name,
                int(row["orders"]),
                row["gmv"],
                row["discounts"],
                row["refunds"],
                row["net_revenue"],
                row["rider_cost"],
                row["packaging_cost"],
                row["store_night_cost"],
                row["contribution_margin"],
                row["cm_per_order"],
            )
        )
    lines.extend(
        [
            "",
            "## Method",
            "",
            f"- Gross merchandise margin: {result['summary']['gross_margin_on_goods']:.0%} of GMV after discounts and linked refunds.",
            "- Source-defined net revenue: gross merchandise margin plus delivery fees. Refunds reduce the merchandise margin; delivery fees are not reversed because the source does not identify fee refunds.",
            "- Rider cost uses the hourly rate for estimated delivery-completion hour (order time plus delivered minutes); the dataset has no completed-at timestamp.",
            "- Packaging is charged per delivered order.",
            f"- The complete store-night calendar includes {result['summary']['store_nights_in_calendar']} store-nights and totals INR {result['summary']['store_night_cost_total_inr']:,.2f}.",
            f"- Zero-order store-night cost of INR {result['summary']['store_night_cost_on_zero_order_nights_inr']:,.2f} is retained in Night contribution and not assigned to a fictitious order.",
            "- The source accounting formula differs from a simple GMV waterfall. Net GMV (GMV minus refunds) is reported separately; contribution uses the dataset's 22% merchandise margin definition.",
            "",
            "## City performance",
            "",
            "The accompanying `unit_economics_by_city_period.csv` ranks city/period contribution. Night city CM/order includes that city's zero-order store-night costs.",
        ]
    )
    (output_dir / "unit_economics_summary.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
