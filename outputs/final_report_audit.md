# Final PDF/report audit

## CFO memo

`reports/CFO_decision_memo.pdf` was inspected with PDF text extraction. It is **one page** and contains a clear discontinue recommendation, unit-economics finding, descriptive customer-repeat finding, randomized-offer result with intervals, financial risks, and city/next-step recommendations. The memo agrees with the validated night contribution and experiment outputs. The post-audit PDF generator converts its unsupported bullet glyph to an ASCII dash and formats bold labels.

## Full report

`reports/Zippto_Night_Owl_Analytics_Report.pdf` is **9 pages**; text extraction found content on every page. The weekly experiment table is kept together, and both report charts appear together on the final page. PDF text and page/image counts were checked; detailed visual clipping and scaling were not exhaustively reviewed.

The paired Markdown report contains executive summary, dataset/business context, cleaning and data quality, EDA, unit economics, all 12 questions, experiment balance and intervals, weekly interpretation, customer behavior, forecast and holdout, CFO actions, AI use/error correction, limitations, and reproducibility. The numerical claims reviewed match the regenerated outputs.

## AI, bonus and accuracy

The AI section says code/SQL/report structure were AI-assisted and identifies the real initial refund-key mistake: exact ID matching was wrong because refund IDs use `-R`. The correction is documented and the SQL answers are executed against SQLite. This is specific and consistent with the project history.

The forecast compares a four-week mean to Holt on a time holdout; only 8 post-launch observations and a 2-week holdout support cautious planning, not a strong prediction guarantee. Customer daytime behavior is descriptive. The report avoids causal habit claims.

## Remaining editorial/layout items

- Visually review chart scaling and page layout before final submission.
- Generated Markdown and PDF are accurate to the audited outputs; any subsequent pipeline or logic edits require regeneration and reinspection.
