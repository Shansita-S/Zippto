# Final submission-readiness report

Audit date: 2026-12-25. The raw-to-report pipeline was rerun after strengthening duplicate-conflict and Q12 validation. Final `python -m pytest -q` result: **10 passed in 63.56s**; `python -m compileall -q app.py src pages tests` passed.

## 1. Overall assessment

**NOT READY TO SUBMIT as a complete public assessment deliverable.** The analytical project is locally reproducible and the named GitHub repository is public with source, SQL, README and PDFs. The local workspace has no commits and its audit fixes/reports are untracked and not pushed, so the public snapshot is not guaranteed to match this final audit. The live public dashboard required by the assessment has not been deployed; all dashboard QA was local. A fixed-question Ask the Data selector is not natural-language querying. These are material submission gaps even though the central SQL, cleaning, financial and experiment results reconcile.

## 2. Requirement scorecard

| Requirement | Weight | Status | Estimated points | Evidence | Issue remaining |
|---|---:|---|---:|---|---|
| M1 Data Quality | 12 | PASS | 11 | 340,249 raw rows reconcile to 316,981 unique delivered orders; 102,224 UTC rows; timezone boundaries, refunds and conflict-free duplicates checked | No actual completion timestamp; some raw non-delivered rows lack duration |
| M2 Unit Economics | 18 | PASS | 16 | INR -705,342 night CM; 896-night INR 2,060,800 fixed-cost reconciliation; city/hour tables | Estimated rider completion hour; source accounting is not full P&L |
| M3 12 Questions | 20 | PASS | 19 | 12 SQL statements executed and Python-validated; final answer table lists all values | Q10/Q11 SQL read cleaning audit counts; independent raw counts are Python-side |
| M4 Experiment Analysis | 20 | PARTIAL | 16 | 42,000 assigned users; balance/SMD; per-user metrics, tests, CIs and weekly trends | No multiplicity adjustment, power analysis or telemetry for attrition/cross-contamination |
| M5 Dashboard | 12 | PARTIAL | 7 | Six local pages load; local order drill-down paginates 100 rows | No public deployment; complete filter interaction/mobile verification incomplete |
| M6 CFO Memo | 10 | PASS | 8 | PDF extraction confirms one-page memo and evidence-backed recommendation; full report is now 9 pages with both charts together | Detailed visual clipping and chart scaling were not exhaustively reviewed |
| M7 AI Judgment | 8 | PASS | 8 | Specific AI-supported tasks and corrected refund `-R` key assumption documented | No major issue |
| **Total** | **100** |  | **85 / 100** |  | **Public dashboard remains a submission blocker** |

Scores estimate analytical quality only; missing public hosting is not hidden by the numeric score.

## 3. Twelve-question validation

| Q | Final answer | Status |
|---|---|---|
| Q1 | 316,981 delivered orders, all 16 weeks | Pass |
| Q2 | Bengaluru INR 32,121,169.32; Mumbai INR 29,161,178.50; Gurugram INR 17,015,338.94; Hyderabad INR 16,814,771.92 net GMV | Pass |
| Q3 | 16.89% of post-launch orders were Night | Pass |
| Q4 | AOV: Night INR 475.08; Day INR 575.30 | Pass |
| Q5 | On time: Night 80.31%; Day 66.58% | Pass |
| Q6 | Fully allocated CM/order: Night INR -24.04; Day INR 94.67 | Pass |
| Q7 | Hyderabad worst at INR -54.35/night order | Pass |
| Q8 | Night repeat: 85.72% of customers with >=1 night order | Pass |
| Q9 | Refunded GMV/GMV: Night 2.73%; Day 1.82% | Pass |
| Q10 | 3,579 repeated non-refund order rows removed | Pass |
| Q11 | 102,224 raw rows stamped UTC | Pass |
| Q12 | Treatment 0.7467 night orders/user (21,098 assigned); control 0.6501 (20,902); +14.85% lift | Pass |

Detailed machine-readable answers: `final_12_question_validation.csv`; query text: `../sql/12_business_questions.sql`.

## 4. Data-quality reconciliation

| Step | Before | Affected | After |
|---|---:|---:|---:|
| Raw records | 340,249 | — | 340,249 |
| Refund transaction branch | 340,249 | 10,128 refund rows separated | 330,121 non-refund rows |
| Refund deduplication | 10,128 | 73 duplicate refunds | 10,055 refund ledger rows |
| Non-refund deduplication | 330,121 | 3,579 repeated rows | 326,542 |
| Test exclusion after dedup | 326,542 | 900 | 325,642 |
| Non-delivered exclusion | 325,642 | 8,661 | 316,981 |
| Invalid required delivered fields | 316,981 | 0 | 316,981 |

Raw test flag count is 917; 17 rows overlap duplicate exclusions. Independent duplicate-field check found no substantive conflicts; cleaner now throws if duplicates conflict after canonicalizing city/IST timestamps. Raw city spellings had 13 forms across four normalized cities. No raw order/customer/store/rider IDs or GMV/promised values were missing; 18,921 raw rows lack delivery duration, but none of the clean delivered cohort does.

