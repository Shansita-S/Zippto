from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing


def forecast_night_demand(
    orders: pd.DataFrame,
    launch_date: pd.Timestamp,
    output_dir: Path,
) -> tuple[pd.DataFrame, str]:
    frame = orders.copy()
    frame["created_at_ist"] = pd.to_datetime(frame["created_at_ist"], errors="coerce")
    launched = frame.loc[
        frame["created_at_ist"].ge(launch_date)
        & frame["created_at_ist"].dt.hour.between(0, 3)
    ].copy()
    launched["week_start"] = (
        launched["created_at_ist"].dt.tz_localize(None)
        .dt.to_period("W-SUN")
        .dt.start_time
    )
    weekly = (
        launched.groupby("week_start").size().rename("night_orders").asfreq("W-MON", fill_value=0)
    )
    if len(weekly) < 6:
        raise ValueError(
            f"At least six post-launch weekly observations are required; found {len(weekly)}."
        )
    holdout_count = min(2, max(1, len(weekly) // 4))
    train, holdout = weekly.iloc[:-holdout_count], weekly.iloc[-holdout_count:]
    naive_predictions = np.repeat(train.tail(4).mean(), len(holdout))
    naive_mae = float(np.mean(np.abs(holdout.to_numpy() - naive_predictions)))

    holdout_model = ExponentialSmoothing(train, trend="add", seasonal=None).fit(
        optimized=True
    )
    holt_predictions = holdout_model.forecast(len(holdout)).to_numpy()
    holt_mae = float(np.mean(np.abs(holdout.to_numpy() - holt_predictions)))
    if holt_mae <= naive_mae:
        selected_name = "Holt additive trend"
        selected_model = ExponentialSmoothing(weekly, trend="add", seasonal=None).fit(
            optimized=True
        )
        future = selected_model.forecast(4).to_numpy()
        residuals = holdout.to_numpy() - holt_predictions
    else:
        selected_name = "four-week mean baseline"
        future = np.repeat(weekly.tail(4).mean(), 4)
        residuals = holdout.to_numpy() - naive_predictions

    error_sd = float(np.std(residuals, ddof=1)) if len(residuals) > 1 else float(
        np.mean(np.abs(residuals))
    )
    future_index = pd.date_range(
        start=weekly.index[-1] + pd.Timedelta(days=7), periods=4, freq="W-MON"
    )
    forecast = pd.DataFrame(
        {
            "week_start": future_index.strftime("%Y-%m-%d"),
            "predicted_night_orders": np.maximum(future, 0).round(1),
            "lower_95": np.maximum(future - 1.96 * error_sd, 0).round(1),
            "upper_95": np.maximum(future + 1.96 * error_sd, 0).round(1),
            "model": selected_name,
        }
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    forecast.to_csv(output_dir / "night_demand_forecast.csv", index=False)
    actual = weekly.rename_axis("week_start").reset_index()
    actual["week_start"] = actual["week_start"].dt.strftime("%Y-%m-%d")
    actual.to_csv(output_dir / "night_demand_history.csv", index=False)
    report = f"""# Four-week night-demand forecast

## Forecast

{forecast.to_markdown(index=False, floatfmt=".1f")}

## Holdout comparison

- Post-launch weekly observations: {len(weekly)}.
- Time-based holdout: the final {len(holdout)} week(s).
- Four-week mean baseline holdout MAE: {naive_mae:.1f} night orders/week.
- Holt additive-trend holdout MAE: {holt_mae:.1f} night orders/week.
- Selected model: **{selected_name}**.
- Prediction bands use the selected model's small holdout residual sample and are indicative, not calibrated guarantees.

## Limitations

Only {len(weekly)} post-launch weeks are available. This is insufficient to identify robust annual or weekly seasonality. The forecast is an operational planning baseline, not a causal estimate, and should be refreshed as more observations accumulate.
"""
    (output_dir / "forecast_report.md").write_text(report, encoding="utf-8")
    return forecast, report
