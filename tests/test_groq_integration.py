
"""Comprehensive automated tests for Groq AI Smart Filtering & Customer Analysis."""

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

from backend.services.groq_service import get_groq_service
from backend.routes.groq_ai import (
    parse_ai_filter,
    analyze_customer,
    analyze_portfolio,
    FilterQueryRequest,
    CustomerAnalysisRequest,
    PortfolioAnalysisRequest,
)
from backend.routes.predict import predict_single, PredictRequest
from backend.routes.customers import get_customer_detail


print("=" * 70)
print("  TESTING GROQ AI FILTERING & ANALYSIS INTEGRATION")
print("=" * 70)

# Initialize Groq service using environment configuration
groq_srv = get_groq_service()

if groq_srv.api_key:
    print("✓ GroqService initialized with environment API key.")
else:
    print("⚠ GROQ_API_KEY not found. Testing fallback mode.")

# 1. Natural Language Filter Parsing
print("\n--- 1. Testing Natural Language Filter Parsing ---")

test_queries = [
    "Find High Value At Risk customers with spend over $1000",
    "Show me Champions with low churn risk",
    "Customers inactive for 60 days",
]

for q in test_queries:
    res = parse_ai_filter(FilterQueryRequest(query=q))

    assert res["status"] == "success"

    filt = res["filter"]

    print(
        f"✓ Query: '{q}' -> Parsed: "
        f"segment={filt.get('segment')}, "
        f"churn={filt.get('churn_tier')}, "
        f"min_clv={filt.get('min_clv')}, "
        f"min_recency={filt.get('min_recency')}"
    )

    assert "explanation" in filt


# 2. Customer Deep Retention Analysis
print("\n--- 2. Testing Customer Retention Telemetry Analysis ---")

sample_features = {
    "recency_days": 75.0,
    "frequency": 12,
    "monetary_value": 2400.0,
    "avg_order_value": 200.0,
    "avg_purchase_interval_days": 20.0,
    "discount_dependency": 0.15,
    "tenure_days": 250.0,
    "product_diversity": 18,
}

sample_pred = {
    "predicted_clv": 1950.0,
    "churn_probability": 65.0,
    "customer_segment": "High Value At Risk",
    "recommended_action": "VIP Retention Concierge & Priority Incentive",
}

cust_res = analyze_customer(
    CustomerAnalysisRequest(
        customer_id="CUST_TEST_01",
        features=sample_features,
        prediction=sample_pred,
    )
)

assert cust_res["status"] == "success"

analysis = cust_res["analysis"]

print(f"✓ Executive Summary: {analysis.get('executive_summary')}")
print(f"✓ Churn Risk Level: {analysis.get('churn_risk_level')}")
print(f"✓ Key Drivers Count: {len(analysis.get('key_drivers', []))}")

assert len(analysis.get("key_drivers", [])) > 0
assert "retention_tactics" in analysis


# 3. Portfolio Cohort Analysis
print("\n--- 3. Testing Portfolio Cohort Retention Synthesis ---")

port_res = analyze_portfolio(
    PortfolioAnalysisRequest(
        total_customers=120,
        total_predicted_clv=85000.0,
        avg_churn_risk=38.5,
        high_risk_count=14,
        high_risk_revenue=28500.0,
    )
)

assert port_res["status"] == "success"

insights = port_res["insights"]

print(f"✓ Portfolio Headline: {insights.get('headline')}")
print(f"✓ Executive Brief: {insights.get('executive_brief')}")
print(f"✓ Strategic Priorities: {insights.get('strategic_priorities')}")

assert len(insights.get("strategic_priorities", [])) > 0


# 4. Simulation Integration Check
print("\n--- 4. Testing Customer Simulation Output with AI Analysis ---")

sim_req = PredictRequest(
    customer_id="SIM_GROQ_TEST",
    recency_days=10.0,
    frequency=8,
    monetary_value=1800.0,
    save_to_db=False,
)

sim_output = predict_single(sim_req)

assert "ai_analysis" in sim_output

print(
    "✓ Simulation AI Analysis present: "
    f"{sim_output['ai_analysis'].get('executive_summary', '')[:80]}..."
)


# 5. Customer Detail View Check
print("\n--- 5. Testing Customer Detail Playbook with AI Analysis ---")

detail = get_customer_detail("17511")

assert "ai_analysis" in detail

print(
    "✓ Customer #17511 Playbook AI Analysis: "
    f"{detail['ai_analysis'].get('executive_summary', '')[:80]}..."
)


print("\n" + "=" * 70)
print("  ALL GROQ AI INTEGRATION TESTS PASSED SUCCESSFULLY!")
print("=" * 70)
