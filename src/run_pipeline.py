from __future__ import annotations

import json
from pathlib import Path

import nbformat
import pandas as pd

from src.business_answers import run_business_answers
from src.cleaning import IST, LAUNCH_DATE, clean_sources, write_cleaning_outputs
from src.dashboard_data import create_dashboard_aggregates
from src.eda import create_eda_outputs
from src.experiment_analysis import analyze_experiment, write_experiment_outputs
from src.forecasting import forecast_night_demand
from src.ingestion import load_sources, write_discovery_outputs
from src.reporting import build_reports, write_validation_report
from src.unit_economics import calculate_unit_economics, write_unit_economics_outputs

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "data" / "raw" / "source"
OUTPUT_DIR = ROOT / "outputs"


def _write_notebooks() -> None:
    notebook_dir = ROOT / "notebooks"
    notebook_dir.mkdir(parents=True, exist_ok=True)
    templates = {
        "01_eda.ipynb": (
            "Exploratory data analysis",
            "Review cleaned delivered-order aggregates, trends, customer frequency, and delivery quality.",
            [
                "from pathlib import Path",
                "import pandas as pd",
                "output = Path('../outputs')",
                "weekly = pd.read_csv(output / 'eda_orders_by_week.csv')",
                "city = pd.read_csv(output / 'eda_orders_by_city.csv')",
                "hourly = pd.read_csv(output / 'eda_orders_by_hour.csv')",
                "weekly.head()",
            ],
        ),
        "02_unit_economics.ipynb": (
            "Unit economics",
            "Inspect revenue, variable costs, and the complete store-night cost reconciliation.",
            [
                "from pathlib import Path",
                "import pandas as pd",
                "output = Path('../outputs')",
                "period = pd.read_csv(output / 'unit_economics_by_period.csv')",
                "city = pd.read_csv(output / 'unit_economics_by_city_period.csv')",
                "store_nights = pd.read_csv(output / 'store_night_cost_reconciliation.csv')",
                "period",
            ],
        ),
        "03_experiment_analysis.ipynb": (
            "Randomized experiment analysis",
            "Inspect all-assigned-user treatment metrics, uncertainty, balance, and weekly trends.",
            [
                "from pathlib import Path",
                "import pandas as pd",
                "output = Path('../outputs')",
                "metrics = pd.read_csv(output / 'experiment_metrics.csv')",
                "intervals = pd.read_csv(output / 'experiment_confidence_intervals.csv')",
                "balance = pd.read_csv(output / 'randomization_balance.csv')",
                "metrics",
            ],
        ),
    }
    for filename, (title, description, code) in templates.items():
        notebook = nbformat.v4.new_notebook(
            cells=[
                nbformat.v4.new_markdown_cell(f"# {title}\n\n{description}"),
                nbformat.v4.new_code_cell("\n".join(code)),
            ],
            metadata={
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3",
                }
            },
        )
        nbformat.write(notebook, notebook_dir / filename)


def run() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sources = load_sources(SOURCE_DIR)
    write_discovery_outputs(sources, OUTPUT_DIR)

    cleaned = clean_sources(
        sources["orders"],
        sources["customers"],
        sources["stores"],
        sources["riders"],
        sources["assignments"],
        sources["cost_sheet"],
    )
    write_cleaning_outputs(cleaned, OUTPUT_DIR)
    cleaning_json = OUTPUT_DIR / "cleaning_summary.json"
    cleaning_json.write_text(
        json.dumps(cleaned["summary"], indent=2), encoding="utf-8"
    )

    unit = calculate_unit_economics(
        cleaned["orders"],
        cleaned["stores"],
        sources["rider_rates"],
        sources["cost_sheet"],
        LAUNCH_DATE,
    )
    write_unit_economics_outputs(unit, OUTPUT_DIR)
    eda = create_eda_outputs(cleaned["orders"], OUTPUT_DIR)
    eda_report = (OUTPUT_DIR / "eda_insights.md").read_text(encoding="utf-8")

    experiment = analyze_experiment(
        unit["orders"],
        cleaned["customers"],
        cleaned["assignments"],
        LAUNCH_DATE,
        zero_order_store_cost=float(
            unit["summary"]["store_night_cost_on_zero_order_nights_inr"]
        ),
    )
    write_experiment_outputs(experiment, OUTPUT_DIR)
    forecast, forecast_report = forecast_night_demand(
        cleaned["orders"], LAUNCH_DATE, OUTPUT_DIR
    )
    answers = run_business_answers(
        sources,
        cleaned,
        unit,
        experiment,
        OUTPUT_DIR,
        ROOT / "sql" / "12_business_questions.sql",
        ROOT / "sql" / "schema.sql",
    )
    create_dashboard_aggregates(
        unit, experiment, cleaned, eda, answers, OUTPUT_DIR
    )
    _write_notebooks()
    build_reports(
        ROOT,
        sources,
        cleaned,
        unit,
        experiment,
        forecast_report,
        answers,
        eda_report,
    )
    write_validation_report(
        OUTPUT_DIR, cleaned["summary"], unit, experiment, answers
    )
    print(
        f"Pipeline complete: {cleaned['summary']['clean_delivered_orders']:,} "
        f"clean delivered orders; {len(answers)} SQL answers validated; "
        f"{len(forecast)} forecast weeks generated."
    )


if __name__ == "__main__":
    run()
