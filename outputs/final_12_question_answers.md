# Final answers to the 12 business questions

All Q1-Q12 SQL statements were executed against the pipeline-generated SQLite database. Results were checked against Python calculations on cleaned, delivered data; Q12 uses all assigned users, including users with no orders. Full query text is in [`12_business_questions.sql`](../sql/12_business_questions.sql).

| ID | Business metric | Final answer | SQL/Python status |
|---|---|---|---|
| Q1 | Total delivered orders, all 16 weeks | **316,981 orders** | Pass |
| Q2 | Net GMV by city since launch | **Bengaluru INR 32,121,169.32; Mumbai INR 29,161,178.50; Gurugram INR 17,015,338.94; Hyderabad INR 16,814,771.92** | Pass |
| Q3 | Night orders / all delivered orders since launch | **16.89%** | Pass |
| Q4 | Average GMV per order | **Night INR 475.08; Day INR 575.30** | Pass |
| Q5 | On time (within promised duration) | **Night 80.31%; Day 66.58%** | Pass |
| Q6 | Fully allocated contribution margin per order | **Night INR -24.04; Day INR 94.67** | Pass |
| Q7 | City with lowest night CM/order | **Hyderabad, INR -54.35 per night order** | Pass |
| Q8 | Repeat rate among customers with >=1 night order | **85.72%** | Pass |
| Q9 | Refunded GMV / GMV | **Night 2.73%; Day 1.82%** | Pass |
| Q10 | Duplicate non-refund rows removed | **3,579 rows** | Pass |
| Q11 | Raw UTC-stamped rows | **102,224 rows** | Pass |
| Q12 | Night orders/user and free-delivery lift | **Treatment 0.7467 (21,098 users); control 0.6501 (20,902 users); +14.85%** | Pass |

`final_12_question_validation.csv` provides the machine-readable validation table.
