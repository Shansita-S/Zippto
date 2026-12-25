from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


QUESTIONS = {
    1: "How many delivered orders remain after cleaning across all 16 weeks?",
    2: "What is net GMV (GMV minus refunds) by city since launch, ranked highest to lowest?",
    3: "What share of delivered orders since launch are night orders?",
    4: "What is average GMV for night and day orders since launch?",
    5: "What is the on-time delivery percentage for night and day orders since launch?",
    6: "What is contribution margin per order for night and day since launch?",
    7: "Which city has the most negative night contribution margin per order?",
    8: "Among customers with a night order since launch, what percentage placed at least two?",
    9: "What is refunded GMV as a percentage of GMV for night and day orders?",
    10: "How many duplicate non-refund order rows were removed?",
    11: "How many raw order rows were stamped in UTC?",
    12: "How many night orders per assigned user did treatment and control place, and what is the lift?",
}


def _write_database(
    db_path: Path,
    schema_path: Path,
    unit: dict[str, Any],
    cleaned: dict[str, Any],
    assignments: pd.DataFrame,
) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        for table in [
            "cleaned_orders",
            "refunds",
            "assignments",
            "store_night_costs",
            "data_quality_audit",
        ]:
            connection.execute(f"DROP TABLE IF EXISTS {table}")
        connection.executescript(schema_path.read_text(encoding="utf-8"))
        orders = unit["orders"].copy()
        orders["created_at_ist"] = orders["created_at_ist"].astype(str)
        orders["is_night"] = orders["is_night"].astype(int)
        orders["since_launch"] = orders["since_launch"].astype(int)
        group_map = assignments.set_index("customer_id")["experiment_group"]
        orders["experiment_group"] = orders["customer_id"].map(group_map)
        order_columns = [
            "order_id",
            "customer_id",
            "store_id",
            "rider_id",
            "city",
            "created_at_ist",
            "created_date_ist",
            "hour_ist",
            "is_night",
            "status",
            "gmv",
            "discount",
            "delivery_fee",
            "promised_minutes",
            "delivered_minutes",
            "refund_gmv",
            "refund_count",
            "net_gmv",
            "net_revenue",
            "rider_cost",
            "packaging_cost",
            "allocated_store_night_cost",
            "contribution_margin",
            "since_launch",
            "week_start",
            "experiment_group",
        ]
        orders[order_columns].to_sql(
            "cleaned_orders", connection, if_exists="append", index=False
        )
        refunds = cleaned["refunds"].copy()
        refunds["refund_timestamp_ist"] = refunds["refund_timestamp_ist"].astype(str)
        refunds[
            [
                "refund_id",
                "parent_order_id",
                "refund_gmv",
                "refund_timestamp_ist",
            ]
        ].to_sql("refunds", connection, if_exists="append", index=False)
        assn = assignments[["customer_id", "experiment_group", "assigned_at"]].merge(
            cleaned["customers"][["customer_id", "city"]],
            on="customer_id",
            how="left",
            validate="one_to_one",
        )
        assn["assigned_at"] = assn["assigned_at"].astype(str)
        assn.to_sql("assignments", connection, if_exists="append", index=False)
        store_costs = unit["store_night_reconciliation"]
        store_costs[
            [
                "store_id",
                "city",
                "night_date",
                "night_orders",
                "store_night_cost",
                "allocated_cost_per_order",
                "allocated_store_night_cost",
                "unallocated_zero_order_cost",
            ]
        ].to_sql("store_night_costs", connection, if_exists="append", index=False)
        cleaned["audit"].to_sql(
            "data_quality_audit", connection, if_exists="append", index=False
        )
        connection.execute(
            "CREATE INDEX idx_cleaned_orders_launch_city ON cleaned_orders(since_launch, city)"
        )
        connection.execute(
            "CREATE INDEX idx_cleaned_orders_customer ON cleaned_orders(customer_id)"
        )
        connection.commit()
    finally:
        connection.close()


def _extract_queries(sql_text: str) -> list[tuple[int, str]]:
    parts = re.split(r"(?m)^-- Q(\d+):[^\n]*\n", sql_text)
    queries: list[tuple[int, str]] = []
    for index in range(1, len(parts), 2):
        number = int(parts[index])
        body = re.sub(r"(?m)^--.*$", "", parts[index + 1]).strip()
        statement = body.split(";", 1)[0].strip()
        if not statement:
            raise ValueError(f"Q{number} does not contain executable SQL.")
        queries.append((number, statement))
    if len(queries) != 12:
        raise ValueError(f"Expected 12 SQL questions, found {len(queries)}.")
    return queries


