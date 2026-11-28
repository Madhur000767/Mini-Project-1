"""Unit tests to verify model serialization and inference integrity."""

from pathlib import Path
import sklearn  # Pre-import scikit-learn to initialize C-runtime DLLs on Windows
import joblib
import numpy as np
import pandas as pd
import pytest


def test_saved_model_artifacts_exist():
    churn_path = Path("models/churn_model.joblib")
    clv_path = Path("models/clv_model.joblib")

    assert churn_path.exists(), f"Churn model artifact missing at {churn_path}"
    assert clv_path.exists(), f"CLV model artifact missing at {clv_path}"


def test_churn_model_inference():
    artifact = joblib.load("models/churn_model.joblib")
    assert "pipeline" in artifact
    assert "feature_names" in artifact

    pipeline = artifact["pipeline"]
    feature_names = artifact["feature_names"]

    # Synthetic single customer sample
    dummy_input = pd.DataFrame([{
        "recency_days": 45.0,
        "frequency": 3,
        "monetary_value": 750.0,
        "tenure_days": 180.0,
        "avg_order_value": 250.0,
        "avg_units_per_order": 50.0,
        "product_diversity": 20,
        "discount_dependency": 0.4,
        "avg_purchase_interval_days": 35.0
    }])[feature_names]

    # Test prediction
    pred = pipeline.predict(dummy_input)
    proba = pipeline.predict_proba(dummy_input)

    assert pred[0] in [0, 1]
    assert 0.0 <= proba[0][1] <= 1.0


def test_clv_model_inference():
    artifact = joblib.load("models/clv_model.joblib")
    assert "pipeline" in artifact
    assert "feature_names" in artifact

    pipeline = artifact["pipeline"]
    feature_names = artifact["feature_names"]

    # Synthetic single customer sample
    dummy_input = pd.DataFrame([{
        "recency_days": 10.0,
        "frequency": 5,
        "monetary_value": 1500.0,
        "tenure_days": 200.0,
        "avg_order_value": 300.0,
        "avg_units_per_order": 80.0,
        "product_diversity": 30,
        "discount_dependency": 0.3,
        "avg_purchase_interval_days": 25.0
    }])[feature_names]

    # Test regression prediction
    predicted_revenue = pipeline.predict(dummy_input)
    assert len(predicted_revenue) == 1
    assert predicted_revenue[0] >= 0.0
