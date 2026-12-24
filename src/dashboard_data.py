from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def create_dashboard_aggregates(
    unit: dict[str, Any],
    experiment: dict[str, Any],
    cleaned: dict[str, Any],
    eda: dict[str, pd.DataFrame],
    answers: pd.DataFrame,
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    assignments = cleaned["assignments"][["customer_id", "experiment_group"]]
    orders = unit["orders"].copy()
    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"], errors="coerce")
    orders["experiment_group"] = orders["customer_id"].map(
        assignments.set_index("customer_id")["experiment_group"]
    ).fillna("unassigned")
    orders["hour_band"] = np.select(
        [
            orders["hour_ist"].lt(4),
            orders["hour_ist"].lt(10),
            orders["hour_ist"].lt(17),
        ],
        ["Night (00:00-04:00)", "Morning (04:00-10:00)", "Daytime (10:00-17:00)"],
        default="Evening (17:00-24:00)",
    )
    orders["on_time_orders"] = orders["delivered_minutes"].le(
        orders["promised_minutes"]
    ).astype(int)
    dimensions = [
        "city",
        "store_id",
        "week_start",
        "period",
        "hour_band",
        "hour_ist",
        "experiment_group",
    ]
    aggregated = orders.groupby(dimensions, as_index=False, dropna=False).agg(
        delivered_orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        discounts=("discount", "sum"),
        refunds=("refund_gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        store_night_cost=("allocated_store_night_cost", "sum"),
        contribution_margin=("contribution_margin", "sum"),
        on_time_orders=("on_time_orders", "sum"),
    )

    reconciliation = unit["store_night_reconciliation"].copy()
    empty = reconciliation.loc[
        reconciliation["night_orders"].eq(0)
    ].copy()
    if not empty.empty:
        empty["week_start"] = (
            pd.to_datetime(empty["night_date"])
            .dt.to_period("W-SUN")
            .dt.start_time.dt.strftime("%Y-%m-%d")
        )
        empty_cost = empty.groupby(
            ["city", "store_id", "week_start"], as_index=False
        ).agg(unallocated_zero_order_cost=("unallocated_zero_order_cost", "sum"))
        active_night = orders.loc[
            orders["is_night"] & orders["since_launch"]
        ].groupby(
            ["city", "store_id", "week_start", "hour_ist", "experiment_group"],
            as_index=False,
        ).size()
        active_night["period"] = "Night"
        active_night["hour_band"] = "Night (00:00-04:00)"
        active_night["weight"] = active_night["size"] / active_night.groupby(
            ["city", "store_id", "week_start"]
        )["size"].transform("sum")
        fixed = empty_cost.merge(
            active_night,
            on=["city", "store_id", "week_start"],
            how="left",
        )
        fixed["weight"] = fixed["weight"].fillna(1.0)
        fixed["experiment_group"] = fixed["experiment_group"].fillna("shared fixed")
        fixed["hour_ist"] = fixed["hour_ist"].fillna(-1).astype(int)
        fixed["hour_band"] = fixed["hour_band"].fillna("Night (00:00-04:00)")
        fixed["fixed_cost_allocation"] = (
            fixed["unallocated_zero_order_cost"] * fixed["weight"]
        )
        synthetic = fixed[
            dimensions + ["fixed_cost_allocation"]
        ].rename(columns={"fixed_cost_allocation": "store_night_cost"})
        synthetic["delivered_orders"] = 0
        for column in [
            "gmv",
            "discounts",
            "refunds",
            "net_gmv",
            "net_revenue",
            "rider_cost",
            "packaging_cost",
            "on_time_orders",
        ]:
            synthetic[column] = 0.0
        synthetic["contribution_margin"] = -synthetic["store_night_cost"]
        synthetic = synthetic[aggregated.columns]
        aggregated = pd.concat([aggregated, synthetic], ignore_index=True)

    aggregated["average_order_value"] = aggregated["gmv"].div(
        aggregated["delivered_orders"].replace(0, np.nan)
    )
    aggregated["on_time_pct"] = aggregated["on_time_orders"].div(
        aggregated["delivered_orders"].replace(0, np.nan)
    ) * 100
    aggregated.to_csv(output_dir / "dashboard_orders_aggregate.csv", index=False)
    private_orders = orders.copy()
    private_orders["created_at_ist"] = private_orders["created_at_ist"].astype(str)
    private_orders.to_csv(output_dir / "dashboard_orders_private.csv", index=False)

    users = experiment["assignment_users"].copy()
    users["customer_segment"] = np.select(
        [users["night_orders"].eq(0), users["night_orders"].eq(1)],
        ["No night orders", "One night order"],
        default="Repeat night customer",
    )
    users["day_behavior"] = np.where(
        users["day_orders"].gt(0), "Also orders by day", "No day orders"
    )
    customer_aggregate = users.groupby(
        ["city", "experiment_group", "customer_segment", "day_behavior"],
        as_index=False,
    ).agg(
        assigned_users=("night_orders", "size"),
        average_night_orders=("night_orders", "mean"),
        average_day_orders=("day_orders", "mean"),
        average_total_orders=("total_orders", "mean"),
        average_customer_gmv=("gmv", "mean"),
    )
    customer_aggregate.to_csv(
        output_dir / "dashboard_customer_segments.csv", index=False
    )
    experiment["metrics"].to_csv(
        output_dir / "dashboard_experiment_metrics.csv", index=False
    )
    experiment["confidence_intervals"].to_csv(
        output_dir / "dashboard_experiment_confidence_intervals.csv", index=False
    )
    experiment["weekly_trends"].to_csv(
        output_dir / "dashboard_experiment_weekly_trends.csv", index=False
    )
    assigned_users = experiment["assignment_users"]
    city_experiment = assigned_users.groupby(
        ["city", "experiment_group"], as_index=False
    ).agg(
        assigned_users=("customer_id", "size"),
        night_converters=("night_converter", "sum"),
        night_orders=("night_orders", "sum"),
        total_orders=("total_orders", "sum"),
        day_orders=("day_orders", "sum"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        contribution_margin=("contribution_margin", "sum"),
    )
    city_experiment["night_order_conversion_rate"] = (
        city_experiment["night_converters"] / city_experiment["assigned_users"]
    )
    city_experiment["night_orders_per_assigned_user"] = (
        city_experiment["night_orders"] / city_experiment["assigned_users"]
    )
    city_experiment["gmv_per_assigned_user_inr"] = (
        city_experiment["gmv"] / city_experiment["assigned_users"]
    )
    city_experiment["contribution_margin_per_assigned_user_inr"] = (
        city_experiment["contribution_margin"] / city_experiment["assigned_users"]
    )
    city_experiment.to_csv(
        output_dir / "dashboard_experiment_city_metrics.csv", index=False
    )
    city_assignment = cleaned["assignments"].merge(
        cleaned["customers"][["customer_id", "city"]],
        on="customer_id",
        how="left",
        validate="one_to_one",
    )
    city_denominators = city_assignment.groupby(
        ["city", "experiment_group"]
    ).size().rename("assigned_users")
    order_weeks = orders.loc[
        orders["is_night"] & orders["since_launch"]
    ].groupby(
        ["city", "week_start", "experiment_group"], as_index=False
    ).agg(night_orders=("order_id", "count"))
    order_weeks = order_weeks.merge(
        city_denominators.reset_index(),
        on=["city", "experiment_group"],
        how="left",
        validate="many_to_one",
    )
    order_weeks["night_orders_per_assigned_user"] = (
        order_weeks["night_orders"] / order_weeks["assigned_users"]
    )
    order_weeks.to_csv(
        output_dir / "dashboard_experiment_city_weekly.csv", index=False
    )
    experiment["randomization_balance"].to_csv(
        output_dir / "dashboard_randomization_balance.csv", index=False
    )
    unit["by_period"].to_csv(output_dir / "dashboard_unit_economics_period.csv", index=False)
    unit["by_city_period"].to_csv(
        output_dir / "dashboard_unit_economics_city.csv", index=False
    )
    unit["by_city_hour"].to_csv(
        output_dir / "dashboard_unit_economics_hour.csv", index=False
    )
    unit["store_night_reconciliation"].to_csv(
        output_dir / "dashboard_store_night_reconciliation.csv", index=False
    )
    eda["weekly"].to_csv(output_dir / "dashboard_weekly.csv", index=False)
    eda["city"].to_csv(output_dir / "dashboard_city.csv", index=False)
    eda["hourly"].to_csv(output_dir / "dashboard_hourly.csv", index=False)
    cleaned["audit"].to_csv(output_dir / "dashboard_data_quality.csv", index=False)
    answers[
        ["question_id", "business_question", "answer"]
    ].to_csv(output_dir / "dashboard_business_answers.csv", index=False)


def load_dashboard_data(output_dir: Path) -> dict[str, pd.DataFrame]:
    names = [
        "dashboard_orders_aggregate",
        "dashboard_customer_segments",
        "dashboard_experiment_metrics",
        "dashboard_experiment_confidence_intervals",
        "dashboard_experiment_weekly_trends",
        "dashboard_experiment_city_metrics",
        "dashboard_experiment_city_weekly",
        "dashboard_randomization_balance",
        "dashboard_unit_economics_period",
        "dashboard_unit_economics_city",
        "dashboard_unit_economics_hour",
        "dashboard_store_night_reconciliation",
        "dashboard_weekly",
        "dashboard_city",
        "dashboard_hourly",
        "dashboard_data_quality",
        "dashboard_business_answers",
    ]
    missing = [name for name in names if not (output_dir / f"{name}.csv").is_file()]
    if missing:
        raise FileNotFoundError(
            "Dashboard aggregates are missing: "
            + ", ".join(missing)
            + ". Run `python -m src.run_pipeline` first."
        )
    return {
        name.removeprefix("dashboard_"): pd.read_csv(output_dir / f"{name}.csv")
        for name in names
    }
