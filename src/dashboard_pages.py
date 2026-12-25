from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.dashboard_data import load_dashboard_data

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "outputs"


@st.cache_data
def _load() -> dict[str, pd.DataFrame]:
    return load_dashboard_data(OUTPUT_DIR)


def _clear_store_filter() -> None:
    st.session_state["dashboard_store_filter"] = []


def _filters(data: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict[str, Any]]:
    orders = data["orders_aggregate"]
    cities = ["All"] + sorted(orders["city"].dropna().unique().tolist())
    all_weeks = sorted(orders["week_start"].dropna().unique().tolist())
    postlaunch_weeks = [week for week in all_weeks if week >= "2026-09-28"]
    groups = sorted(orders["experiment_group"].dropna().unique().tolist())
    periods = sorted(orders["period"].dropna().unique().tolist())
    hour_bands = sorted(orders["hour_band"].dropna().unique().tolist())
    st.sidebar.markdown("### Filters")
    city = st.sidebar.selectbox(
        "City",
        cities,
        key="dashboard_city_filter",
        on_change=_clear_store_filter,
    )
    available_stores = orders.loc[
        orders["city"].eq(city) if city != "All" else orders["city"].notna(),
        "store_id",
    ]
    stores = sorted(available_stores.dropna().unique().tolist())
    selected_stores = st.sidebar.multiselect(
        "Store",
        stores,
        default=[],
        help="Leave blank to include all stores.",
        key="dashboard_store_filter",
    )
    weeks = st.sidebar.multiselect(
        "Week starting (IST)",
        all_weeks,
        default=postlaunch_weeks or all_weeks,
        help="Clear the selection to include all available weeks.",
        key="dashboard_week_filter",
    )
    selected_periods = st.sidebar.multiselect(
        "Night/day",
        periods,
        default=periods,
        help="Clear the selection to include both periods.",
        key="dashboard_period_filter",
    )
    selected_hour_bands = st.sidebar.multiselect(
        "Hour band",
        hour_bands,
        default=hour_bands,
        help="Clear the selection to include all hour bands.",
        key="dashboard_hour_band_filter",
    )
    selected_groups = st.sidebar.multiselect(
        "Experiment group",
        groups,
        default=[group for group in groups if group != "shared fixed"],
        key="dashboard_group_filter",
    )
    filtered = orders.copy()
    if city != "All":
        filtered = filtered.loc[filtered["city"].eq(city)]
    if selected_stores:
        filtered = filtered.loc[filtered["store_id"].isin(selected_stores)]
    if weeks:
        filtered = filtered.loc[filtered["week_start"].isin(weeks)]
    if selected_periods:
        filtered = filtered.loc[filtered["period"].isin(selected_periods)]
    if selected_hour_bands:
        filtered = filtered.loc[filtered["hour_band"].isin(selected_hour_bands)]
    if selected_groups:
        fixed_group_rows = filtered["experiment_group"].eq("shared fixed")
        filtered = filtered.loc[
            filtered["experiment_group"].isin(selected_groups) | fixed_group_rows
        ]
    else:
        filtered = filtered.iloc[0:0]
    selections = {
        "city": city,
        "stores": selected_stores,
        "weeks": weeks,
        "periods": selected_periods,
        "hour_bands": selected_hour_bands,
        "groups": selected_groups,
    }
    if weeks:
        st.sidebar.caption(f"Selected week range: {min(weeks)} to {max(weeks)}")
    else:
        st.sidebar.caption("Selected week range: all available weeks")
    return filtered, selections


def _page_header(title: str, description: str) -> dict[str, Any]:
    st.title(title)
    st.caption(description)
    return _load()


def _money(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"INR {value / 1_000_000:,.1f}M"
    if abs(value) >= 10_000:
        return f"INR {value / 1_000:,.1f}k"
    return f"INR {value:,.0f}"


def _count(value: int) -> str:
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:,.1f}M"
    if abs(value) >= 10_000:
        return f"{value / 1_000:,.1f}k"
    return f"{value:,}"


def _no_rows() -> None:
    st.info("No records match these filters. Choose a wider date range or another filter.")


def _selected_customers(
    data: dict[str, pd.DataFrame], selection: dict[str, Any]
) -> pd.DataFrame:
    users = data["customer_segments"].copy()
    if selection["city"] != "All":
        users = users.loc[users["city"].eq(selection["city"])]
    if selection["groups"]:
        users = users.loc[users["experiment_group"].isin(selection["groups"])]
    else:
        users = users.iloc[0:0]
    return users


