"""Unit tests for the Behavioral Action Engine."""

import pytest
from src.action_engine import ActionEngine


@pytest.fixture
def engine():
    return ActionEngine(
        churn_risk_threshold=0.50,
        clv_high_threshold=500.0,
        clv_medium_threshold=100.0
    )


def test_segment_classification(engine):
    # High Value At Risk: CLV >= 500 and Churn >= 0.50
    assert engine.classify_segment(600.0, 0.75) == "High Value At Risk"

    # Champions: CLV >= 500 and Churn < 0.50
    assert engine.classify_segment(1200.0, 0.20) == "Champions"

    # Potential VIP: 100 <= CLV < 500 and Churn < 0.50
    assert engine.classify_segment(300.0, 0.35) == "Potential VIP"

    # Needs Attention: 100 <= CLV < 500 and Churn >= 0.50
    assert engine.classify_segment(250.0, 0.65) == "Needs Attention"

    # Low Value Risk: CLV < 100 and Churn >= 0.50
    assert engine.classify_segment(50.0, 0.80) == "Low Value Risk"

    # Standard / Casual: CLV < 100 and Churn < 0.50
    assert engine.classify_segment(80.0, 0.25) == "Standard / Casual"


def test_strategy_and_tactics(engine):
    strategy = engine.get_strategy("High Value At Risk")
    assert strategy["priority"] == "Urgent"
    assert "VIP Retention Concierge" in strategy["action"]

    champion_strategy = engine.get_strategy("Champions")
    assert "VIP Loyalty" in champion_strategy["action"]


def test_custom_thresholds():
    custom_engine = ActionEngine(
        churn_risk_threshold=0.40,
        clv_high_threshold=1000.0,
        clv_medium_threshold=200.0
    )
    # With CLV 600, custom engine classifies as Potential VIP (since CLV < 1000)
    assert custom_engine.classify_segment(600.0, 0.30) == "Potential VIP"


def test_explanation_contains_key_signals(engine):
    profile = engine.evaluate_customer(
        predicted_clv=750.0,
        churn_probability=0.68,
        customer_id="TEST_CUST_1",
        features={"recency_days": 120.0, "frequency": 4, "monetary_value": 1500.0}
    )

    explanation = profile["action_explanation"]
    assert "750" in explanation
    assert "68" in explanation
    assert "120 days" in explanation
    assert profile["customer_segment"] == "High Value At Risk"
