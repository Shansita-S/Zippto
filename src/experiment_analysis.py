from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from src.transformations import add_ist_time_dimensions


GROUP_TREATMENT = "free_delivery"
GROUP_CONTROL = "control"


def _smd(binary_or_numeric_t: np.ndarray, binary_or_numeric_c: np.ndarray) -> float:
    t = np.asarray(binary_or_numeric_t, dtype=float)
    c = np.asarray(binary_or_numeric_c, dtype=float)
    t = t[np.isfinite(t)]
    c = c[np.isfinite(c)]
    if not len(t) or not len(c):
        return np.nan
    pooled = np.sqrt((np.var(t, ddof=1) + np.var(c, ddof=1)) / 2)
    if pooled == 0:
        return 0.0 if np.mean(t) == np.mean(c) else np.inf
    return float((np.mean(t) - np.mean(c)) / pooled)


def _bootstrap_difference(
    treatment: np.ndarray,
    control: np.ndarray,
    *,
    rng: np.random.Generator,
    iterations: int = 1000,
) -> tuple[float, float]:
    draws = np.empty(iterations, dtype=float)
    for i in range(iterations):
        t = rng.choice(treatment, size=len(treatment), replace=True)
        c = rng.choice(control, size=len(control), replace=True)
        draws[i] = np.mean(t) - np.mean(c)
    lower, upper = np.quantile(draws, [0.025, 0.975])
    return float(lower), float(upper)


