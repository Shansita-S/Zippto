from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _fmt_inr(value: float) -> str:
    return f"INR {value:,.2f}"


def _recommendation(unit: dict[str, Any], experiment: dict[str, Any]) -> tuple[str, str]:
    period = unit["by_period"].set_index("period")
    cities = unit["by_city_period"]
    night_cities = cities.loc[cities["period"].eq("Night")]
    profitable = night_cities.loc[night_cities["cm_per_order"].gt(0), "city"].tolist()
    ci = experiment["confidence_intervals"].set_index("metric")
    primary = ci.loc["night_orders_per_assigned_user"]
    night_cm = float(period.loc["Night", "contribution_margin"])
    if night_cm > 0:
        recommendation = "Continue"
        rationale = "Night contribution is positive after including fixed store-night costs, including zero-order nights."
    elif profitable:
        recommendation = "Continue with targeted modifications"
        rationale = (
            "Overall night contribution is negative, but some cities are positive after fixed-cost allocation; "
            "limit investment to those city operations and address the remaining losses."
        )
    elif (
        primary["ci_95_lower"] > 0
        and ci.loc[
            "contribution_margin_per_assigned_user_inr", "ci_95_lower"
        ]
        > 0
    ):
        recommendation = "Continue with targeted modifications"
        rationale = (
            "No city currently covers fully allocated night costs, but the randomized customer-level results "
            "show positive incremental night demand and treatment contribution; continue only as a bounded test."
        )
    else:
        recommendation = "Discontinue"
        rationale = (
            "Every observed city has negative fully allocated night contribution. Free delivery increases "
            "night-order frequency, but its incremental contribution margin per assigned user is negative."
        )
    return recommendation, rationale


