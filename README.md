# Zippto Night Owl Analytics

Decision-grade analysis of Zippto's midnight-to-4 AM grocery-delivery launch and randomized free-delivery experiment.

## Business problem

Zippto launched overnight delivery in four cities on 28 September 2026. Finance questioned whether the service could cover its rider, packaging, and fixed night-store costs; Growth expected free delivery to build customer habits. This project evaluates demand, repeat behavior, full-calendar unit economics, and assigned-user treatment effects using the supplied 16-week dataset.

## Executive finding

**Recommendation: discontinue the current overnight service and free-delivery offer; reconsider only after a measurable cost/density change.**

- The cleaned data contains **316,981** delivered, non-test orders. Since launch there were **29,343 night orders**.
- Night contribution after rider, packaging, and all 896 eligible store-nights was **INR -705,342 (-INR 24.04/order)**. All four city-level night margins were negative; Hyderabad was worst at **-INR 54.35/order**.
- Night customers repeat frequently: **85.72%** of customers with a night order placed at least two. This is descriptive, not proof that overnight service caused habit formation.
- Randomized free delivery increased night orders per assigned user **14.85%** (0.7467 vs 0.6501; 95% CI for difference 0.0682 to 0.1261). But customer-level contribution margin fell **INR 14.42 per assigned user** (95% CI -INR 20.13 to -INR 8.90). More night orders were not profitable incremental value.

See [the executive memo](reports/CFO_decision_memo.pdf), [the full report PDF](reports/Zippto_Night_Owl_Analytics_Report.pdf), and [the Markdown report](reports/Zippto_Night_Owl_Analytics_Report.md). All results are reproducible from the raw archive; no customer or order-level extracts are intended for publication.

## Technology

Python 3, pandas, NumPy, SciPy, Statsmodels, SQLite, Streamlit, Plotly, Matplotlib, ReportLab, and Jupyter notebooks.

## Dataset

Download the v1.1 archive from [the supplied dataset URL](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip). It contains orders, customers, stores, riders, experiment assignments, hourly rider rates, cost definitions, and the 12 business questions.

`src/download_data.py` downloads and extracts the archive to `data/raw/source/`. Raw files are preserved unchanged and excluded from Git. The pipeline also writes record-level cleaned extracts locally; those are Git-ignored because they contain linkable record identifiers. Only aggregated analysis outputs are meant for public deployment.

## Reproduce locally

From the project root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.download_data
python -m src.run_pipeline
streamlit run app.py
```

Run focused checks with:

```powershell
python -m pytest -q tests
```

The first pipeline run downloads the source only if the archive is not already present. It generates the CSV, Markdown, SQLite, notebook, and PDF deliverables listed below. The public dashboard reads only the aggregated CSVs created by the pipeline.

## Project structure

```text
data/
  raw/                         Downloaded, ignored source archive and files
notebooks/
  01_eda.ipynb
  02_unit_economics.ipynb
  03_experiment_analysis.ipynb
src/
  business_answers.py           SQLite execution and Python cross-validation
  cleaning.py                   Reproducible deduplication/timezone/refund handling
  dashboard_data.py             Privacy-safe dashboard aggregates
  dashboard_pages.py            Shared Streamlit page views and filters
  download_data.py              Source archive download/extraction
  eda.py                        Aggregated exploratory analysis and charts
  experiment_analysis.py        Randomization, ITT metrics, CIs, weekly effects
  forecasting.py                Holdout-selected four-week baseline forecast
  ingestion.py                  Source loading, data dictionary, schema notes
  reporting.py                  CFO memo, technical report, validation report
  run_pipeline.py               End-to-end orchestration
  transformations.py            Shared IST date/hour/night/week dimensions
  unit_economics.py              Rider, packaging, and store-night margin model
sql/
  schema.sql
  12_business_questions.sql
