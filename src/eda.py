from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.transformations import add_ist_time_dimensions


def create_eda_outputs(orders: pd.DataFrame, output_dir: Path) -> dict[str, pd.DataFrame]:
    output_dir.mkdir(parents=True, exist_ok=True)
    frame = orders.copy()
    frame = add_ist_time_dimensions(frame)
    frame["period"] = frame["is_night"].map({True: "Night", False: "Day"})
    frame["aov"] = pd.to_numeric(frame["gmv"], errors="coerce")

    weekly = frame.groupby(["week_start", "period"], as_index=False).agg(
        delivered_orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        customers=("customer_id", "nunique"),
    )
    city = frame.groupby(["city", "period"], as_index=False).agg(
        delivered_orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        customers=("customer_id", "nunique"),
    )
    hourly = frame.groupby("hour_ist", as_index=False).agg(
        delivered_orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        aov=("aov", "mean"),
    )
    delivery = frame.groupby("period", as_index=False).agg(
        delivered_orders=("order_id", "count"),
        on_time_orders=(
            "delivered_minutes",
            lambda values: int(
                (values <= frame.loc[values.index, "promised_minutes"]).sum()
            ),
        ),
        average_delivery_minutes=("delivered_minutes", "mean"),
        aov=("gmv", "mean"),
        refunded_gmv=("refund_gmv", "sum"),
        gmv=("gmv", "sum"),
    )
    delivery["on_time_pct"] = delivery["on_time_orders"] / delivery["delivered_orders"] * 100
    delivery["refund_rate_pct"] = delivery["refunded_gmv"] / delivery["gmv"] * 100
    weekly.to_csv(output_dir / "eda_orders_by_week.csv", index=False)
    city.to_csv(output_dir / "eda_orders_by_city.csv", index=False)
    hourly.to_csv(output_dir / "eda_orders_by_hour.csv", index=False)

    figure, axis = plt.subplots(figsize=(10, 4.5))
    for label, group in weekly.groupby("period"):
        axis.plot(group["week_start"], group["delivered_orders"], marker="o", label=label)
    axis.set(title="Delivered orders by week and period", xlabel="Week starting (IST)", ylabel="Delivered orders")
    axis.tick_params(axis="x", rotation=45)
    axis.legend()
    figure.tight_layout()
    figure.savefig(output_dir / "orders_by_week.png", dpi=140)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(9, 4.5))
    axis.bar(hourly["hour_ist"], hourly["delivered_orders"], color="#167D8D")
    axis.set(title="Delivered orders by order hour (IST)", xlabel="Hour of day (IST)", ylabel="Delivered orders")
    axis.set_xticks(range(24))
    figure.tight_layout()
    figure.savefig(output_dir / "orders_by_hour.png", dpi=140)
    plt.close(figure)

    nightrates = frame.groupby("customer_id")["is_night"].sum()
    night_customer_count = int(nightrates.gt(0).sum())
    night_repeat_rate = (
        float(nightrates[nightrates.gt(0)].ge(2).mean()) if night_customer_count else 0.0
    )
    night = frame.loc[frame["is_night"]]
    day = frame.loc[~frame["is_night"]]
    weekly_pivot = weekly.pivot(index="week_start", columns="period", values="delivered_orders").fillna(0)
    launch_date = pd.Timestamp("2026-09-28")
    pre_launch_night = int(
        frame.loc[
            frame["is_night"] & frame["created_at_ist"].dt.tz_localize(None).lt(launch_date)
        ].shape[0]
    )
    post_launch_night = int(
        frame.loc[
            frame["is_night"] & frame["created_at_ist"].dt.tz_localize(None).ge(launch_date)
        ].shape[0]
    )
    insights = f"""# Exploratory data analysis

## Demand and customer patterns

- The cleaned delivered-order population contains {len(frame):,} orders from {frame['created_at_ist'].min().date()} through {frame['created_at_ist'].max().date()} IST.
- There are {int(frame['city'].nunique())} normalized cities and {int(frame['customer_id'].nunique()):,} distinct customers with delivered orders.
- Night orders (00:00-04:00 IST) total {len(night):,}; day orders total {len(day):,}.
- Night AOV is INR {night['gmv'].mean():,.2f}; day AOV is INR {day['gmv'].mean():,.2f}.
- Of {night_customer_count:,} customers with at least one night order, {night_repeat_rate:.1%} placed at least two night orders.
- Delivered night orders before the 28 September launch date: {pre_launch_night:,}; on/after launch: {post_launch_night:,}. Pre-launch 00:00-04:00 orders are included in historical behavior but do not imply the launched night-delivery service was operating.

## City and delivery quality

{city.to_markdown(index=False, floatfmt=".2f")}

{delivery.to_markdown(index=False, floatfmt=".2f")}

## Weekly pattern

{weekly_pivot.to_markdown(floatfmt=".0f")}

## Interpretation

The day/night comparison is descriptive. Customers who place night orders may differ from other customers, and the observed weekly changes combine calendar effects, service launch, and changing cohorts. The randomized assignment analysis is used separately for causal estimates of free delivery.

See `eda_orders_by_week.csv`, `eda_orders_by_city.csv`, `eda_orders_by_hour.csv`, and the two chart images for the underlying aggregates.
"""
    (output_dir / "eda_insights.md").write_text(insights, encoding="utf-8")
    return {
        "weekly": weekly,
        "city": city,
        "hourly": hourly,
        "delivery": delivery,
    }