def analyze_experiment(
    orders: pd.DataFrame,
    customers: pd.DataFrame,
    assignments: pd.DataFrame,
    launch_date: pd.Timestamp,
    *,
    zero_order_store_cost: float,
    bootstrap_iterations: int = 1000,
) -> dict[str, pd.DataFrame | dict[str, Any]]:
    assignment = assignments.merge(
        customers[["customer_id", "city", "signup_date"]],
        on="customer_id",
        how="left",
        validate="one_to_one",
    ).copy()
    assignment["experiment_group"] = assignment["experiment_group"].astype("string").str.strip()
    assignment["signup_date"] = pd.to_datetime(assignment["signup_date"], errors="coerce")
    launch_naive = launch_date.tz_localize(None)
    assignment["customer_tenure_days"] = (
        launch_naive - assignment["signup_date"]
    ).dt.days
    assignment["assigned_at"] = pd.to_datetime(assignment["assigned_at"], errors="coerce")

    frame = add_ist_time_dimensions(orders)
    pre = frame.loc[frame["created_at_ist"].lt(launch_date)].groupby(
        "customer_id", as_index=False
    ).agg(
        pre_orders=("order_id", "count"),
        pre_gmv=("gmv", "sum"),
        pre_night_orders=("is_night", "sum"),
    )
    assignment = assignment.merge(pre, on="customer_id", how="left", validate="one_to_one")
    assignment[["pre_orders", "pre_gmv", "pre_night_orders"]] = assignment[
        ["pre_orders", "pre_gmv", "pre_night_orders"]
    ].fillna(0)

    treatment = assignment.loc[
        assignment["experiment_group"].eq(GROUP_TREATMENT), "customer_id"
    ]
    control = assignment.loc[
        assignment["experiment_group"].eq(GROUP_CONTROL), "customer_id"
    ]
    balance_rows: list[dict[str, Any]] = []
    for feature in ["customer_tenure_days", "pre_orders", "pre_gmv", "pre_night_orders"]:
        t_values = assignment.loc[
            assignment["experiment_group"].eq(GROUP_TREATMENT), feature
        ].to_numpy(dtype=float)
        c_values = assignment.loc[
            assignment["experiment_group"].eq(GROUP_CONTROL), feature
        ].to_numpy(dtype=float)
        balance_rows.append(
            {
                "feature": feature,
                "treatment_mean": float(np.nanmean(t_values)),
                "control_mean": float(np.nanmean(c_values)),
                "standardized_mean_difference": _smd(t_values, c_values),
                "p_value": float(
                    1.0
                    if (
                        np.all(t_values == t_values[0])
                        and np.all(c_values == c_values[0])
                        and t_values[0] == c_values[0]
                    )
                    else stats.ttest_ind(
                        t_values, c_values, equal_var=False, nan_policy="omit"
                    ).pvalue
                ),
            }
        )
    for city in sorted(assignment["city"].dropna().unique()):
        treatment_city = assignment["experiment_group"].eq(GROUP_TREATMENT) & assignment[
            "city"
        ].eq(city)
        control_city = assignment["experiment_group"].eq(GROUP_CONTROL) & assignment[
            "city"
        ].eq(city)
        t_count = int(treatment_city.sum())
        c_count = int(control_city.sum())
        table = [
            [t_count, int(assignment["experiment_group"].eq(GROUP_TREATMENT).sum()) - t_count],
            [c_count, int(assignment["experiment_group"].eq(GROUP_CONTROL).sum()) - c_count],
        ]
        balance_rows.append(
            {
                "feature": f"city={city}",
                "treatment_mean": float(treatment_city.mean()),
                "control_mean": float(control_city.mean()),
                "standardized_mean_difference": _smd(
                    treatment_city.to_numpy(), control_city.to_numpy()
                ),
                "p_value": float(
                    stats.fisher_exact(table).pvalue
                    if any(value == 0 for row in table for value in row)
                    else stats.chi2_contingency(table, correction=False).pvalue
                ),
            }
        )
    balance = pd.DataFrame(balance_rows)

    launched = frame.loc[frame["created_at_ist"].ge(launch_date)].copy()
    joined = launched.merge(
        assignment[["customer_id", "experiment_group", "city"]],
        on="customer_id",
        how="inner",
        suffixes=("", "_assigned"),
        validate="many_to_one",
    )
    per_user_orders = joined.groupby("customer_id", as_index=False).agg(
        night_orders=("is_night", "sum"),
        total_orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        order_contribution_margin=("contribution_margin", "sum"),
        night_order_gmv=("gmv", lambda s: float(s[joined.loc[s.index, "is_night"]].sum())),
        night_order_count=("is_night", "sum"),
    )
    per_user = assignment[
        ["customer_id", "experiment_group", "city"]
    ].merge(per_user_orders, on="customer_id", how="left", validate="one_to_one")
    order_columns = [
        "night_orders",
        "total_orders",
        "gmv",
        "net_gmv",
        "net_revenue",
        "order_contribution_margin",
        "night_order_gmv",
        "night_order_count",
    ]
    per_user[order_columns] = per_user[order_columns].fillna(0)
    night_cost_per_assigned_user = float(zero_order_store_cost) / max(len(per_user), 1)
    per_user["contribution_margin"] = (
        per_user["order_contribution_margin"] - night_cost_per_assigned_user
    )
    per_user["day_orders"] = per_user["total_orders"] - per_user["night_orders"]
    per_user["night_converter"] = per_user["night_orders"].gt(0)
    per_user["night_repeat_customer"] = per_user["night_orders"].ge(2)
    per_user["customer_aov"] = per_user["gmv"].div(
        per_user["total_orders"].replace(0, np.nan)
    )

    metrics_rows: list[dict[str, Any]] = []
    group_sizes = per_user["experiment_group"].value_counts()
    group_metrics: dict[str, dict[str, float]] = {}
    for group in [GROUP_TREATMENT, GROUP_CONTROL]:
        users = per_user.loc[per_user["experiment_group"].eq(group)]
        converted = users["night_converter"]
        group_metrics[group] = {
            "assigned_users": int(len(users)),
            "night_orders": float(users["night_orders"].sum()),
            "night_orders_per_assigned_user": float(users["night_orders"].mean()),
        }
        metrics_rows.append(
            {
                "experiment_group": group,
                "assigned_users": int(len(users)),
                "night_order_conversion_rate": float(converted.mean()),
                "night_orders_per_assigned_user": float(users["night_orders"].mean()),
                "total_orders_per_assigned_user": float(users["total_orders"].mean()),
                "day_orders_per_assigned_user": float(users["day_orders"].mean()),
                "average_order_value_inr": float(
                    users["gmv"].sum() / users["total_orders"].sum()
                    if users["total_orders"].sum()
                    else np.nan
                ),
                "gmv_per_assigned_user_inr": float(users["gmv"].mean()),
                "net_gmv_per_assigned_user_inr": float(users["net_gmv"].mean()),
                "net_revenue_per_assigned_user_inr": float(users["net_revenue"].mean()),
                "contribution_margin_per_assigned_user_inr": float(
                    users["contribution_margin"].mean()
                ),
                "night_repeat_rate_among_night_customers": float(
                    users.loc[users["night_orders"].gt(0), "night_repeat_customer"].mean()
                )
                if users["night_orders"].gt(0).any()
                else np.nan,
            }
        )
    metrics = pd.DataFrame(metrics_rows)

    rng = np.random.default_rng(20261224)
    ci_rows: list[dict[str, Any]] = []
    treatment_users = per_user.loc[per_user["experiment_group"].eq(GROUP_TREATMENT)]
    control_users = per_user.loc[per_user["experiment_group"].eq(GROUP_CONTROL)]
    t_success = int(treatment_users["night_converter"].sum())
    c_success = int(control_users["night_converter"].sum())
    t_n, c_n = len(treatment_users), len(control_users)
    t_rate, c_rate = t_success / t_n, c_success / c_n
    difference = t_rate - c_rate
    confidence_standard_error = np.sqrt(
        t_rate * (1 - t_rate) / t_n + c_rate * (1 - c_rate) / c_n
    )
    pooled_rate = (t_success + c_success) / (t_n + c_n)
    test_standard_error = np.sqrt(
        pooled_rate * (1 - pooled_rate) * (1 / t_n + 1 / c_n)
    )
    z_stat = difference / test_standard_error if test_standard_error else 0.0
    ci_rows.append(
        {
            "metric": "night_order_conversion_rate",
            "treatment_mean": t_rate,
            "control_mean": c_rate,
            "absolute_difference": difference,
            "relative_lift_pct": (difference / c_rate * 100) if c_rate else np.nan,
            "ci_95_lower": difference - 1.96 * confidence_standard_error,
            "ci_95_upper": difference + 1.96 * confidence_standard_error,
            "p_value": float(2 * stats.norm.sf(abs(z_stat))),
            "test": "two-proportion z-test; assigned users are the analysis unit",
        }
    )

    continuous = [
        ("night_orders_per_assigned_user", "night_orders"),
        ("total_orders_per_assigned_user", "total_orders"),
        ("day_orders_per_assigned_user", "day_orders"),
        ("gmv_per_assigned_user_inr", "gmv"),
        ("net_revenue_per_assigned_user_inr", "net_revenue"),
        ("contribution_margin_per_assigned_user_inr", "contribution_margin"),
    ]
    for metric_name, column in continuous:
        t = treatment_users[column].to_numpy(dtype=float)
        c = control_users[column].to_numpy(dtype=float)
        test = stats.ttest_ind(t, c, equal_var=False, nan_policy="omit")
        ci_low, ci_high = _bootstrap_difference(
            t, c, rng=rng, iterations=bootstrap_iterations
        )
        c_mean, t_mean = float(np.mean(c)), float(np.mean(t))
        diff = t_mean - c_mean
        ci_rows.append(
            {
                "metric": metric_name,
                "treatment_mean": t_mean,
                "control_mean": c_mean,
                "absolute_difference": diff,
                "relative_lift_pct": diff / c_mean * 100 if c_mean else np.nan,
                "ci_95_lower": ci_low,
                "ci_95_upper": ci_high,
                "p_value": float(test.pvalue),
                "test": f"Welch t-test and {bootstrap_iterations}-replicate customer-level bootstrap CI",
            }
        )
    confidence = pd.DataFrame(ci_rows)

    weekly_rows: list[dict[str, Any]] = []
    if not joined.empty:
        weekly = joined.groupby(["week_start", "experiment_group"], as_index=False).agg(
            night_orders=("is_night", "sum"),
            total_orders=("order_id", "count"),
        )
        denominator = assignment.groupby("experiment_group").size().rename("assigned_users")
        weekly = weekly.merge(denominator, on="experiment_group", validate="many_to_one")
        weekly["night_orders_per_assigned_user"] = (
            weekly["night_orders"] / weekly["assigned_users"]
        )
        weekly["night_order_conversion_rate"] = np.nan
        user_week = joined.loc[joined["is_night"]].groupby(
            ["week_start", "experiment_group", "customer_id"], as_index=False
        ).size()
        converts = user_week.groupby(["week_start", "experiment_group"]).size().rename(
            "night_converters"
        )
        weekly = weekly.merge(
            converts, on=["week_start", "experiment_group"], how="left"
        )
        weekly["night_order_conversion_rate"] = (
            weekly["night_converters"].fillna(0) / weekly["assigned_users"]
        )
        weekly_rows = weekly.to_dict(orient="records")
    weekly_trends = pd.DataFrame(weekly_rows)
    trend_summary = {}
    if not weekly_trends.empty:
        trend_pivot = weekly_trends.pivot(
            index="week_start",
            columns="experiment_group",
            values="night_orders_per_assigned_user",
        ).sort_index()
        if GROUP_TREATMENT in trend_pivot and GROUP_CONTROL in trend_pivot:
            first_lift = (
                trend_pivot.iloc[0][GROUP_TREATMENT]
                / trend_pivot.iloc[0][GROUP_CONTROL]
                - 1
            ) * 100
            last_lift = (
                trend_pivot.iloc[-1][GROUP_TREATMENT]
                / trend_pivot.iloc[-1][GROUP_CONTROL]
                - 1
            ) * 100
            trend_summary = {
                "first_week": str(trend_pivot.index[0]),
                "first_week_treatment_rate": float(trend_pivot.iloc[0][GROUP_TREATMENT]),
                "first_week_control_rate": float(trend_pivot.iloc[0][GROUP_CONTROL]),
                "first_week_lift_pct": float(first_lift),
                "last_week": str(trend_pivot.index[-1]),
                "last_week_treatment_rate": float(trend_pivot.iloc[-1][GROUP_TREATMENT]),
                "last_week_control_rate": float(trend_pivot.iloc[-1][GROUP_CONTROL]),
                "last_week_lift_pct": float(last_lift),
            }

    lift = (
        group_metrics[GROUP_TREATMENT]["night_orders_per_assigned_user"]
        - group_metrics[GROUP_CONTROL]["night_orders_per_assigned_user"]
    ) / group_metrics[GROUP_CONTROL]["night_orders_per_assigned_user"] * 100
    report = {
        "treatment_users": int(group_sizes.get(GROUP_TREATMENT, 0)),
        "control_users": int(group_sizes.get(GROUP_CONTROL, 0)),
        "night_orders_per_treatment_user": group_metrics[GROUP_TREATMENT][
            "night_orders_per_assigned_user"
        ],
        "night_orders_per_control_user": group_metrics[GROUP_CONTROL][
            "night_orders_per_assigned_user"
        ],
        "night_orders_per_user_relative_lift_pct": float(lift),
        "zero_order_store_cost_allocated_per_assigned_user_inr": night_cost_per_assigned_user,
        "randomization_note": "All rows in experiment_assignment.csv are retained as the denominator, including users with zero post-launch delivered orders.",
        "causal_note": "The assignment table supports an intent-to-treat comparison. Cost and GMV outcomes are analyzed at customer level; order rows are not treated as independent randomized units.",
        "novelty_note": "Weekly treatment/control rates are descriptive; with only eight post-launch weeks, weekly changes cannot isolate novelty from calendar/cohort effects.",
        "weekly_effect_summary": trend_summary,
    }
    return {
        "assignment_users": per_user,
        "randomization_balance": balance,
        "metrics": metrics,
        "confidence_intervals": confidence,
        "weekly_trends": weekly_trends,
        "report": report,
    }


