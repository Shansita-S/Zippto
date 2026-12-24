# Four-week night-demand forecast

## Forecast

| week_start   |   predicted_night_orders |   lower_95 |   upper_95 | model                   |
|:-------------|-------------------------:|-----------:|-----------:|:------------------------|
| 2026-11-23   |                   3570.0 |     3529.8 |     3610.2 | four-week mean baseline |
| 2026-11-30   |                   3570.0 |     3529.8 |     3610.2 | four-week mean baseline |
| 2026-12-07   |                   3570.0 |     3529.8 |     3610.2 | four-week mean baseline |
| 2026-12-14   |                   3570.0 |     3529.8 |     3610.2 | four-week mean baseline |

## Holdout comparison

- Post-launch weekly observations: 8.
- Time-based holdout: the final 2 week(s).
- Four-week mean baseline holdout MAE: 79.0 night orders/week.
- Holt additive-trend holdout MAE: 127.3 night orders/week.
- Selected model: **four-week mean baseline**.
- Prediction bands use the selected model's small holdout residual sample and are indicative, not calibrated guarantees.

## Limitations

Only 8 post-launch weeks are available. This is insufficient to identify robust annual or weekly seasonality. The forecast is an operational planning baseline, not a causal estimate, and should be refreshed as more observations accumulate.
