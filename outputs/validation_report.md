# Final validation report

## Data validation

- Raw source files remain in the ignored `data/raw/` folder; the pipeline reads but does not modify them.
- Repeated non-refund order IDs removed: 3,579; cleaned delivered order IDs are unique: 316,981.
- All analytical timestamps are timezone-aware Asia/Kolkata; raw Z-suffixed legacy POS rows counted: 102,224.
- Night classification is based on IST order hour: 00:00 is Night; 03:59 is Night; 04:00 is Day.
- Refund transaction IDs are linked by the observed `-R` suffix and are not treated as delivered orders.
- Test orders are excluded using `is_test`; delivered test order rows removed after deduplication: 900.
- Delivered records missing delivery duration: 0; invalid required delivered fields excluded: 0.
- Discount greater than GMV rows are retained and disclosed: 0.

## Financial validation

- GMV and refunds are aggregated from cleaned delivered orders and linked refund rows.
- Source-defined net revenue formula is used consistently in Python, SQLite, and the dashboard.
- Rider hourly rates contain exactly one row for each hour 0-23; completion hour is estimated from order time plus delivered minutes.
- Packaging cost reconciles at INR 7.00 per delivered order.
- Store-night calendar contains 896 store-night rows with total cost INR 2,060,800.00; zero-order nights cost INR 0.00.
- Night CM after all calendar store costs: INR -705,342.19; SQL Q6 independently matches Python.
- Each business answer query in `sql/12_business_questions.sql` was executed against the generated SQLite database and compared with an independent Python calculation. Passed queries: 12/12.

## Experiment validation

- Assigned-user denominators include all 42,000 assigned users.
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