def executive_overview() -> None:
    data = _page_header(
        "Executive overview",
        "Filterable delivered-order performance. Financial KPIs include fixed night-store costs, including zero-order store-nights.",
    )
    rows, selection = _filters(data)
    if rows.empty:
        _no_rows()
        return
    orders = int(rows["delivered_orders"].sum())
    gmv = float(rows["gmv"].sum())
    net_gmv = float(rows["net_gmv"].sum())
    cm = float(rows["contribution_margin"].sum())
    aov = gmv / orders if orders else 0.0
    on_time = (
        float(rows["on_time_orders"].sum() / orders * 100) if orders else np.nan
    )
    night_orders = int(
        rows.loc[rows["period"].eq("Night"), "delivered_orders"].sum()
    )
    night_share = night_orders / orders * 100 if orders else 0.0
    customers = _selected_customers(data, selection)
    if not customers.empty:
        repeat = customers.loc[
            customers["customer_segment"].eq("Repeat night customer"),
            "assigned_users",
        ].sum()
        night_customers = customers.loc[
            customers["customer_segment"].isin(
                ["One night order", "Repeat night customer"]
            ),
            "assigned_users",
        ].sum()
        repeat_rate = float(repeat / night_customers * 100) if night_customers else 0.0
    else:
        repeat_rate = 0.0
    kpis = [
        ("Orders", _count(orders)),
        ("GMV (INR)", _money(gmv)),
        ("Net GMV (INR)", _money(net_gmv)),
        ("AOV (INR)", _money(aov)),
        ("CM (INR)", _money(cm)),
        ("Night order share", f"{night_share:.1f}%"),
        ("On-time", f"{on_time:.1f}%"),
        ("Night repeat", f"{repeat_rate:.1f}%"),
    ]
    for start in range(0, len(kpis), 2):
        columns = st.columns(2)
        for column, (label, value) in zip(columns, kpis[start : start + 2]):
            column.metric(label, value)
    st.caption(
        "Night repeat rate covers the full post-launch period for the selected city/group; it is not narrowed by week, hour-band, or night/day filters."
    )

    weekly = rows.groupby(["week_start", "period"], as_index=False).agg(
        delivered_orders=("delivered_orders", "sum"),
        gmv=("gmv", "sum"),
        contribution_margin=("contribution_margin", "sum"),
    )
    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            px.line(
                weekly,
                x="week_start",
                y="delivered_orders",
                color="period",
                markers=True,
                title="Delivered orders by week",
                labels={"week_start": "Week starting (IST)", "delivered_orders": "Orders"},
            ),
            width="stretch",
        )
    with right:
        city = rows.groupby(["city", "period"], as_index=False).agg(
            contribution_margin=("contribution_margin", "sum")
        )
        st.plotly_chart(
            px.bar(
                city,
                x="city",
                y="contribution_margin",
                color="period",
                barmode="group",
                title="Contribution margin by city and period",
                labels={"city": "City", "contribution_margin": "Contribution margin (INR)"},
            ),
            width="stretch",
        )

    st.subheader("Validated Ask the Data")
    answers = data["business_answers"]
    question = st.selectbox(
        "Choose a validated business question",
        answers["business_question"].tolist(),
        key="ask_data_question",
    )
    selected = answers.loc[answers["business_question"].eq(question)].iloc[0]
    st.info(selected["answer"])
    st.caption(
        "Answers are drawn from validated SQL/Python analysis; this interface does not run arbitrary SQL."
    )


