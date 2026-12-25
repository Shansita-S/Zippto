from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pandas as pd

from src.business_answers import _extract_queries
from src.cleaning import clean_sources
from src.dashboard_data import load_dashboard_data
from src.dashboard_pages import _selected_customers
from src.ingestion import load_sources

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "data" / "raw" / "source"
OUTPUT_DIR = ROOT / "outputs"


def test_raw_data_cleaning_and_order_key_acceptance():
    sources = load_sources(SOURCE_DIR)
    cleaned = clean_sources(
        sources["orders"],
        sources["customers"],
        sources["stores"],
        sources["riders"],
        sources["assignments"],
        sources["cost_sheet"],
    )
    orders = cleaned["orders"]
    assert len(sources["orders"]) == 340_249
    assert len(orders) == 316_981
    assert orders["order_id"].is_unique
    assert cleaned["summary"]["duplicate_nonrefund_order_rows_removed"] == 3_579
    assert cleaned["summary"]["conflicting_duplicate_order_ids"] == 0
    assert cleaned["summary"]["test_rows_removed_after_order_deduplication"] == 900
    assert cleaned["summary"]["utc_timestamp_rows"] == 102_224
    assert cleaned["summary"]["duplicate_refund_rows_removed"] == 73
    assert cleaned["summary"]["unmatched_refund_rows"] == 0
    assert orders["created_at_ist"].dt.tz is not None
    assert str(orders["created_at_ist"].dt.tz) == "Asia/Kolkata"


def test_all_business_sql_queries_execute_and_answers_are_present():
    answers = pd.read_csv(OUTPUT_DIR / "12_business_answers.csv")
    queries = _extract_queries(
        (ROOT / "sql" / "12_business_questions.sql").read_text(encoding="utf-8")
    )
    assert len(queries) == 12
    assert answers["question_id"].tolist() == [f"Q{i}" for i in range(1, 13)]
    assert answers["python_validation"].str.startswith("Passed:").all()
    db_uri = (OUTPUT_DIR / "zippto_analysis.db").resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(db_uri, uri=True) as connection:
        for _, query in queries:
            assert connection.execute(query).fetchall()
        assert connection.execute(
            "SELECT COUNT(DISTINCT order_id), COUNT(*) FROM cleaned_orders"
        ).fetchone() == (316_981, 316_981)
        assert connection.execute(
            "SELECT COUNT(*) FROM assignments"
        ).fetchone()[0] == 42_000


def test_financial_costs_and_experiment_denominators_reconcile():
    period = pd.read_csv(OUTPUT_DIR / "unit_economics_by_period.csv").set_index("period")
    assert int(period["orders"].sum()) == 173_726
    assert round(float(period.loc["Night", "contribution_margin"]), 2) == -705_342.19
    assert round(float(period.loc["Day", "cm_per_order"]), 2) == 94.67
    nights = pd.read_csv(OUTPUT_DIR / "store_night_cost_reconciliation.csv")
    assert len(nights) == 896
    assert round(float(nights["store_night_cost"].sum()), 2) == 2_060_800.00
    assert round(float(nights["unallocated_zero_order_cost"].sum()), 2) == 0.00

    metrics = pd.read_csv(OUTPUT_DIR / "experiment_metrics.csv").set_index(
        "experiment_group"
    )
    assert int(metrics["assigned_users"].sum()) == 42_000
    assert int(metrics.loc["free_delivery", "assigned_users"]) == 21_098
    assert int(metrics.loc["control", "assigned_users"]) == 20_902
    assert round(
        float(metrics.loc["free_delivery", "night_orders_per_assigned_user"]), 4
    ) == 0.7467
    assert round(
        float(metrics.loc["control", "night_orders_per_assigned_user"]), 4
    ) == 0.6501


def test_dashboard_aggregates_and_submission_documents_exist():
    dashboard = load_dashboard_data(OUTPUT_DIR)
    assert len(dashboard["orders_aggregate"])
    assert int(dashboard["orders_aggregate"]["delivered_orders"].sum()) == 316_981
    assert int(dashboard["customer_segments"]["assigned_users"].sum()) == 42_000

    report = (ROOT / "reports" / "Zippto_Night_Owl_Analytics_Report.md").read_text(
        encoding="utf-8"
    )
    for section in [
        "Twelve business questions",
        "Unit economics",
        "Randomized experiment",
        "Four-week demand forecast",
        "AI use, validation, and limitations",
    ]:
        assert section.casefold() in report.casefold()

    memo_pdf = (ROOT / "reports" / "CFO_decision_memo.pdf").read_bytes()
    report_pdf = (ROOT / "reports" / "Zippto_Night_Owl_Analytics_Report.pdf").read_bytes()
    page_pattern = rb"/Type\s*/Page(?!s)\b"
    assert len(re.findall(page_pattern, memo_pdf)) == 1
    assert len(re.findall(page_pattern, report_pdf)) > 1

    summary = json.loads((OUTPUT_DIR / "cleaning_summary.json").read_text())
    assert summary["raw_order_rows"] == 340_249


def test_dashboard_empty_experiment_filter_returns_no_customers():
    dashboard = load_dashboard_data(OUTPUT_DIR)
    selected = _selected_customers(
        dashboard,
        {"city": "All", "groups": []},
    )
    assert selected.empty
