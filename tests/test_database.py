"""Unit tests for the SQLite database manager."""

from pathlib import Path
import tempfile
import pandas as pd
import pytest
from src.database import DatabaseManager


@pytest.fixture
def temp_db():
    """Provides a temporary SQLite database that cleans up after tests."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / "test_retainiq.db"
        db = DatabaseManager(db_path=tmp_path)
        yield db


def test_init_and_save_single_prediction(temp_db):
    saved = temp_db.save_prediction(
        customer_id="12345",
        predicted_clv=850.50,
        churn_probability=0.72,
        customer_segment="High Value At Risk",
        recommended_action="VIP Outreach",
        action_explanation="High spend with high churn risk",
        recency_days=45.0,
        frequency=3,
        monetary_value=1200.0
    )
    assert saved is True

    record = temp_db.get_customer_prediction("12345")
    assert record is not None
    assert record["customer_id"] == "12345"
    assert record["predicted_clv"] == 850.50
    assert record["churn_probability"] == 0.72
    assert record["customer_segment"] == "High Value At Risk"


def test_upsert_prevents_duplicate_primary_records(temp_db):
    temp_db.save_prediction(
        customer_id="12345",
        predicted_clv=500.0,
        churn_probability=0.30,
        customer_segment="Potential VIP",
        recommended_action="Nurture",
        action_explanation="Initial score"
    )

    # Update the record with new score
    temp_db.save_prediction(
        customer_id="12345",
        predicted_clv=900.0,
        churn_probability=0.15,
        customer_segment="Champions",
        recommended_action="Loyalty",
        action_explanation="Updated score"
    )

    all_preds = temp_db.get_all_predictions()
    assert len(all_preds) == 1  # Only one record in current predictions table
    assert all_preds.iloc[0]["predicted_clv"] == 900.0
    assert all_preds.iloc[0]["customer_segment"] == "Champions"

    # Verify history table recorded both predictions
    history = temp_db.get_prediction_history("12345")
    assert len(history) == 2


def test_batch_saving(temp_db):
    df_batch = pd.DataFrame([
        {
            "customer_id": "C1",
            "predicted_clv": 1500.0,
            "churn_probability": 0.20,
            "customer_segment": "Champions",
            "recommended_action": "VIP Club",
            "action_explanation": "Top spender",
            "recency_days": 10.0,
            "frequency": 8,
            "monetary_value": 3000.0
        },
        {
            "customer_id": "C2",
            "predicted_clv": 50.0,
            "churn_probability": 0.85,
            "customer_segment": "Low Value Risk",
            "recommended_action": "Email Drip",
            "action_explanation": "Low spend high lapse",
            "recency_days": 200.0,
            "frequency": 1,
            "monetary_value": 75.0
        }
    ])

    saved_count = temp_db.save_batch_predictions(df_batch)
    assert saved_count == 2

    summary = temp_db.get_segment_summary()
    assert len(summary) == 2
