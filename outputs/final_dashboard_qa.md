# Final dashboard QA

## Runtime and page coverage

Started locally with `python -m streamlit run app.py --server.headless true --server.port 8501`. Browser QA confirmed navigation and page headings for:

| Page | Result |
|---|---|
| Executive Overview | Loaded, no Streamlit exception |
| Night vs Day | Loaded, no Streamlit exception |
| Unit Economics | Loaded; store-night table and local order drill-down rendered |
| Experiment Analysis | Loaded, no Streamlit exception |
| Customer Behaviour | Loaded, no Streamlit exception |
| Data Quality | Loaded, no Streamlit exception |

The Unit Economics drill-down reported 100 rows per page and 173,726 matching orders for its current default filters. The public aggregates are not order-level; that drill-down relies on a Git-ignored local extract and is unavailable to public deployment.

## KPIs and filters

The Executive Overview rendered the launch-period default of 173.7k orders, INR 97.0M GMV, INR 95.1M net GMV, INR 558 AOV, INR 13.0M contribution, 16.9% night share, 68.9% on-time and 85.7% night repeat. The selected default weeks are the eight post-launch weeks; the all-16-week Q1 answer is 316,981, intentionally broader.

Sidebar controls for city, store, week, night/day, hour band and experiment group were present. Selecting Bengaluru in the browser changed the city chart and recalculated the overview to 58.7k orders, INR 32.8M GMV, and INR 4.6M contribution. The store-reset behavior after changing cities and the empty experiment-group state were not reliably verified in the browser; full multi-filter combinations are **not fully verified**. Do not mark every filter behavior PASS from its presence alone.

The validated Ask the Data widget is a fixed list of sourced Q&A answers, not natural-language querying and not arbitrary SQL. KPIs are derived from aggregate data, not hardcoded values. Experiment and repeat-rate scopes have explanatory caveats.

## Visual, privacy, deployment

Navigation titles/icons, KPI text and units were readable in the local browser. The latest run logged no `use_container_width` deprecation or private-extract mixed-dtype warnings. Mobile/responsive behavior, chart tooltip accuracy, every axis scale, and table clipping were not exhaustively checked.

Raw orders, cleaned rows, private customer/order extracts, `.env`, Streamlit secrets and the SQLite database are ignored. The public dashboard tree contains aggregates only. No hosted dashboard URL exists in the repository or current app configuration. Local success is not evidence of a public deployment.

## Result

**PARTIAL**: all six local pages load; core pages and local drill-down render. Full interactive filter QA, mobile QA and public deployment remain outstanding.
