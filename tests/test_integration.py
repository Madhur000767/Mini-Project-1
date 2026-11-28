"""Unit tests for the integrated RetainIQ engine."""

from pathlib import Path
import tempfile
import pytest
from src.integration import RetainIQEngine


@pytest.fixture
def test_engine():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / "test_integration.db"
        engine = RetainIQEngine(db_path=str(tmp_path))
        yield engine


def test_predict_single_customer_integration(test_engine):
    # Customer with high recency (long inactivity) and low spend -> Expected high churn risk
    sample_features = {
        "recency_days": 250.0,
        "frequency": 1,
        "monetary_value": 45.0,
        "tenure_days": 260.0,
        "avg_order_value": 45.0,
        "avg_units_per_order": 5.0,
        "product_diversity": 2,
        "discount_dependency": 0.5,
        "avg_purchase_interval_days": 0.0
    }

    result = test_engine.predict_single_customer("SAMPLE_01", sample_features)

    assert "predicted_clv" in result
    assert "churn_probability" in result
    assert "customer_segment" in result
    assert "recommended_action" in result
    assert "action_explanation" in result
    assert result["churn_probability"] >= 0.50
    assert result["customer_segment"] in ["Low Value Risk", "Needs Attention", "High Value At Risk"]

    # Verify record was stored in SQLite
    stored = test_engine.db_manager.get_customer_prediction("SAMPLE_01")
    assert stored is not None
    assert stored["customer_id"] == "SAMPLE_01"
