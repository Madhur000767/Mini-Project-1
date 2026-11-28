"""Direct function call verification of FastAPI route handlers."""

import os
import sys
from pathlib import Path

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

from backend.routes.health import health_check
from backend.routes.dashboard import get_dashboard_data
from backend.routes.customers import list_customers, get_customer_detail
from backend.routes.predict import predict_single, PredictRequest
from backend.routes.history import get_prediction_history

print("=" * 60)
print("  TESTING FASTAPI ROUTE LOGIC DIRECTLY")
print("=" * 60)

# 1. Health
h = health_check()
print("✓ health_check:", h)
assert h["status"] == "healthy"
assert h["total_scored_customers"] == 0

# 2. Dashboard (Fresh user overview: 0 customers)
dash = get_dashboard_data()
assert dash["summary"]["total_customers"] == 0
print(f"✓ get_dashboard_data (fresh user state): {dash['summary']['total_customers']} customers (expected 0)")

demo_dash = get_dashboard_data(data_source="demo")
assert demo_dash["summary"]["total_customers"] == 4438
print(f"✓ get_dashboard_data (demo state): {demo_dash['summary']['total_customers']} customers, {len(demo_dash['segments'])} segments")

# 3. List customers
user_custs = list_customers(page=1, page_size=5)
assert user_custs["total"] == 0
print(f"✓ list_customers (fresh user state): {user_custs['total']} customers (expected 0)")

custs = list_customers(data_source="demo", page=1, page_size=5)
assert custs["total"] == 4438
assert len(custs["customers"]) == 5
print(f"✓ list_customers (demo state): {len(custs['customers'])} of {custs['total']} returned")

# 4. Detail
sample_id = custs["customers"][0]["customer_id"]
detail = get_customer_detail(sample_id)
assert detail["customer_id"] == sample_id
print(f"✓ get_customer_detail({sample_id}): CLV=${detail['predicted_clv']}, Churn={detail['churn_probability']}%, Segment='{detail['customer_segment']}'")

# 5. Predict
req = PredictRequest(
    customer_id="SIM_DIRECT",
    recency_days=10.0,
    frequency=10,
    monetary_value=3000.0,
    tenure_days=250.0,
    avg_order_value=300.0,
    avg_units_per_order=60.0,
    product_diversity=35,
    discount_dependency=0.2,
    avg_purchase_interval_days=25.0,
    save_to_db=False
)
pred = predict_single(req)
assert pred["customer_segment"] == "Champions"
print(f"✓ predict_single: Segment='{pred['customer_segment']}', CLV=${pred['predicted_clv']}, Action='{pred['recommended_action']}'")

# 6. History
hist = get_prediction_history(page=1, page_size=5)
assert hist["total"] == 0
print(f"✓ get_prediction_history (fresh user state): {hist['total']} records (expected 0)")

demo_hist = get_prediction_history(data_source="demo", page=1, page_size=5)
assert demo_hist["total"] == 4438
print(f"✓ get_prediction_history (demo state): {len(demo_hist['records'])} records returned of {demo_hist['total']}")

print("=" * 60)
print("  ALL ROUTE LOGIC PASSED TEST SUITE!")
print("=" * 60)
