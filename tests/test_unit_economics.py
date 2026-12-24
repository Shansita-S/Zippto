import pandas as pd

from src.unit_economics import calculate_unit_economics


def test_zero_order_store_night_cost_is_retained_in_night_margin():
    launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")
    orders = pd.DataFrame(
        [
            {
                "order_id": "O1",
                "customer_id": "C1",
                "store_id": "S1",
                "rider_id": "R1",
                "city": "Bengaluru",
                "created_at_ist": pd.Timestamp("2026-09-28 00:00", tz="Asia/Kolkata"),
                "created_date_ist": "2026-09-28",
                "hour_ist": 0,
                "is_night": True,
                "status": "DELIVERED",
                "gmv": 100.0,
                "discount": 0.0,
                "delivery_fee": 10.0,
                "promised_minutes": 15,
                "delivered_minutes": 30.0,
                "refund_gmv": 0.0,
                "refund_count": 0,
            },
            {
                "order_id": "O2",
                "customer_id": "C1",
                "store_id": "S1",
                "rider_id": "R1",
                "city": "Bengaluru",
                "created_at_ist": pd.Timestamp("2026-09-29 12:00", tz="Asia/Kolkata"),
                "created_date_ist": "2026-09-29",
                "hour_ist": 12,
                "is_night": False,
                "status": "DELIVERED",
                "gmv": 100.0,
                "discount": 0.0,
                "delivery_fee": 10.0,
                "promised_minutes": 15,
                "delivered_minutes": 30.0,
                "refund_gmv": 0.0,
                "refund_count": 0,
            },
        ]
    )
    stores = pd.DataFrame(
        [{"store_id": "S1", "city": "Bengaluru", "night_enabled": True}]
    )
    rates = pd.DataFrame(
        [{"hour": hour, "rider_cost_per_order": 10.0} for hour in range(24)]
    )
    result = calculate_unit_economics(
        orders,
        stores,
        rates,
        {
            "gross_margin_on_goods": 0.22,
            "packaging_cost_per_order": 7.0,
            "night_store_cost_per_store_per_night_inr": 2300.0,
        },
        launch,
    )
    night = result["by_period"].set_index("period").loc["Night"]
    assert result["summary"]["store_night_cost_total_inr"] == 4600.0
    assert result["summary"]["store_night_cost_on_zero_order_nights_inr"] == 2300.0
    assert night["store_night_cost"] == 4600.0
    assert night["contribution_margin"] == -4585.0
    assert night["cm_per_order"] == -4585.0