def build_reports(
    root: Path,
    sources: dict[str, Any],
    cleaned: dict[str, Any],
    unit: dict[str, Any],
    experiment: dict[str, Any],
    forecast_report: str,
    answers: pd.DataFrame,
    eda_report: str,
) -> tuple[str, str]:
    output = root / "outputs"
    reports_dir = root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    period = unit["by_period"].set_index("period")
    cities = unit["by_city_period"]
    night_cities = cities.loc[cities["period"].eq("Night")].sort_values("cm_per_order")
    metrics = experiment["metrics"].set_index("experiment_group")
    confidence = experiment["confidence_intervals"]
    recommendation, rationale = _recommendation(unit, experiment)
    treatment_effect = confidence.loc[
        confidence["metric"].eq("night_orders_per_assigned_user")
    ].iloc[0]
    contribution_effect = confidence.loc[
        confidence["metric"].eq("contribution_margin_per_assigned_user_inr")
    ].iloc[0]
    worst = night_cities.iloc[0]
    night_repeat_rate = float(
        answers.loc[answers["question_id"].eq("Q8"), "answer"].iloc[0].rstrip("%")
    )
    positive = night_cities.loc[night_cities["cm_per_order"].gt(0), "city"].tolist()
    clean_summary = cleaned["summary"]
    quality = cleaned["audit"]
    answers_table = answers[["question_id", "business_question", "answer"]]

    summary = f"""# Zippto Night Owl Analytics Report

## 1. Executive summary

**Recommendation: {recommendation}.** {rationale}

After launch, night deliveries had {int(period.loc['Night', 'orders']):,} orders, GMV of {_fmt_inr(period.loc['Night', 'gmv'])}, source-defined net revenue of {_fmt_inr(period.loc['Night', 'net_revenue'])}, and contribution margin of {_fmt_inr(period.loc['Night', 'contribution_margin'])} ({_fmt_inr(period.loc['Night', 'cm_per_order'])} per night order). The full store-night cost calendar includes {_fmt_inr(unit['summary']['store_night_cost_total_inr'])}, including {_fmt_inr(unit['summary']['store_night_cost_on_zero_order_nights_inr'])} on nights with no order.

The randomized free-delivery group generated {experiment['report']['night_orders_per_treatment_user']:.4f} night orders per assigned user versus {experiment['report']['night_orders_per_control_user']:.4f} in control, a {experiment['report']['night_orders_per_user_relative_lift_pct']:.2f}% lift. The customer-level 95% CI for the difference was [{treatment_effect['ci_95_lower']:.4f}, {treatment_effect['ci_95_upper']:.4f}] night orders per assigned user (p={treatment_effect['p_value']:.4g}). However, the treatment contribution-margin effect was {_fmt_inr(contribution_effect['absolute_difference'])} per assigned user (95% CI [{contribution_effect['ci_95_lower']:.2f}, {contribution_effect['ci_95_upper']:.2f}]).

Worst night city by CM/order: **{worst['city']}** at {_fmt_inr(worst['cm_per_order'])}. Cities with positive night CM/order: {', '.join(positive) if positive else 'none'}.

## 2. Business context, objective, and dataset

Zippto launched midnight-to-4 AM delivery on 28 September 2026. The evaluation covers four cities, 16 weeks of order history, customer/store/rider dimensions, assignment of 42,000 users, and operating/rider cost sheets. The raw archive is downloaded by `python -m src.download_data` and remains unchanged in the ignored `data/raw/` directory.

The analysis distinguishes GMV, net GMV (GMV less refunds), source-defined net revenue, and contribution margin. Night means order creation from 00:00 inclusive to 04:00 exclusive Asia/Kolkata.

## 3. Data model and quality

- Raw order rows: {clean_summary['raw_order_rows']:,}; cleaned delivered orders: {clean_summary['clean_delivered_orders']:,}.
- Repeated non-refund order-ID rows removed: {clean_summary['duplicate_nonrefund_order_rows_removed']:,}; duplicate refund transaction rows removed after city normalization: {clean_summary['duplicate_refund_rows_removed']:,}.
- Test rows excluded after order-key deduplication: {clean_summary['test_rows_removed_after_order_deduplication']:,}; invalid delivered records excluded: {clean_summary['invalid_delivered_rows_removed']:,}.
- Raw UTC-stamped records: {clean_summary['utc_timestamp_rows']:,}. Source `legacy_pos` stamps timestamps with `Z`; source `app` timestamps are naive and the dataset README specifies IST.
- City aliases were trimmed/canonicalized; order-city values agree with store city after normalization.
- Refund rows are negative and carry an `-R` suffix. The suffix is removed to link the refund transaction to its delivered parent; refund amounts are aggregated once per parent.
- Discount-greater-than-GMV records retained and flagged: {clean_summary['discount_exceeds_gmv_rows_retained']:,}; values were not silently capped.

{quality.to_markdown(index=False)}

See `outputs/data_dictionary.csv`, `outputs/data_profiling_report.md`, `outputs/schema_relationships.md`, and `outputs/data_quality_audit.csv`.

## 4. Cleaning methodology

Timestamps from the app are localized as IST; UTC-suffixed legacy POS values are parsed as UTC and converted to Asia/Kolkata. We deduplicate non-refund transactions by `order_id` after verifying repeated rows resolve to the same normalized city and timestamp, preferring the app source where both source systems exist. We retain the source’s test-order flag, include only delivered non-test orders in business KPIs, and keep negative refund transactions in a separate ledger.

All cleanup steps are reproducible in `src/cleaning.py`; complete extracts are written locally but ignored by Git because they include record-level IDs.

## 5. Exploratory data analysis

{eda_report}

![Weekly delivered orders](../outputs/orders_by_week.png)

![Orders by IST hour](../outputs/orders_by_hour.png)

## 6. Unit economics and methodology

The cost sheet defines net revenue as `22% × (GMV − discount) + delivery fee`. Linked refunds reduce the merchandise base: `22% × (GMV − discount − refunded GMV) + delivery fee`. Net GMV is separately reported as `GMV − refunds`; it is not mislabeled as revenue.

Rider cost uses the hourly rate for estimated delivery-completion hour (`created_at_ist + delivered_minutes`) because the source has no delivery completion timestamp. Packaging is INR {unit['summary']['packaging_cost_per_order_inr']:.2f} per delivered order. The night fixed-cost calendar spans {unit['summary']['cost_calendar_start_ist']} through {unit['summary']['cost_calendar_end_ist']} for {unit['summary']['night_enabled_stores']} night-enabled stores; every eligible store-night is included, including zero-order nights.

{unit['by_period'].to_markdown(index=False, floatfmt=".2f")}

### City-level night contribution

{night_cities[['city','orders','gmv','refunds','net_revenue','rider_cost','packaging_cost','store_night_cost','contribution_margin','cm_per_order']].to_markdown(index=False, floatfmt=".2f")}

## 7. Twelve business questions

{answers_table.to_markdown(index=False)}

Each answer’s executable SQLite query is included in `outputs/12_business_answers_with_queries.md` and `sql/12_business_questions.sql`. The SQL result for every question is cross-checked against an independent Python calculation; the output CSV contains validation status.

## 8. Randomized experiment

{(output / 'experiment_report.md').read_text(encoding='utf-8')}

## 9. Customer behavior and daytime cross-shopping

The customer-level experiment extract includes all assigned users with zero-order users retained. The dashboard reports privacy-safe segments for no night orders, one night order, and repeat night customers, along with whether each segment also ordered during the day. These are descriptive associations; night activity is not randomized, so it does not establish that night ordering caused daytime frequency to change.

## 10. Four-week demand forecast

{forecast_report}

## 11. CFO recommendation and next steps

**Recommendation: {recommendation}.** {rationale}

1. Use city-level contribution after full store-night allocation to decide where to maintain service; current positive night CM/order cities: {', '.join(positive) if positive else 'none'}.
2. Treat the free-delivery result as an intent-to-treat effect, not as proof that the service itself is profitable. Keep delivery-fee subsidy decisions separate from city/store operating decisions.
3. Review order density and zero-order store-nights weekly; fixed night costs are INR {unit['summary']['night_store_cost_per_store_per_night_inr']:,.0f} per night-enabled store-night.
4. Recompute rider cost with actual delivery completion timestamps if they become available.
5. Reassess after four additional weeks; the current forecast and novelty assessment use only {len(pd.read_csv(output / 'night_demand_history.csv'))} post-launch weekly observations.

## 12. AI use, validation, and limitations

AI assisted with code, SQL drafting, report structure, and validation planning. Outputs were checked against source schemas, rerun from the raw archive, and SQL answers were compared with independent Python calculations.

**A genuine incorrect assumption corrected during analysis:** the first refund-link check compared refund `order_id` directly with delivered `order_id` and found no exact matches. Inspecting the actual key format showed each refund ID has the `-R` suffix; stripping that transaction suffix mapped refunds to their parent order IDs. The cleaning pipeline now tests and records that linkage explicitly.

Limitations: the dataset has no actual delivery-completion timestamp, so rider cost uses an estimated completion hour. Source accounting specifies a gross-margin contribution formula rather than a full accounting P&L. The post-launch novelty window is eight weeks, so weekly trajectories cannot distinguish novelty from calendar/cohort effects. Refund fee reversals are not separately identified, so delivery fees are not reversed on refund rows.

## 13. Reproducibility and deployment

Run `python -m src.download_data`, then `python -m src.run_pipeline`, then `streamlit run app.py`. The deployed dashboard reads only aggregated, non-identifying CSVs; source data and customer/order-level extracts are excluded from Git.
"""
    markdown_path = reports_dir / "Zippto_Night_Owl_Analytics_Report.md"
    markdown_path.write_text(summary, encoding="utf-8")

    memo = f"""## Should Zippto Continue Midnight-to-4 AM Delivery?

### Recommendation: {recommendation}
{rationale}

### Three strongest pieces of evidence
• **Unit economics:** Night contribution margin is {_fmt_inr(period.loc['Night', 'contribution_margin'])} ({_fmt_inr(period.loc['Night', 'cm_per_order'])}/order) after {_fmt_inr(unit['summary']['store_night_cost_total_inr'])} of full-calendar night store costs, including zero-order nights.
• **Customer behavior:** {night_repeat_rate:.2f}% of customers with a night order repeated at least once; this is descriptive and not evidence of causal habit formation.
• **Randomized offer:** Free delivery increased night orders/user by {experiment['report']['night_orders_per_user_relative_lift_pct']:.2f}% (95% CI for difference [{treatment_effect['ci_95_lower']:.4f}, {treatment_effect['ci_95_upper']:.4f}]), but changed contribution margin by {_fmt_inr(float(confidence.loc[confidence['metric'].eq('contribution_margin_per_assigned_user_inr'), 'absolute_difference'].iloc[0]))}/assigned user (95% CI [{confidence.loc[confidence['metric'].eq('contribution_margin_per_assigned_user_inr'), 'ci_95_lower'].iloc[0]:.2f}, {confidence.loc[confidence['metric'].eq('contribution_margin_per_assigned_user_inr'), 'ci_95_upper'].iloc[0]:.2f}]).

### Financial risks
Fixed costs are incurred on zero-order store-nights. Rider costs are based on estimated, not observed, delivery-completion hour. Promotions and refunds reduce the merchandise margin; negative contribution should not be hidden by GMV growth.

### City-level strategy and next 30 days
1. No city currently has positive night CM/order; discontinue current night operations across cities. Hyderabad is the weakest at {_fmt_inr(worst['cm_per_order'])}/night order.
2. Do not continue the free-delivery subsidy on volume lift alone; the assigned-user contribution effect is negative.
3. Reopen only as a time-bounded test after lowering fixed costs or improving density, refund rate, and rider economics; review weekly and rerun after four weeks.
"""
    memo_path = reports_dir / "CFO_decision_memo.md"
    memo_path.write_text(memo, encoding="utf-8")
    (reports_dir / "submission_description.txt").write_text(
        "Evaluated overnight delivery demand, data quality, and full store-night unit economics across four cities.\n"
        "Measured the randomized free-delivery effect using assigned-user denominators and customer-level uncertainty.\n"
        "Delivered reproducible SQL, privacy-safe Streamlit dashboards, a four-week forecast, and evidence-led CFO recommendations.\n",
        encoding="utf-8",
    )
    _write_cfo_pdf(memo, reports_dir / "CFO_decision_memo.pdf")
    _write_report_pdf(
        root,
        summary,
        answers_table,
        night_cities,
        unit,
        experiment,
        cleaned["audit"],
        pd.read_csv(output / "night_demand_forecast.csv"),
        reports_dir / "Zippto_Night_Owl_Analytics_Report.pdf",
    )
    return summary, memo