def night_day_analysis() -> None:
    data = _page_header(
        "Night vs day analysis",
        "Night is 00:00-04:00 inclusive/exclusive in IST. Delivery and refund measures use delivered orders.",
    )
    rows, _ = _filters(data)
    if rows.empty:
        _no_rows()
        return
    hourly = rows.groupby(["hour_ist", "period"], as_index=False).agg(
        delivered_orders=("delivered_orders", "sum"),
        gmv=("gmv", "sum"),
        refunds=("refunds", "sum"),
        on_time_orders=("on_time_orders", "sum"),
    )
    hourly["average_order_value"] = hourly["gmv"].div(
        hourly["delivered_orders"].replace(0, np.nan)
    )
    hourly["refund_rate_pct"] = hourly["refunds"].div(
        hourly["gmv"].replace(0, np.nan)
    ) * 100
    hourly["on_time_pct"] = hourly["on_time_orders"].div(
        hourly["delivered_orders"].replace(0, np.nan)
    ) * 100
    st.plotly_chart(
        px.bar(
            hourly,
            x="hour_ist",
            y="delivered_orders",
            color="period",
            barmode="group",
            title="Delivered orders by hour of order creation (IST)",
            labels={"hour_ist": "Hour (IST)", "delivered_orders": "Delivered orders"},
        ),
        width="stretch",
    )
    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            px.bar(
                hourly,
                x="hour_ist",
                y="average_order_value",
                color="period",
                title="Average order value by hour",
                labels={"hour_ist": "Hour (IST)", "average_order_value": "AOV (INR)"},
            ),
            width="stretch",
        )
    with right:
        st.plotly_chart(
            px.line(
                hourly,
                x="hour_ist",
                y="on_time_pct",
                color="period",
                markers=True,
                title="On-time delivery by hour",
                labels={"hour_ist": "Hour (IST)", "on_time_pct": "On-time (%)"},
            ),
            width="stretch",
        )
    city = rows.groupby(["city", "period"], as_index=False).agg(
        delivered_orders=("delivered_orders", "sum"),
        gmv=("gmv", "sum"),
        refunds=("refunds", "sum"),
    )
    city["refund_rate_pct"] = city["refunds"].div(city["gmv"].replace(0, np.nan)) * 100
    st.plotly_chart(
        px.bar(
            city,
            x="city",
            y="delivered_orders",
            color="period",
            barmode="group",
            title="Night and day demand by city",
            labels={"city": "City", "delivered_orders": "Delivered orders"},
        ),
        width="stretch",
    )
    st.dataframe(city, width="stretch", hide_index=True)