def _assert_close(actual: float, expected: float, label: str, tolerance: float = 0.02) -> None:
    if not np.isclose(actual, expected, rtol=1e-8, atol=tolerance, equal_nan=True):
        raise AssertionError(
            f"SQL/Python mismatch for {label}: SQL={actual}, Python={expected}"
        )


def run_business_answers(
    sources: dict[str, Any],
    cleaned: dict[str, Any],
    unit: dict[str, Any],
    experiment: dict[str, Any],
    output_dir: Path,
    sql_path: Path,
    schema_path: Path,
) -> pd.DataFrame:
    db_path = output_dir / "zippto_analysis.db"
    _write_database(db_path, schema_path, unit, cleaned, sources["assignments"])
    connection = sqlite3.connect(db_path)
    try:
        results = {
            number: pd.read_sql_query(query, connection)
            for number, query in _extract_queries(sql_path.read_text(encoding="utf-8"))
        }
    finally:
        connection.close()

    launched = unit["orders"].loc[unit["orders"]["since_launch"]].copy()
    python_gmv = (
        launched.assign(_net_gmv=launched["gmv"] - launched["refund_gmv"])
        .groupby("city")["_net_gmv"]
        .sum()
        .sort_values(ascending=False)
    )
    night = launched.loc[launched["is_night"]]
    day = launched.loc[~launched["is_night"]]
    night_repeat_counts = night.groupby("customer_id").size()
    python_repeat_rate = (
        float(night_repeat_counts.ge(2).mean() * 100) if len(night_repeat_counts) else 0.0
    )

    validation = {number: "Passed: SQL result matches an independent Python calculation." for number in range(1, 13)}
    _assert_close(float(results[1].iloc[0, 0]), float(len(cleaned["orders"])), "Q1")
    q2 = results[2].set_index("city")["net_gmv_inr"].sort_index()
    expected_q2 = python_gmv.sort_index()
    if list(q2.index) != list(expected_q2.index):
        raise AssertionError("SQL/Python city sets differ for Q2.")
    for city in q2.index:
        _assert_close(float(q2.loc[city]), float(expected_q2.loc[city]), f"Q2 {city}")
    _assert_close(
        float(results[3].iloc[0, 0]),
        float(launched["is_night"].mean() * 100),
        "Q3",
    )
    q4 = results[4].set_index("period")["average_order_value_inr"]
    _assert_close(float(q4["Night"]), float(night["gmv"].mean()), "Q4 Night")
    _assert_close(float(q4["Day"]), float(day["gmv"].mean()), "Q4 Day")
    q5 = results[5].set_index("period")["on_time_pct"]
    for label, frame in [("Night", night), ("Day", day)]:
        py_value = (
            frame["delivered_minutes"].le(frame["promised_minutes"]).mean() * 100
        )
        _assert_close(float(q5[label]), float(py_value), f"Q5 {label}")
    q6 = results[6].set_index("period")
    python_period = unit["by_period"].set_index("period")
    for label in ["Night", "Day"]:
        _assert_close(
            float(q6.loc[label, "contribution_margin_per_order_inr"]),
            float(python_period.loc[label, "cm_per_order"]),
            f"Q6 {label}",
        )
    q7 = results[7].iloc[0]
    expected_city = unit["by_city_period"].loc[
        unit["by_city_period"]["period"].eq("Night")
    ].sort_values("cm_per_order").iloc[0]
    if q7["city"] != expected_city["city"]:
        raise AssertionError("SQL/Python worst-city mismatch for Q7.")
    _assert_close(
        float(q7["night_contribution_margin_per_order_inr"]),
        float(expected_city["cm_per_order"]),
        "Q7 CM/order",
    )
    _assert_close(float(results[8].iloc[0, 0]), python_repeat_rate, "Q8")
    q9 = results[9].set_index("period")["refunded_gmv_pct"]
    for label, frame in [("Night", night), ("Day", day)]:
        py_value = frame["refund_gmv"].sum() / frame["gmv"].sum() * 100
        _assert_close(float(q9[label]), float(py_value), f"Q9 {label}")
    summary = cleaned["summary"]
    _assert_close(
        float(results[10].iloc[0, 0]),
        float(summary["duplicate_nonrefund_order_rows_removed"]),
        "Q10",
        tolerance=0,
    )
    _assert_close(
        float(results[11].iloc[0, 0]),
        float(summary["utc_timestamp_rows"]),
        "Q11",
        tolerance=0,
    )
    q12 = results[12].set_index("experiment_group")
    exp_metrics = experiment["metrics"].set_index("experiment_group")
    expected_assigned = experiment["assignment_users"].groupby(
        "experiment_group"
    ).size()
    for group in ["free_delivery", "control"]:
        _assert_close(
            float(q12.loc[group, "assigned_users"]),
            float(expected_assigned.loc[group]),
            f"Q12 assigned users {group}",
            tolerance=0,
        )
        _assert_close(
            float(q12.loc[group, "night_orders_per_assigned_user"]),
            float(exp_metrics.loc[group, "night_orders_per_assigned_user"]),
            f"Q12 {group}",
        )
        _assert_close(
            float(q12.loc[group, "night_orders"]),
            float(exp_metrics.loc[group, "night_orders_per_assigned_user"])
            * float(expected_assigned.loc[group]),
            f"Q12 night orders {group}",
        )
    expected_lift = (
        exp_metrics.loc["free_delivery", "night_orders_per_assigned_user"]
        / exp_metrics.loc["control", "night_orders_per_assigned_user"]
        - 1
    ) * 100
    _assert_close(
        float(q12.iloc[0]["treatment_lift_pct"]),
        float(expected_lift),
        "Q12 treatment lift",
    )

    answer_values = {
        1: f"{int(results[1].iloc[0, 0]):,} delivered orders",
        2: "; ".join(
            f"{city}: INR {value:,.2f}"
            for city, value in results[2][["city", "net_gmv_inr"]].itertuples(index=False, name=None)
        ),
        3: f"{float(results[3].iloc[0, 0]):.2f}%",
        4: "; ".join(
            f"{row.period}: INR {row.average_order_value_inr:,.2f}"
            for row in results[4].itertuples(index=False)
        ),
        5: "; ".join(
            f"{row.period}: {row.on_time_pct:.2f}%"
            for row in results[5].itertuples(index=False)
        ),
        6: "; ".join(
            f"{row.period}: INR {row.contribution_margin_per_order_inr:,.2f}/order"
            for row in results[6].itertuples(index=False)
        ),
        7: f"{q7['city']}: INR {q7['night_contribution_margin_per_order_inr']:,.2f}/night order",
        8: f"{float(results[8].iloc[0, 0]):.2f}%",
        9: "; ".join(
            f"{row.period}: {row.refunded_gmv_pct:.2f}%"
            for row in results[9].itertuples(index=False)
        ),
        10: f"{int(results[10].iloc[0, 0]):,} duplicate non-refund order rows",
        11: f"{int(results[11].iloc[0, 0]):,} raw UTC-stamped rows",
        12: "; ".join(
            f"{group}: {row.night_orders_per_assigned_user:.4f} orders/user "
            f"({int(row.assigned_users):,} assigned)"
            for group, row in q12.iterrows()
        )
        + f"; treatment lift: {float(q12.iloc[0]['treatment_lift_pct']):.2f}%",
    }

    query_map = dict(_extract_queries(sql_path.read_text(encoding="utf-8")))
    rows = [
        {
            "question_id": f"Q{number}",
            "business_question": QUESTIONS[number],
            "answer": answer_values[number],
            "python_validation": validation[number],
            "sql_query": query_map[number],
        }
        for number in range(1, 13)
    ]
    answers = pd.DataFrame(rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    answers.to_csv(output_dir / "12_business_answers.csv", index=False)
    markdown = ["# 12 business questions and answers", ""]
    for row in rows:
        markdown.extend(
            [
                f"## {row['question_id']}. {row['business_question']}",
                "",
                f"**Answer:** {row['answer']}",
                "",
                f"**Validation:** {row['python_validation']}",
                "",
                "```sql",
                row["sql_query"],
                "```",
                "",
            ]
        )
    (output_dir / "12_business_answers_with_queries.md").write_text(
        "\n".join(markdown), encoding="utf-8"
    )
    return answers
