"""Comprehensive verification test for customer data separation (user vs demo)."""

import os
import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

if os.name == "nt":
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass

from backend.services.engine_service import get_engine_service
from backend.routes.health import health_check
from backend.routes.dashboard import get_dashboard_data
from backend.routes.customers import list_customers, get_customer_detail
from backend.routes.history import get_prediction_history
from backend.routes.predict import predict_single, PredictRequest

print("=" * 70)
print("  RETAINIQ DATA SEPARATION & FRESH START VERIFICATION")
print("=" * 70)

srv = get_engine_service()

# 1. Verify fresh start state (No user-uploaded records)
print("\n--- 1. Testing Fresh State (Expected: 0 user records) ---")

health = health_check()
print(f"✓ Health check: status='{health['status']}', total_scored_customers={health['total_scored_customers']}")
assert health["total_scored_customers"] == 0, f"Expected 0 user scored customers, got {health['total_scored_customers']}"

dash = get_dashboard_data()
print(f"✓ Dashboard data: total_customers={dash['summary']['total_customers']}, revenue=${dash['summary']['total_predicted_clv']}")
assert dash["summary"]["total_customers"] == 0, f"Expected 0 dashboard customers, got {dash['summary']['total_customers']}"
assert dash["summary"]["total_predicted_clv"] == 0.0
assert len(dash["segments"]) == 0
assert len(dash["insights"]) == 0
assert len(dash["scatter_points"]) == 0

cust_list = list_customers(page=1, page_size=25)
print(f"✓ Customers list: total={cust_list['total']}, returned={len(cust_list['customers'])}")
assert cust_list["total"] == 0, f"Expected 0 customers in explorer, got {cust_list['total']}"
assert len(cust_list["customers"]) == 0

hist = get_prediction_history(page=1, page_size=50)
print(f"✓ History: total={hist['total']}, returned={len(hist['records'])}")
assert hist["total"] == 0, f"Expected 0 user history records, got {hist['total']}"

# 2. Verify preserved demo/seed records
print("\n--- 2. Testing Preserved Demo Data (Safe Separation) ---")
demo_dash = get_dashboard_data(data_source="demo")
print(f"✓ Demo Dashboard: {demo_dash['summary']['total_customers']} demo customers preserved")
assert demo_dash["summary"]["total_customers"] == 4438

demo_custs = list_customers(data_source="demo", page=1, page_size=25)
print(f"✓ Demo Customer list: {demo_custs['total']} demo records available")
assert demo_custs["total"] == 4438

demo_hist = get_prediction_history(data_source="demo", page=1, page_size=25)
print(f"✓ Demo History: {demo_hist['total']} demo history records preserved")
assert demo_hist["total"] == 4438

# 3. Verify that Simulation (without save) does NOT contaminate the DB
print("\n--- 3. Testing Scenario Simulation (save_to_db=False) ---")
sim_req = PredictRequest(
    customer_id="SIM_EPHEMERAL",
    recency_days=15.0,
    frequency=8,
    monetary_value=2500.0,
    tenure_days=200.0,
    avg_order_value=312.5,
    avg_units_per_order=50.0,
    product_diversity=20,
    discount_dependency=0.15,
    avg_purchase_interval_days=25.0,
    save_to_db=False
)
sim_res = predict_single(sim_req)
print(f"✓ Simulation result: Segment='{sim_res['customer_segment']}', CLV=${sim_res['predicted_clv']}, Churn={sim_res['churn_probability']}%")
assert sim_res["customer_segment"] == "Champions"

# Dashboard must STILL be 0
dash_after_sim = get_dashboard_data()
assert dash_after_sim["summary"]["total_customers"] == 0
print("✓ Confirmed: Simulation without save did NOT pollute the database (0 customers still)")

# 4. Verify user-saved prediction flow
print("\n--- 4. Testing User-Saved Prediction (save_to_db=True) ---")
save_req = PredictRequest(
    customer_id="USER_SAVED_1",
    recency_days=12.0,
    frequency=10,
    monetary_value=3200.0,
    tenure_days=280.0,
    avg_order_value=320.0,
    avg_units_per_order=60.0,
    product_diversity=30,
    discount_dependency=0.1,
    avg_purchase_interval_days=28.0,
    save_to_db=True
)
saved_res = predict_single(save_req)
print(f"✓ Saved prediction: Segment='{saved_res['customer_segment']}', Action='{saved_res['recommended_action']}'")

# Now Dashboard MUST reflect this 1 customer
dash_user = get_dashboard_data()
print(f"✓ Dashboard after user save: total_customers={dash_user['summary']['total_customers']}, revenue=${dash_user['summary']['total_predicted_clv']}")
assert dash_user["summary"]["total_customers"] == 1
assert dash_user["summary"]["total_predicted_clv"] > 0
assert len(dash_user["segments"]) == 1

cust_list_user = list_customers(page=1, page_size=25)
assert cust_list_user["total"] == 1
assert cust_list_user["customers"][0]["customer_id"] == "USER_SAVED_1"
print(f"✓ Customer list shows 1 customer: {cust_list_user['customers'][0]['customer_id']}")

# 5. Clean up the single test record to leave the application in clean fresh state
with srv.db_manager.get_connection() as conn:
    c = conn.cursor()
    c.execute("DELETE FROM customer_predictions WHERE customer_id = 'USER_SAVED_1';")
    c.execute("DELETE FROM prediction_history WHERE customer_id = 'USER_SAVED_1';")
    conn.commit()

# Final check: back to 0
final_dash = get_dashboard_data()
assert final_dash["summary"]["total_customers"] == 0
print("✓ Cleaned up test record: Dashboard is back to 0 customers for clean launch.")

print("\n" + "=" * 70)
print("  ALL VERIFICATION CHECKS PASSED PERFECTLY!")
print("=" * 70)
