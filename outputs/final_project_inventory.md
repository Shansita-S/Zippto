# Final project inventory and verification

Audit date: 2026-12-25. Verification used the v1.1 source archive, a fresh pipeline run, the generated SQLite database and aggregates, local Streamlit navigation, and the project test suite. `PASS` means evidence was observed; it does not imply public deployment.

| Component | Status | Evidence | Remaining issue |
|---|---|---|---|
| Data ingestion | PASS | `src/ingestion.py` loads the supplied order, dimension, assignment and cost files; `python -m src.run_pipeline` completed. | The clean environment must run the documented download step. |
| Raw data preservation | PASS | Pipeline reads `data/raw/source`; source files are Git-ignored and the source archive was not edited. | Keep raw data out of future commits. |
| Cleaning and data quality | PASS | 340,249 raw rows reconciled to 316,981 delivered orders; IDs unique; the cleaner now stops on conflicting duplicate business fields. | Refund reversals of delivery fees are not separately identified in the source. |
| Data dictionary / schema relationships | PASS | `outputs/data_dictionary.csv`, `outputs/schema_relationships.md`, generated from loaded schemas. | Definitions are concise rather than exhaustive. |
| EDA | PARTIAL | EDA aggregates, charts and insights are generated. `notebooks/01_eda.ipynb` is a short output-inspection notebook, not a complete independently executable EDA narrative. | Expand and execute the notebook for an evaluator-facing analysis. |
| SQL schema and transformations | PASS | `sql/schema.sql` creates the analytical schema; the pipeline loads tables into SQLite. |
| Twelve business questions | PASS | All 12 queries in `sql/12_business_questions.sql` executed against the generated database; the result set has 12 Python-validation records. Q12 now checks group sizes, counts, rates and lift. |
| Unit economics | PASS | Period, city, hour and store-night tables reconcile to source cost rates; calendar has 896 nights. | Rider cost uses estimated completion hour; this is not a full P&L. |
| Experiment analysis | PARTIAL | Assigned-user denominators, balance/SMD, per-user outcomes, tests, CIs and weekly trends exist and regenerate. | No multiple-comparison adjustment or formal power/attrition/cross-contamination audit is implemented. |
| Statistical tests and uncertainty | PASS | Conversion uses a two-proportion z-test; continuous outcomes use user-level Welch tests and customer bootstrap CIs. | Interpret secondary outcomes as exploratory; no multiplicity correction. |
| Weekly novelty analysis | PARTIAL | Eight weekly treatment/control rates are calculated; report explicitly calls them descriptive. | Eight weeks cannot identify novelty separately from calendar/cohort changes. |
| Dashboard | PARTIAL | Local browser run loaded all six pages without runtime exceptions; Unit Economics displayed the order-level table and 100-row paging. Selecting Bengaluru updated the overview KPIs and city chart. | Not publicly deployed; store-reset behavior, empty experiment-group state, all filter combinations, and mobile layout were not fully verified. |
| Data-quality report | PASS | Profiling, cleaning audit, validation and new final audit outputs generated from raw data. |
| CFO memo | PASS | Extracted text from the generated PDF; one page and contains recommendation, evidence, risk and city/action sections. |
| Full analytical report | PARTIAL | PDF is 9 pages and Markdown contains the required analytical sections. Text extraction found content on each page; both charts are together on the final page. | Detailed visual clipping and chart scaling were not exhaustively reviewed. |
| AI judgment | PASS | Report describes AI-assisted tasks and the actual `-R` refund-ID assumption that was found and corrected. |
| Daytime cross-shopping bonus | PARTIAL | Aggregated customer segments include day/night behavior and are described as associations. | Does not establish causal daytime effects or fully adjust comparison for tenure/pre-period behavior. |
| Four-week forecast bonus | PARTIAL | Time-ordered two-week holdout compared a four-week mean with Holt trend; four forecasts and indicative bands generated. | Only eight post-launch weeks and two holdout residuals; intervals are not calibrated guarantees. |
| Ask the Data bonus | PARTIAL | Dashboard selects among 12 validated answers; it does not run arbitrary SQL. | This is a fixed-question selector, not natural-language querying. |
| Automated tests | PASS | Existing suite plus `tests/test_final_acceptance.py`; see final pytest result. |
| Dependencies and setup | PARTIAL | `requirements.txt` and PowerShell installation/run steps exist. | Dependencies are lower-bounded, not locked to a fully reproducible resolution. |
| Security/privacy | PASS (current tree) | Raw data, cleaned row-level extracts, DB, `.env`, and Streamlit secrets are ignored; public repository tree has no such paths. | This audit checked the current public tree, not every historical blob for arbitrary secret strings. |
| GitHub repository | PASS (remote snapshot) | `https://github.com/Shansita-S/Zippto` returned public metadata; SQL, source, README and reports are present; creation timestamp meets the stated date condition. | The current local workspace has no commits and all project files are untracked; audit fixes/reports have not been pushed, so the remote may not match this audited working tree. |
| Live public dashboard | FAIL | No public dashboard URL is configured or documented; local Streamlit is not a deployment. | Deploy and test a public Streamlit URL. |
| Public report link | PASS | Both PDFs are present in the public GitHub tree and open as repository files. | A dedicated stable public report host is not configured. |

## Public artifacts

- Repository: <https://github.com/Shansita-S/Zippto>
- Full report: <https://github.com/Shansita-S/Zippto/blob/main/reports/Zippto_Night_Owl_Analytics_Report.pdf>
- CFO memo: <https://github.com/Shansita-S/Zippto/blob/main/reports/CFO_decision_memo.pdf>

No dashboard deployment URL was found or claimed.