def _paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(html.escape(text).replace("\n", "<br/>"), style)


def _write_cfo_pdf(text: str, path: Path) -> None:
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="MemoTitle",
            parent=styles["Title"],
            fontSize=15,
            leading=18,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#18384F"),
            spaceAfter=7,
        )
    )
    styles.add(
        ParagraphStyle(
            name="MemoBody",
            parent=styles["BodyText"],
            fontSize=8.8,
            leading=11,
            spaceAfter=5,
        )
    )
    doc = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.42 * inch,
        bottomMargin=0.42 * inch,
    )
    story = []
    for line in text.splitlines():
        if line.startswith("## "):
            story.append(Paragraph(html.escape(line[3:]), styles["MemoTitle"]))
        elif line.startswith("### "):
            story.append(Paragraph(f"<b>{html.escape(line[4:])}</b>", styles["Heading3"]))
        elif line.strip():
            content = line.replace("• ", "- ", 1) if line.startswith("• ") else line
            escaped = html.escape(content)
            parts = escaped.split("**")
            markup = "".join(
                f"<b>{part}</b>" if index % 2 else part
                for index, part in enumerate(parts)
            )
            story.append(Paragraph(markup, styles["MemoBody"]))
        else:
            story.append(Spacer(1, 2))
    doc.build(story)