## 5. Financial reconciliation

The source cost sheet defines net revenue as 22% of (GMV - discount) plus delivery fee; linked refunds reduce the merchandise base. Night waterfall: INR 13.940M GMV - INR 0.318M discounts - INR 0.380M refunds yields INR 3.253M source-defined net revenue; subtract INR 1.692M rider, INR 0.205M packaging and INR 2.061M store-night cost = **INR -705,342.19**, or **INR -24.04/order**. Day CM is INR 13,669,278.23 (INR 94.67/order). The calendar is 16 stores x 56 nights = 896 and INR 2,060,800; all 896 had orders in this dataset, while tests cover empty nights. All four cities have negative night CM/order; Hyderabad is worst, Bengaluru least negative. Pooled 01:00 is the worst night hour at INR -24.42/order.

## 6. Experiment validation

Treatment/control assignment is 21,098/20,902, all 42,000 retained including zero-order users. Largest absolute balance SMD is 0.0255 for tenure; other pre-period/city SMDs are near zero. Night orders/user effect is +0.0966 (95% CI 0.0682 to 0.1261, p=1.66e-10). Night conversion difference is not significant (p=0.377). Contribution/user effect is -INR 14.42 (95% CI -20.13 to -8.90, p=3.86e-6). Weekly lift falls from 36.57% to -0.03%; this is descriptive and does not isolate novelty. Secondary p-values are unadjusted; power, attrition and cross-contamination cannot be determined from supplied data.

## 7. Dashboard QA

All six local Streamlit pages opened without runtime errors. The default post-launch view shows 173.7k orders because the eight post-launch weeks are selected; this differs appropriately from Q1's all-period total. Local Unit Economics displays store-night reconciliation and 100-row order-detail pages. Selecting Bengaluru in the browser updated the overview to 58.7k orders, INR 32.8M GMV, and INR 4.6M contribution. Store reset, empty experiment-group behavior, complete filter combinations and mobile layout were not verified. Local success is not public deployment.

## 8. Documentation QA

CFO PDF: one page, text extraction includes recommendation, economics, behavior, randomized results, risks and city/action plan. Analytical PDF: 9 pages with searchable text; both charts are together on the final page and extracted text is present on each page. Markdown includes all 12 answers, methodology, experiment CIs, novelty caveat, forecast and AI judgment. Detailed visual clipping and chart scaling were not fully assessed.

## 9. Bonus completion

- Daytime behavior: descriptive day/night customer segments exist; no causal claim.
- Forecast: four weeks generated; four-week mean selected over Holt on two-week holdout (MAE 79 vs 127.3); interval is indicative only.
- Ask the Data: 12 prevalidated choices; not natural-language QA and no arbitrary SQL.

## 10. Deployment and public checklist

| Deliverable | Verification | URL |
|---|---|---|
| GitHub repository | Public; created 2026-12-24T18:21:56Z (23:51:56 IST); current remote tree includes 97 entries, source/SQL/README/reports; no raw/private-data paths found. Local audit changes are not pushed. | <https://github.com/Shansita-S/Zippto> |
| CFO memo | PDF present in the public remote snapshot; local regenerated version may differ until pushed | <https://github.com/Shansita-S/Zippto/blob/main/reports/CFO_decision_memo.pdf> |
| Full report | PDF present in the public remote snapshot; local regenerated version may differ until pushed | <https://github.com/Shansita-S/Zippto/blob/main/reports/Zippto_Night_Owl_Analytics_Report.pdf> |
| Live dashboard | Not deployed or verified | No public URL |

GitHub CLI authentication was unavailable; repository metadata/tree were verified through the public GitHub API. The current public tree was scanned for raw files, row-level extracts, database, `.env`, and secrets paths. No public dashboard URL exists.

## 11. Remaining defects / actions

| Severity | Issue | Recommended fix |
|---|---|---|
| High | No public dashboard deployment | Deploy `app.py` from the public repo to Streamlit Community Cloud; verify pages, filters and data without login |
| High | Audited local changes and new audit outputs are uncommitted/unpushed | Review staged paths for privacy, then commit/push to the existing GitHub repo; do not include a Copilot co-author |
| Medium | Store-reset, empty experiment-group, full filter-combination and mobile QA incomplete | Run browser interaction tests across city/store/week/hour/group and empty results; validate mobile |
| Medium | No experiment multiplicity/power/attrition/cross-contamination analysis | Add a predeclared primary outcome, power note and data-backed exposure/attrition checks if source data becomes available |
| Low | Detailed PDF visual QA incomplete | Visually inspect final rendering and chart scaling |
| Low | Dependency ranges are not locked | Add a tested lock file only if strict environment reproducibility is required |

## Final acceptance result

The pipeline completed with 316,981 cleaned delivered orders, 12 SQL answers and four forecast weeks. All 10 tests, including the acceptance checks, passed. Despite local analytical acceptance, submission status remains **NOT READY TO SUBMIT** until local audit changes are reviewed and pushed and a public dashboard URL is deployed and tested.