def write_experiment_outputs(result: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    result["randomization_balance"].to_csv(
        output_dir / "randomization_balance.csv", index=False
    )
    result["metrics"].to_csv(output_dir / "experiment_metrics.csv", index=False)
    result["confidence_intervals"].to_csv(
        output_dir / "experiment_confidence_intervals.csv", index=False
    )
    result["weekly_trends"].to_csv(
        output_dir / "experiment_weekly_trends.csv", index=False
    )
    users = result["assignment_users"].drop(columns=["customer_id"])
    users.to_csv(output_dir / "dashboard_customers_private.csv", index=False)
    report = result["report"]
    metric_table = result["metrics"].to_markdown(index=False, floatfmt=".4f")
    balance_table = result["randomization_balance"].to_markdown(index=False, floatfmt=".3g")
    ci_table = result["confidence_intervals"].to_markdown(index=False, floatfmt=".4g")
    text = f"""# Randomized experiment analysis

## Design and denominator

Free-delivery treatment was compared with control using the assigned customer as the unit of analysis. All {report['treatment_users'] + report['control_users']:,} assigned customers are included, including customers with no delivered orders after launch. The treatment group has {report['treatment_users']:,} users and control has {report['control_users']:,}.

## Randomization balance

Standardized mean differences (SMD) are reported rather than relying only on p-values. Values near zero indicate closer balance.

{balance_table}

## Intent-to-treat metrics

The primary outcome is night orders per assigned user. The free-delivery group recorded {report['night_orders_per_treatment_user']:.4f} night orders per assigned user versus {report['night_orders_per_control_user']:.4f} in control, a relative lift of {report['night_orders_per_user_relative_lift_pct']:.2f}%.

{metric_table}

## Treatment-effect intervals

Binary night conversion uses a two-proportion z-test. Continuous outcomes use customer-level Welch tests and customer bootstrap confidence intervals; repeat orders are not treated as independent randomization units.

{ci_table}

## Novelty and interpretation

Weekly rates use the full assigned-user denominator for each group. Treat weekly patterns as descriptive, not as proof of a novelty effect: only eight post-launch weeks are present, so calendar trends and cohort changes cannot be separated with confidence.

{result['report']['causal_note']}

Night store costs that occur on zero-order nights are shared fixed costs, allocated evenly across all assigned users for group-level contribution reporting (INR {report['zero_order_store_cost_allocated_per_assigned_user_inr']:.2f} per assigned user). This avoids incorrectly attributing the entire company-level fixed-cost pool to orderers only.

At the beginning of the observed period ({report['weekly_effect_summary'].get('first_week', 'n/a')}), the night-order/user lift was {report['weekly_effect_summary'].get('first_week_lift_pct', float('nan')):.2f}%; in the final observed week ({report['weekly_effect_summary'].get('last_week', 'n/a')}), it was {report['weekly_effect_summary'].get('last_week_lift_pct', float('nan')):.2f}%. This attenuation is consistent with a waning observed effect but does not isolate novelty from calendar and cohort changes.
"""
    (output_dir / "experiment_report.md").write_text(text, encoding="utf-8")