pages/                           Six Streamlit dashboard pages
outputs/                         Generated aggregates, audits, SQL answers, reports
reports/                         CFO memo and complete analytical report
tests/                           Focused cleaning, KPI, economics, and experiment tests
app.py
requirements.txt
```

## Cleaning and data-quality methodology

- **Timestamp evidence:** the dataset README specifies that `app` timestamps are IST and `legacy_pos` stamps UTC. Raw app values are naive; legacy values carry a trailing `Z`. Legacy timestamps are parsed as UTC, converted to `Asia/Kolkata`, and all hour classifications use the converted timestamp.
- **Duplicate orders:** deduplicate non-refund rows by `order_id`, retaining one canonical record after city and timestamp normalization. Duplicate records have matching normalized city/time and order facts; the app source is preferred when both source systems exist.
- **Cities:** trim and normalize Bengaluru/Bangalore/BLR, Mumbai/Bombay, Gurugram/Gurgaon, and Hyderabad/Hyd aliases.
- **Refunds:** negative `REFUNDED` transactions are separated from delivered orders. Refund transaction IDs carry `-R`; removing that suffix links them to parent orders. Refund transaction duplicates after city normalization are removed without discarding distinct refund amounts.
- **Tests/statuses:** apply the source `is_test` flag and include delivered orders only. Invalid required fields and unmatched dimensions are counted in the audit and not silently discarded.
- **Night:** 00:00 inclusive to 04:00 exclusive IST. Launch filter is 28 September 2026, 00:00 IST.

See [data profiling](outputs/data_profiling_report.md), [data dictionary](outputs/data_dictionary.csv), [schema relationships](outputs/schema_relationships.md), [data-quality audit](outputs/data_quality_audit.csv), and [cleaning summary](outputs/cleaning_summary.json).

## Financial methodology

The source cost sheet defines net revenue as `22% * (GMV - discount) + delivery fee`. Linked refunds reduce the merchandise base, so the reported calculation is `22% * (GMV - discount - refunded GMV) + delivery fee`. **Net GMV** is separately calculated as `GMV - refunds`; it is not used as a synonym for recognized revenue.

Rider rates are applied to the estimated IST delivery-completion hour (`order creation time + delivered minutes`) because the dataset has no actual completion timestamp. Packaging is INR 7 per delivered order. Each night-enabled store incurs INR 2,300 for every calendar night from launch through the last observed IST date. Costs are split over that store-night's delivered night orders; zero-order nights remain in the reconciliation and are deducted from night totals rather than allocated to a nonexistent order. In this dataset all 896 store-nights had delivered night orders; tests verify zero-order nights are still counted when present.

Outputs include the financial waterfall, city/hour summaries, and complete store-night reconciliation. SQL Q6/Q7 are executed against SQLite and cross-checked against independent Python results.

## Experiment methodology

The randomization unit is the assigned customer. All **42,000** assigned users, including zero-order users, are included in intent-to-treat denominators. Balance includes customer tenure, pre-launch order frequency/GMV, and city distribution, with standardized mean differences and balance tests. Conversion uses a two-proportion z-test; continuous per-user outcomes use Welch tests and customer-level bootstrap confidence intervals. Repeated order rows are not treated as independent randomized observations.

The weekly treatment-control trajectory is descriptive. The observed night-orders/user lift declines from **36.6%** in the first week to approximately **0%** in the final observed week; eight post-launch weeks are not enough to separate novelty, cohort, and calendar effects.

## Dashboard

Run `streamlit run app.py` after the pipeline. The app includes:

1. Executive overview.
2. Night vs day.
3. Unit economics.
4. Experiment analysis.
5. Customer behavior.
6. Data quality.

Applicable pages share city, store, hour-band, week, night/day, and experiment-group filters. The “Ask the Data” control selects from validated SQL/Python answers and never executes arbitrary SQL. Public dashboard data is aggregated and non-identifying. Order-level drill-down is available locally from the Git-ignored private extract; it is unavailable in public deployment so customer-linked records are not exposed. Store-night reconciliation supports store-level financial review.

## Reports and outputs

- `outputs/12_business_answers.csv` and `outputs/12_business_answers_with_queries.md`: all 12 numerical answers and SQL.
- `sql/12_business_questions.sql`: executable SQLite queries.
- `outputs/data_quality_audit.csv`, `outputs/cleaned_orders.csv`, `outputs/cleaned_customers.csv`, `outputs/cleaning_summary.json`.
- `outputs/unit_economics_by_city.csv`, `unit_economics_by_hour.csv`, `unit_economics_by_city_period.csv`, `store_night_cost_reconciliation.csv`.
- `outputs/randomization_balance.csv`, `experiment_metrics.csv`, `experiment_confidence_intervals.csv`, `experiment_weekly_trends.csv`, and `experiment_report.md`.
- `outputs/night_demand_forecast.csv` and `forecast_report.md`.
- `outputs/validation_report.md`.
- `reports/CFO_decision_memo.pdf`, `reports/Zippto_Night_Owl_Analytics_Report.pdf`, and `reports/Zippto_Night_Owl_Analytics_Report.md`.
- Final audit evidence: `outputs/FINAL_SUBMISSION_READINESS_REPORT.md`, `final_project_inventory.md`, `final_data_quality_audit.md`, `final_12_question_validation.csv`, `final_unit_economics_audit.md`, `final_experiment_audit.md`, `final_dashboard_qa.md`, and `final_report_audit.md`.

`cleaned_orders.csv`, `cleaned_customers.csv`, the private working extracts, SQLite database, raw archive, and extracted raw records are Git-ignored. Aggregates used by the dashboard are safe to include.

## Limitations and AI quality review

- The source has no actual delivery completion timestamp; hourly rider cost uses a documented estimate.
- Refund fee reversals are not separately identified; delivery fees are not reversed on refunds.
- The post-launch period is eight weeks, limiting novelty and forecast inference.
- Night-customer repeat behavior is descriptive; only the free-delivery assignment supports the causal ITT analysis.
- AI assisted with code/SQL drafting and report structure. An initial refund-key check incorrectly assumed exact equality between refund and delivered `order_id`; inspection showed the `-R` transaction suffix, and the corrected parent-key mapping was validated against the source rows and SQL outputs.

## Deployment

No public repository or deployment is claimed by this project. To deploy manually:

1. Create a dedicated GitHub repository for this project and push the project directory after reviewing `git status` and confirming no raw/record-level files are staged.
2. Confirm the generated aggregate CSVs are included; do not add `data/raw/`, `outputs/cleaned_orders.csv`, `outputs/cleaned_customers.csv`, private extracts, or the SQLite database.
3. Sign in to Streamlit Community Cloud, authorize the repository, select the intended branch and `app.py`, and deploy.
4. The dashboard requires no API keys or secrets. If deployment is private, configure access in Streamlit Cloud; repository visibility and deployment access are manual choices.
5. Verify the hosted page after deployment before describing it as public. Dashboard screenshots belong in `assets/screenshots/`; they are generated during local visual validation and are not fabricated.

The repository creation, GitHub authentication, push, and Streamlit deployment require your manual confirmation; none have been performed.