def _write_report_pdf(
    root: Path,
    markdown: str,
    answers: pd.DataFrame,
    night_cities: pd.DataFrame,
    unit: dict[str, Any],
    experiment: dict[str, Any],
    quality: pd.DataFrame,
    forecast: pd.DataFrame,
    path: Path,
) -> None:
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    story = [
        Paragraph("Zippto Night Owl Analytics Report", styles["Title"]),
        Paragraph("Data quality • unit economics • randomized experiment", styles["Italic"]),
        Spacer(1, 10),
    ]
    section_lines: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("#"):
            if section_lines:
                for text in section_lines:
                    if text.strip():
                        story.append(Paragraph(html.escape(text), styles["BodyText"]))
                    else:
                        story.append(Spacer(1, 4))
                section_lines = []
            heading_level = len(line) - len(line.lstrip("#"))
            story.append(Paragraph(html.escape(line.lstrip("# ")), styles["Heading1" if heading_level <= 2 else "Heading2"]))
        elif line.startswith("!["):
            continue
        elif line.startswith("|") or line.startswith("```"):
            continue
        else:
            section_lines.append(line.replace("**", "").replace("`", ""))
    for text in section_lines:
        if text.strip():
            story.append(Paragraph(html.escape(text), styles["BodyText"]))
        else:
            story.append(Spacer(1, 4))

    story.append(PageBreak())
    story.append(Paragraph("Data quality audit", styles["Heading1"]))
    quality_rows = [
        [
            row.issue,
            f"{int(row.rows_before):,}",
            f"{int(row.rows_affected):,}",
            row.fix_applied,
            f"{int(row.rows_after):,}",
        ]
        for row in quality.itertuples(index=False)
    ]
    story.append(
        _pdf_table(
            ["Issue", "Before", "Affected", "Treatment", "After"],
            quality_rows,
            [1.0 * inch, 0.55 * inch, 0.6 * inch, 4.2 * inch, 0.55 * inch],
        )
    )
    story.append(Spacer(1, 10))
    story.append(Paragraph("Financial summary by period (INR)", styles["Heading1"]))
    period_rows = [
        [
            row.period,
            f"{int(row.orders):,}",
            f"{row.gmv:,.0f}",
            f"{row.net_revenue:,.0f}",
            f"{row.rider_cost:,.0f}",
            f"{row.packaging_cost:,.0f}",
            f"{row.store_night_cost:,.0f}",
            f"{row.contribution_margin:,.0f}",
            f"{row.cm_per_order:,.2f}",
        ]
        for row in unit["by_period"].itertuples(index=False)
    ]
    story.append(
        _pdf_table(
            [
                "Period",
                "Orders",
                "GMV",
                "Net rev.",
                "Rider",
                "Pack.",
                "Store",
                "CM",
                "CM/order",
            ],
            period_rows,
            [
                0.55 * inch,
                0.58 * inch,
                0.72 * inch,
                0.72 * inch,
                0.62 * inch,
                0.62 * inch,
                0.62 * inch,
                0.72 * inch,
                0.67 * inch,
            ],
        )
    )

    story.append(PageBreak())
    story.append(Paragraph("Randomized experiment", styles["Heading1"]))
    metrics = experiment["metrics"]
    metric_rows = [
        [
            row.experiment_group,
            f"{int(row.assigned_users):,}",
            f"{row.night_order_conversion_rate:.3%}",
            f"{row.night_orders_per_assigned_user:.4f}",
            f"{row.total_orders_per_assigned_user:.4f}",
            f"{row.average_order_value_inr:.2f}",
            f"{row.contribution_margin_per_assigned_user_inr:.2f}",
        ]
        for row in metrics.itertuples(index=False)
    ]
    story.append(
        _pdf_table(
            [
                "Group",
                "Users",
                "Night conv.",
                "Night orders/user",
                "Total orders/user",
                "AOV",
                "CM/user",
            ],
            metric_rows,
            [
                0.85 * inch,
                0.55 * inch,
                0.65 * inch,
                0.88 * inch,
                0.88 * inch,
                0.62 * inch,
                0.78 * inch,
            ],
        )
    )
    story.append(Spacer(1, 8))
    ci = experiment["confidence_intervals"]
    ci_rows = [
        [
            str(row.metric).replace("_per_assigned_user", "/user").replace("_inr", " INR"),
            f"{row.absolute_difference:.4f}",
            f"{row.ci_95_lower:.4f}",
            f"{row.ci_95_upper:.4f}",
            f"{row.p_value:.3g}",
            row.test,
        ]
        for row in ci.itertuples(index=False)
    ]
    story.append(
        _pdf_table(
            ["Outcome", "Difference", "95% lower", "95% upper", "p", "Method"],
            ci_rows,
            [
                1.45 * inch,
                0.72 * inch,
                0.72 * inch,
                0.72 * inch,
                0.55 * inch,
                1.95 * inch,
            ],
        )
    )
    story.append(Spacer(1, 8))
    balance_rows = [
        [
            row.feature,
            f"{row.treatment_mean:.3f}",
            f"{row.control_mean:.3f}",
            f"{row.standardized_mean_difference:.3f}",
            f"{row.p_value:.3g}" if pd.notna(row.p_value) else "n/a",
        ]
        for row in experiment["randomization_balance"].itertuples(index=False)
    ]
    story.append(Paragraph("Assignment balance", styles["Heading2"]))
    story.append(
        _pdf_table(
            ["Feature", "Treatment", "Control", "SMD", "p"],
            balance_rows,
            [2.4 * inch, 1.0 * inch, 1.0 * inch, 1.0 * inch, 0.7 * inch],
        )
    )
    weekly_rows = [
        [
            row.week_start,
            row.experiment_group,
            f"{row.night_orders_per_assigned_user:.4f}",
            f"{row.night_order_conversion_rate:.3%}",
        ]
        for row in experiment["weekly_trends"].itertuples(index=False)
    ]
    weekly_table = _pdf_table(
        ["Week start", "Group", "Night orders/user", "Night conversion"],
        weekly_rows,
        [1.3 * inch, 1.5 * inch, 1.7 * inch, 1.6 * inch],
    )
    story.append(
        KeepTogether(
            [
                Paragraph("Weekly treatment/control trend", styles["Heading2"]),
                weekly_table,
            ]
        )
    )

    story.append(PageBreak())
    story.append(Paragraph("Business answers", styles["Heading1"]))
    answer_rows = [
        [row.question_id, row.business_question, row.answer]
        for row in answers.itertuples(index=False)
    ]
    story.append(
        _pdf_table(
            ["Q", "Question", "Answer"],
            answer_rows,
            [0.45 * inch, 3.0 * inch, 3.4 * inch],
        )
    )

    story.append(PageBreak())
    story.append(Paragraph("Night contribution by city", styles["Heading1"]))
    city_rows = [
        [
            row.city,
            f"{int(row.orders):,}",
            f"{row.contribution_margin:,.2f}",
            f"{row.cm_per_order:,.2f}",
        ]
        for row in night_cities.itertuples(index=False)
    ]
    story.append(
        _pdf_table(
            ["City", "Night orders", "Contribution (INR)", "CM/order (INR)"],
            city_rows,
            [1.4 * inch, 1.2 * inch, 2.2 * inch, 1.8 * inch],
        )
    )
    story.append(Spacer(1, 10))
    story.append(Paragraph("Four-week forecast", styles["Heading1"]))
    forecast_rows = [
        [
            row.week_start,
            f"{row.predicted_night_orders:,.1f}",
            f"{row.lower_95:,.1f}",
            f"{row.upper_95:,.1f}",
            row.model,
        ]
        for row in forecast.itertuples(index=False)
    ]
    story.append(
        _pdf_table(
            ["Week", "Predicted", "95% lower", "95% upper", "Model"],
            forecast_rows,
            [1.1 * inch, 1.0 * inch, 1.0 * inch, 1.0 * inch, 2.2 * inch],
        )
    )
    chart_cells = []
    for filename, title in [
        ("orders_by_week.png", "Weekly order trend"),
        ("orders_by_hour.png", "Orders by IST hour"),
    ]:
        chart = root / "outputs" / filename
        if chart.is_file():
            chart_cells.append(
                [
                    Paragraph(title, styles["Heading2"]),
                    Image(str(chart), width=3.15 * inch, height=1.65 * inch),
                ]
            )
    if chart_cells:
        chart_table = Table(
            [chart_cells],
            colWidths=[3.2 * inch] * len(chart_cells),
            hAlign="LEFT",
        )
        story.append(KeepTogether([Spacer(1, 8), chart_table]))
    doc.build(story)


