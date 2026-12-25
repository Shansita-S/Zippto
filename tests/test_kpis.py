import pandas as pd

from src.transformations import add_ist_time_dimensions


def test_night_boundaries_are_midnight_inclusive_and_four_am_exclusive():
    frame = pd.DataFrame(
        {
            "created_at_ist": pd.to_datetime(
                [
                    "2026-09-27 23:59:00+05:30",
                    "2026-09-28 00:00:00+05:30",
                    "2026-09-28 03:59:00+05:30",
                    "2026-09-28 04:00:00+05:30",
                ]
            )
        }
    )
    result = add_ist_time_dimensions(frame)
    assert result["is_night"].tolist() == [False, True, True, False]
    assert result["period"].tolist() == ["Day", "Night", "Night", "Day"]
