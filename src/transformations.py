from __future__ import annotations

import pandas as pd


def add_ist_time_dimensions(
    frame: pd.DataFrame, timestamp_col: str = "created_at_ist"
) -> pd.DataFrame:
    result = frame.copy()
    timestamp = pd.to_datetime(result[timestamp_col], errors="coerce")
    if timestamp.dt.tz is None:
        timestamp = timestamp.dt.tz_localize("Asia/Kolkata")
    result[timestamp_col] = timestamp
    result["created_date_ist"] = timestamp.dt.strftime("%Y-%m-%d")
    result["hour_ist"] = timestamp.dt.hour.astype("Int64")
    result["is_night"] = timestamp.dt.hour.between(0, 3).fillna(False)
    result["period"] = result["is_night"].map({True: "Night", False: "Day"})
    result["week_start"] = (
        timestamp.dt.tz_localize(None)
        .dt.to_period("W-SUN")
        .dt.start_time.dt.strftime("%Y-%m-%d")
    )
    return result