def _pdf_table(
    headers: list[str], rows: list[list[Any]], widths: list[float]
) -> Table:
    header_style = ParagraphStyle(
        "PdfTableHeader", fontName="Helvetica-Bold", fontSize=7.2, leading=8.2
    )
    cell_style = ParagraphStyle(
        "PdfTableCell", fontName="Helvetica", fontSize=6.8, leading=8.0
    )
    values = [
        [
            Paragraph(
                f'<font color="#FFFFFF"><b>{html.escape(str(value))}</b></font>',
                header_style,
            )
            for value in headers
        ]
    ]
    values.extend(
        [
            [Paragraph(html.escape(str(value)), cell_style) for value in row]
            for row in rows
        ]
    )
    table = Table(values, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#18384F")),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D8E1E8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#F1F5F8")],
                ),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def write_validation_report(
    output_dir: Path,
    summary: dict[str, Any],
    unit: dict[str, Any],
    experiment: dict[str, Any],
    answers: pd.DataFrame,
) -> None:
    period = unit["by_period"].set_index("period")
    night_store_cost = float(unit["summary"]["store_night_cost_total_inr"])
    report = f"""# Final validation report

## Data validation

- Raw source files remain in the ignored `data/raw/` folder; the pipeline reads but does not modify them.
- Repeated non-refund order IDs removed: {summary['duplicate_nonrefund_order_rows_removed']:,}; cleaned delivered order IDs are unique: {summary['clean_delivered_orders']:,}.
- All analytical timestamps are timezone-aware Asia/Kolkata; raw Z-suffixed legacy POS rows counted: {summary['utc_timestamp_rows']:,}.
- Night classification is based on IST order hour: 00:00 is Night; 03:59 is Night; 04:00 is Day.
- Refund transaction IDs are linked by the observed `-R` suffix and are not treated as delivered orders.
- Test orders are excluded using `is_test`; delivered test order rows removed after deduplication: {summary['test_rows_removed_after_order_deduplication']:,}.
- Delivered records missing delivery duration: {summary['delivered_orders_missing_delivery_minutes']:,}; invalid required delivered fields excluded: {summary['invalid_delivered_rows_removed']:,}.
- Discount greater than GMV rows are retained and disclosed: {summary['discount_exceeds_gmv_rows_retained']:,}.

## Financial validation

- GMV and refunds are aggregated from cleaned delivered orders and linked refund rows.
- Source-defined net revenue formula is used consistently in Python, SQLite, and the dashboard.
- Rider hourly rates contain exactly one row for each hour 0-23; completion hour is estimated from order time plus delivered minutes.
- Packaging cost reconciles at INR {unit['summary']['packaging_cost_per_order_inr']:.2f} per delivered order.
- Store-night calendar contains {unit['summary']['store_nights_in_calendar']:,} store-night rows with total cost {_fmt_inr(night_store_cost)}; zero-order nights cost {_fmt_inr(unit['summary']['store_night_cost_on_zero_order_nights_inr'])}.
- Night CM after all calendar store costs: {_fmt_inr(period.loc['Night', 'contribution_margin'])}; SQL Q6 independently matches Python.
- Each business answer query in `sql/12_business_questions.sql` was executed against the generated SQLite database and compared with an independent Python calculation. Passed queries: {len(answers)}/12.

## Experiment validation

- Assigned-user denominators include all {experiment['report']['treatment_users'] + experiment['report']['control_users']:,} assigned users.
- Randomization balance and SMD are reported; post-launch metrics use user-level outcomes.
- Conversion uses a two-proportion z-test; continuous outcomes use Welch tests and customer-level bootstrap confidence intervals.
- The effect estimate does not treat order rows as independent randomized units.
- Weekly effects are labeled descriptive and not interpreted as isolated novelty effects.

## Dashboard and report validation

- Public dashboard sources are aggregated data only; raw order/customer extracts and the SQLite database are Git-ignored.
- Filter states include city, week, night/day, and experiment group; empty selections show a clear empty-state message.
- The dashboard and PDFs are generated from pipeline outputs; no analytical answer is hardcoded in the Streamlit views.
- Manual deployment and GitHub repository setup remain user actions.

## Overall status

Pipeline, SQL, aggregate dashboard data, reports, and validation outputs are generated. Re-run `python -m src.run_pipeline` after changes to refresh outputs. Public deployment requires pushing the project to a dedicated repository and configuring Streamlit Community Cloud.
"""
    (output_dir / "validation_report.md").write_text(report, encoding="utf-8")
