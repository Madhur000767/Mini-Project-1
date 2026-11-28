"""Automated verification tests for Customer Filter & Segment Explorer backend logic."""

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

from backend.routes.customers import list_customers

print("=" * 60)
print("  TESTING CUSTOMER FILTER & SEGMENT EXPLORER")
print("=" * 60)

# 0. Fresh User state check
user_custs = list_customers(page=1, page_size=25)
print(f"✓ Default user customers on fresh start: {user_custs['total']}")
assert user_custs["total"] == 0
assert len(user_custs["customers"]) == 0

# 1. Unfiltered (Demo baseline customers)
unfiltered = list_customers(data_source="demo", page=1, page_size=25)
print(f"✓ Unfiltered total demo customers: {unfiltered['total']}")
assert unfiltered["total"] == 4438
assert len(unfiltered["customers"]) == 25
assert unfiltered["total_pages"] == (4438 + 25 - 1) // 25

# Check required fields in customer record
first_cust = unfiltered["customers"][0]
required_fields = [
    "customer_id", "customer_segment", "predicted_clv",
    "churn_probability", "recency_days", "frequency",
    "recommended_action", "priority"
]
for f in required_fields:
    assert f in first_cust, f"Missing required field: {f}"
print("✓ Customer record contains all required fields:", required_fields)

# 2. Segment Filter
champions = list_customers(data_source="demo", segment="Champions", page=1, page_size=50)
print(f"✓ Segment 'Champions' count: {champions['total']}")
assert champions["total"] == 1203
for c in champions["customers"]:
    assert c["customer_segment"] == "Champions"

high_risk = list_customers(data_source="demo", segment="High Value At Risk", page=1, page_size=50)
print(f"✓ Segment 'High Value At Risk' count: {high_risk['total']}")
assert high_risk["total"] > 0
for c in high_risk["customers"]:
    assert c["customer_segment"] == "High Value At Risk"
    assert c["priority"] == "Urgent"

# 3. Churn Tier Filter
low_churn = list_customers(data_source="demo", churn_tier="Low", page=1, page_size=25)
print(f"✓ Churn Tier 'Low' count: {low_churn['total']}")
assert low_churn["total"] > 0
for c in low_churn["customers"]:
    assert c["churn_probability"] < 35.0

high_churn = list_customers(data_source="demo", churn_tier="High", page=1, page_size=25)
print(f"✓ Churn Tier 'High' count: {high_churn['total']}")
assert high_churn["total"] > 0
for c in high_churn["customers"]:
    assert c["churn_probability"] >= 50.0

# 4. Custom Churn Range (e.g. 20% to 40%)
custom_churn = list_customers(data_source="demo", min_churn=20.0, max_churn=40.0, page=1, page_size=25)
print(f"✓ Custom Churn Range (20% - 40%) count: {custom_churn['total']}")
assert custom_churn["total"] > 0
for c in custom_churn["customers"]:
    assert 20.0 <= c["churn_probability"] <= 40.0

# 5. Expected CLV Range
clv_filtered = list_customers(data_source="demo", min_clv=1000.0, max_clv=5000.0, page=1, page_size=25)
print(f"✓ Expected CLV ($1,000 - $5,000) count: {clv_filtered['total']}")
assert clv_filtered["total"] > 0
for c in clv_filtered["customers"]:
    assert 1000.0 <= c["predicted_clv"] <= 5000.0

# 6. Recency Filter (last 30 days)
recency_filtered = list_customers(data_source="demo", max_recency=30.0, page=1, page_size=25)
print(f"✓ Recency (<= 30 days) count: {recency_filtered['total']}")
assert recency_filtered["total"] > 0
for c in recency_filtered["customers"]:
    assert c["recency_days"] <= 30.0

# 7. Frequency Filter (min 5 purchases)
freq_filtered = list_customers(data_source="demo", min_frequency=5, page=1, page_size=25)
print(f"✓ Frequency (>= 5 orders) count: {freq_filtered['total']}")
assert freq_filtered["total"] > 0
for c in freq_filtered["customers"]:
    assert c["frequency"] >= 5

# 8. Combined Multi-Criteria AND Filter
# Champions + Min CLV $1,000 + Recency <= 60 days + Frequency >= 4
combined = list_customers(
    data_source="demo",
    segment="Champions",
    min_clv=1000.0,
    max_recency=60.0,
    min_frequency=4,
    churn_tier="Low",
    page=1,
    page_size=25
)
print(f"✓ Multi-Criteria Combined Filter count: {combined['total']}")
assert combined["total"] > 0
assert combined["total"] <= champions["total"]
for c in combined["customers"]:
    assert c["customer_segment"] == "Champions"
    assert c["predicted_clv"] >= 1000.0
    assert c["recency_days"] <= 60.0
    assert c["frequency"] >= 4
    assert c["churn_probability"] < 35.0

# 9. Edge Case: Impossible Criteria (0 matches)
impossible = list_customers(min_clv=999999999.0)
print(f"✓ Impossible criteria count: {impossible['total']}")
assert impossible["total"] == 0
assert len(impossible["customers"]) == 0
assert impossible["total_pages"] == 1

print("=" * 60)
print("  ALL CUSTOMER FILTER TESTS PASSED SUCCESSFULLY!")
print("=" * 60)