def unit_economics() -> None:
    data = _page_header(
        "Unit economics",
        "Source accounting: net revenue = 22% × (GMV − discounts − refunded GMV) + delivery fees. Fixed store-night costs include zero-order nights.",
    )
    rows, selection = _filters(data)
    if rows.empty:
        _no_rows()
        return
    total = rows.groupby("period", as_index=False).agg(
        orders=("delivered_orders", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        store_night_cost=("store_night_cost", "sum"),
        contribution_margin=("contribution_margin", "sum"),
    )
    night = total.loc[total["period"].eq("Night")]
    if not night.empty:
        item = night.iloc[0]
        labels = ["Net revenue", "Rider cost", "Packaging", "Night store cost", "Contribution margin"]
        values = [
            item["net_revenue"],
            -item["rider_cost"],
            -item["packaging_cost"],
            -item["store_night_cost"],
            item["contribution_margin"],
        ]
        st.plotly_chart(
            go.Figure(
                go.Waterfall(
                    name="Night contribution",
                    orientation="v",
                    measure=["absolute", "relative", "relative", "relative", "total"],
                    x=labels,
                    y=values,
                    connector={"line": {"color": "#718096"}},
                    increasing={"marker": {"color": "#148A7B"}},
                    decreasing={"marker": {"color": "#D95D5D"}},
                    totals={"marker": {"color": "#204A68"}},
                )
            ).update_layout(
                title="Night contribution-margin waterfall (INR)",
                yaxis_title="INR",
                showlegend=False,
            ),
            width="stretch",
        )
    city = rows.groupby(["city", "period"], as_index=False).agg(
        orders=("delivered_orders", "sum"),
        contribution_margin=("contribution_margin", "sum"),
    )
    city["cm_per_order"] = city["contribution_margin"].div(
        city["orders"].replace(0, np.nan)
    )
    st.plotly_chart(
        px.bar(
            city,
            x="city",
            y="cm_per_order",
            color="period",
            barmode="group",
            title="Contribution margin per order by city",
            labels={"city": "City", "cm_per_order": "CM/order (INR)"},
        ),
        width="stretch",
    )
    hourly = rows.groupby(["hour_ist", "period"], as_index=False).agg(
        orders=("delivered_orders", "sum"),
        contribution_margin=("contribution_margin", "sum"),
    )
    hourly["cm_per_order"] = hourly["contribution_margin"].div(
        hourly["orders"].replace(0, np.nan)
    )
    st.plotly_chart(
        px.line(
            hourly.loc[hourly["hour_ist"].ge(0)],
            x="hour_ist",
            y="cm_per_order",
            color="period",
            markers=True,
            title="Contribution margin per order by order hour",
            labels={"hour_ist": "Hour (IST)", "cm_per_order": "CM/order (INR)"},
        ),
        width="stretch",
    )
    st.subheader("Store-night reconciliation")
    store_nights = data["store_night_reconciliation"].copy()
    if selection["city"] != "All":
        store_nights = store_nights.loc[store_nights["city"].eq(selection["city"])]
    if selection["weeks"]:
        store_nights["week_start"] = (
            pd.to_datetime(store_nights["night_date"])
            .dt.to_period("W-SUN")
            .dt.start_time.dt.strftime("%Y-%m-%d")
        )
        store_nights = store_nights.loc[
            store_nights["week_start"].isin(selection["weeks"])
        ]
    if selection["stores"]:
        store_nights = store_nights.loc[
            store_nights["store_id"].isin(selection["stores"])
        ]
    st.dataframe(
        store_nights[
            [
                "city",
                "store_id",
                "night_date",
                "night_orders",
                "store_night_cost",
                "allocated_cost_per_order",
                "unallocated_zero_order_cost",
            ]
        ],
        width="stretch",
        hide_index=True,
    )
    st.subheader("Order-level drill-down (local only)")
    private_path = OUTPUT_DIR / "dashboard_orders_private.csv"
    if private_path.is_file():
        detail = pd.read_csv(private_path, low_memory=False)
        detail["hour_band"] = np.select(
            [
                detail["hour_ist"].lt(4),
                detail["hour_ist"].lt(10),
                detail["hour_ist"].lt(17),
            ],
            ["Night (00:00-04:00)", "Morning (04:00-10:00)", "Daytime (10:00-17:00)"],
            default="Evening (17:00-24:00)",
        )
        detail["period"] = np.where(detail["is_night"], "Night", "Day")
        if selection["city"] != "All":
            detail = detail.loc[detail["city"].eq(selection["city"])]
        if selection["stores"]:
            detail = detail.loc[detail["store_id"].isin(selection["stores"])]
        if selection["weeks"]:
            detail = detail.loc[detail["week_start"].isin(selection["weeks"])]
        if selection["periods"]:
            detail = detail.loc[detail["period"].isin(selection["periods"])]
        if selection["hour_bands"]:
            detail = detail.loc[detail["hour_band"].isin(selection["hour_bands"])]
        if selection["groups"]:
            detail = detail.loc[detail["experiment_group"].isin(selection["groups"])]
        columns = [
            "order_id",
            "city",
            "store_id",
            "created_at_ist",
            "hour_ist",
            "period",
            "experiment_group",
            "gmv",
            "refund_gmv",
            "net_revenue",
            "rider_cost",
            "packaging_cost",
            "allocated_store_night_cost",
            "contribution_margin",
        ]
        page_size = 100
        page_count = max(1, int(np.ceil(len(detail) / page_size)))
        page_number = st.number_input(
            "Result page",
            min_value=1,
            max_value=page_count,
            value=1,
            step=1,
            key="order_detail_page",
        )
        start = (int(page_number) - 1) * page_size
        st.caption(f"Showing {len(detail.iloc[start:start + page_size]):,} of {len(detail):,} matching orders.")
        st.dataframe(
            detail.iloc[start : start + page_size][columns],
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("Individual order rows are not included in the public deployment. Run the pipeline locally to enable private drill-down.")
    st.caption(
        "Night fixed costs are allocated to orders within each store-night. Empty store-nights appear in the reconciliation and are represented as shared fixed costs in the public aggregate data. Selecting an experiment group is descriptive; randomized causal CM uses the assigned-user analysis."
    )


def experiment_analysis() -> None:
    data = _page_header(
        "Experiment analysis",
        "Intent-to-treat analysis uses all randomized customers, including assigned users with zero orders.",
    )
    _, selection = _filters(data)
    if not selection["groups"]:
        _no_rows()
        return
    st.caption(
        "Experiment outcomes are night-based and assigned-user level; store and hour-band filters do not redefine the randomized population."
    )
    metrics = data["experiment_city_metrics"].copy()
    if selection["city"] != "All":
        metrics = metrics.loc[metrics["city"].eq(selection["city"])]
    if selection["groups"]:
        metrics = metrics.loc[metrics["experiment_group"].isin(selection["groups"])]
    columns = st.columns(4)
    if not metrics.empty:
        treatment = metrics.loc[metrics["experiment_group"].eq("free_delivery")]
        control = metrics.loc[metrics["experiment_group"].eq("control")]
        if not treatment.empty and not control.empty:
            t_rate = float(
                treatment["night_orders"].sum() / treatment["assigned_users"].sum()
            )
            c_rate = float(
                control["night_orders"].sum() / control["assigned_users"].sum()
            )
            lift = (t_rate - c_rate) / c_rate * 100 if c_rate else np.nan
            columns[0].metric("Treatment night orders/user", f"{t_rate:.4f}")
            columns[1].metric("Control night orders/user", f"{c_rate:.4f}")
            columns[2].metric("Relative lift", f"{lift:.2f}%")
            columns[3].metric(
                "Assigned users",
                f"{int(metrics['assigned_users'].sum()):,}",
            )
        else:
            columns[0].metric("Selected group users", f"{int(metrics['assigned_users'].sum()):,}")
    st.dataframe(metrics, width="stretch", hide_index=True)
    ci = data["experiment_confidence_intervals"]
    st.subheader("Overall treatment-effect confidence intervals")
    st.dataframe(ci, width="stretch", hide_index=True)
    weekly = data["experiment_city_weekly"].copy()
    if selection["city"] != "All":
        weekly = weekly.loc[weekly["city"].eq(selection["city"])]
    if selection["weeks"]:
        weekly = weekly.loc[weekly["week_start"].isin(selection["weeks"])]
    if selection["groups"]:
        weekly = weekly.loc[weekly["experiment_group"].isin(selection["groups"])]
    st.plotly_chart(
        px.line(
            weekly,
            x="week_start",
            y="night_orders_per_assigned_user",
            color="experiment_group",
            facet_col="city" if selection["city"] == "All" else None,
            markers=True,
            title="Weekly night orders per assigned user",
            labels={
                "week_start": "Week starting (IST)",
                "night_orders_per_assigned_user": "Night orders / assigned user",
            },
        ),
        width="stretch",
    )
    st.subheader("Randomization balance")
    st.dataframe(data["randomization_balance"], width="stretch", hide_index=True)
    st.caption(
        "Weekly treatment/control patterns are descriptive. Eight post-launch weeks cannot separate novelty from calendar trends or changing cohort composition."
    )


def customer_behaviour() -> None:
    data = _page_header(
        "Customer behaviour",
        "Customer metrics are privacy-safe aggregates by city, randomized group, night-order segment, and day cross-shopping.",
    )
    _, selection = _filters(data)
    customers = _selected_customers(data, selection)
    if customers.empty:
        _no_rows()
        return
    city = customers.groupby(
        ["customer_segment", "day_behavior"], as_index=False
    ).agg(
        assigned_users=("assigned_users", "sum"),
        average_night_orders=(
            "average_night_orders",
            lambda values: float(
                np.average(values, weights=customers.loc[values.index, "assigned_users"])
            ),
        ),
        average_day_orders=(
            "average_day_orders",
            lambda values: float(
                np.average(values, weights=customers.loc[values.index, "assigned_users"])
            ),
        ),
    )
    st.plotly_chart(
        px.bar(
            city,
            x="customer_segment",
            y="assigned_users",
            color="day_behavior",
            barmode="stack",
            title="Assigned users by night-frequency and day-shopping segment",
            labels={"customer_segment": "Night segment", "assigned_users": "Assigned users"},
        ),
        width="stretch",
    )
    st.dataframe(city, width="stretch", hide_index=True)
    st.caption(
        "These are descriptive post-launch segments. They do not establish that night ordering caused daytime order frequency to change."
    )


def data_quality() -> None:
    data = _page_header(
        "Data quality",
        "Quality checks from the reproducible raw-to-clean pipeline. Source files and record-level extracts are not published.",
    )
    audit = data["data_quality"]
    st.dataframe(audit, width="stretch", hide_index=True)
    questions = data["business_answers"]
    st.subheader("Validated business answers")
    st.dataframe(questions, width="stretch", hide_index=True)
    st.info(
        "Refund IDs carry a -R suffix; the pipeline links them to their parent order. UTC timestamps come from legacy_pos Z-suffixed values. Discounts exceeding GMV are retained and flagged rather than silently capped."
    )
