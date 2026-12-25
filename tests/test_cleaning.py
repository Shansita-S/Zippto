import pandas as pd
import pytest

from src.cleaning import clean_sources


def _order(order_id, created_at, source_system, city, status="DELIVERED", gmv=100.0):
    return {
        "order_id": order_id,
        "customer_id": "C1",
        "store_id": "S1",
        "rider_id": "R1",
        "city": city,
        "created_at": created_at,
        "source_system": source_system,
        "status": status,
        "gmv": gmv,
        "discount": 0.0,
        "delivery_fee": 10.0,
        "promo_code": None,
        "promised_minutes": 15,
        "delivered_minutes": 12.0,
        "is_test": False,
    }


def test_duplicate_source_rows_normalize_to_one_ist_order_and_link_refund():
    orders = pd.DataFrame(
        [
            _order("O0000001", "2026-09-28 00:00:00", "app", "Bengaluru"),
            _order("O0000001", "2026-09-27T18:30:00Z", "legacy_pos", "BLR"),
            _order("O0000002", "2026-09-28 04:00:00", "app", "mumbai"),
            _order(
                "O0000001-R",
                "2026-09-29 07:00:00",
                "app",
                "Bengaluru",
                status="REFUNDED",
                gmv=-25.0,
            ),
        ]
    )
    customers = pd.DataFrame(
        [{"customer_id": "C1", "city": "Bengaluru", "signup_date": "2026-01-01"}]
    )
    stores = pd.DataFrame(
        [{"store_id": "S1", "city": "Bengaluru", "night_enabled": True}]
    )
    riders = pd.DataFrame([{"rider_id": "R1", "city": "Bengaluru"}])
    assignments = pd.DataFrame(
        [{"customer_id": "C1", "experiment_group": "control", "assigned_at": "2026-09-28"}]
    )
    cleaned = clean_sources(
        orders,
        customers,
        stores,
        riders,
        assignments,
        {"gross_margin_on_goods": 0.22},
    )

    assert len(cleaned["orders"]) == 2
    assert cleaned["summary"]["duplicate_nonrefund_order_rows_removed"] == 1
    night = cleaned["orders"].set_index("order_id").loc["O0000001"]
    day = cleaned["orders"].set_index("order_id").loc["O0000002"]
    assert night["city"] == "Bengaluru"
    assert night["is_night"]
    assert not day["is_night"]
    assert night["refund_gmv"] == 25.0
    assert cleaned["summary"]["unmatched_refund_rows"] == 0


def test_conflicting_duplicate_business_fields_stop_cleaning():
    first = _order("O0000001", "2026-09-28 00:00:00", "app", "Bengaluru")
    conflict = _order("O0000001", "2026-09-27T18:30:00Z", "legacy_pos", "BLR", gmv=101.0)
    with pytest.raises(ValueError, match="conflicting duplicate order IDs"):
        clean_sources(
            pd.DataFrame([first, conflict]),
            pd.DataFrame(
                [{"customer_id": "C1", "city": "Bengaluru", "signup_date": "2026-01-01"}]
            ),
            pd.DataFrame(
                [{"store_id": "S1", "city": "Bengaluru", "night_enabled": True}]
            ),
            pd.DataFrame([{"rider_id": "R1", "city": "Bengaluru"}]),
            pd.DataFrame(
                [
                    {
                        "customer_id": "C1",
                        "experiment_group": "control",
                        "assigned_at": "2026-09-28",
                    }
                ]
            ),
            {"gross_margin_on_goods": 0.22},
        )
