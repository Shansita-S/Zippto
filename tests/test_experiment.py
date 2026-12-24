import pandas as pd

from src.experiment_analysis import analyze_experiment


def test_experiment_uses_all_assigned_users_including_zero_order_users():
    launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")
    customers = pd.DataFrame(
        [
            {"customer_id": f"C{i}", "city": "Bengaluru", "signup_date": "2026-01-01"}
            for i in range(1, 5)
        ]
    )
    assignments = pd.DataFrame(
        [
            {"customer_id": "C1", "experiment_group": "free_delivery", "assigned_at": "2026-09-28"},
            {"customer_id": "C2", "experiment_group": "free_delivery", "assigned_at": "2026-09-28"},
            {"customer_id": "C3", "experiment_group": "control", "assigned_at": "2026-09-28"},
            {"customer_id": "C4", "experiment_group": "control", "assigned_at": "2026-09-28"},
        ]
    )
    orders = pd.DataFrame(
        [
            {
                "order_id": "O1",
                "customer_id": "C1",
                "created_at_ist": pd.Timestamp("2026-09-28 01:00", tz="Asia/Kolkata"),
                "is_night": True,
                "gmv": 100.0,
                "net_gmv": 100.0,
                "net_revenue": 32.0,
                "contribution_margin": 10.0,
            },
            {
                "order_id": "O2",
                "customer_id": "C3",
                "created_at_ist": pd.Timestamp("2026-09-28 02:00", tz="Asia/Kolkata"),
                "is_night": True,
                "gmv": 100.0,
                "net_gmv": 100.0,
                "net_revenue": 32.0,
                "contribution_margin": 10.0,
            },
        ]
    )
    result = analyze_experiment(
        orders,
        customers,
        assignments,
        launch,
        zero_order_store_cost=0,
        bootstrap_iterations=20,
    )
    metrics = result["metrics"].set_index("experiment_group")
    assert metrics.loc["free_delivery", "assigned_users"] == 2
    assert metrics.loc["control", "assigned_users"] == 2
    assert metrics.loc["free_delivery", "night_orders_per_assigned_user"] == 0.5
    assert metrics.loc["control", "night_orders_per_assigned_user"] == 0.5
