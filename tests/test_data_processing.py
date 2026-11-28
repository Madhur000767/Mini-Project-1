"""Unit tests for RetainIQ data loading, cleaning, and feature engineering modules."""

import pandas as pd
import pytest
from src.data_cleaner import DataCleaner
from src.feature_engineering import FeatureEngineer


@pytest.fixture
def sample_raw_transactions():
    """Provides a synthetic transaction DataFrame replicating typical raw data anomalies."""
    data = {
        "InvoiceNo": ["1001", "1002", "C1003", "1004", "1005", "1005", "1006"],
        "StockCode": ["PROD_A", "PROD_B", "PROD_A", "PROD_C", "PROD_D", "PROD_D", "PROD_E"],
        "Description": ["Product A", "Product B", "Product A", "Product C", "Product D", "Product D", "Product E"],
        "Quantity": [2, 5, -1, 1, 10, 10, 0],  # Includes cancellation (-1), 0 quantity, and duplicate (10)
        "InvoiceDate": [
            "2023-01-10 10:00:00",
            "2023-02-15 11:30:00",
            "2023-02-20 12:00:00",
            "2023-03-01 09:15:00",
            "2023-04-10 14:00:00",
            "2023-04-10 14:00:00",  # Exact duplicate
            "2023-04-15 16:00:00"
        ],
        "UnitPrice": [10.0, 20.0, 10.0, -5.0, 15.0, 15.0, 30.0],  # Negative price in 1004
        "CustomerID": [12345.0, 12345.0, 12345.0, 12346.0, 12347.0, 12347.0, None],  # Missing ID in 1006
        "Country": ["United Kingdom"] * 7
    }
    return pd.DataFrame(data)


def test_data_cleaner(sample_raw_transactions):
    cleaner = DataCleaner()
    df_clean, report = cleaner.clean(sample_raw_transactions)

    # 1. Missing Customer IDs dropped
    assert df_clean["customer_id"].isnull().sum() == 0

    # 2. Duplicate rows removed
    assert report["duplicate_rows_removed"] == 1

    # 3. Cancellations (Invoice starting with 'C') removed
    assert report["cancellation_rows"] == 1
    assert not df_clean["invoice"].str.startswith("C").any()

    # 4. Invalid quantities (<= 0) and prices (<= 0) removed
    assert (df_clean["quantity"] > 0).all()
    assert (df_clean["unit_price"] > 0).all()

    # 5. Customer IDs formatted as clean strings without .0
    assert "12345" in df_clean["customer_id"].values
    assert not any(".0" in cid for cid in df_clean["customer_id"].values)

    # 6. Total amount calculated correctly
    assert (df_clean["total_amount"] == df_clean["quantity"] * df_clean["unit_price"]).all()


def test_feature_engineering_calculation():
    # Clean test dataset with 2 purchases for Customer 1 and 1 purchase for Customer 2
    clean_data = pd.DataFrame({
        "customer_id": ["C1", "C1", "C2"],
        "invoice": ["INV_01", "INV_02", "INV_03"],
        "stock_code": ["ITEM_1", "ITEM_2", "ITEM_1"],
        "description": ["Item 1", "Item 2", "Item 1"],
        "quantity": [2, 3, 1],
        "unit_price": [10.0, 20.0, 50.0],
        "total_amount": [20.0, 60.0, 50.0],
        "invoice_date": pd.to_datetime(["2023-01-01", "2023-01-11", "2023-01-10"])
    })

    ref_date = pd.to_datetime("2023-01-16")
    engineer = FeatureEngineer(reference_date=ref_date)
    features = engineer.compute_features(clean_data)

    # Customer 1 verification
    c1 = features.loc["C1"]
    assert c1["frequency"] == 2
    assert c1["monetary_value"] == 80.0
    assert c1["avg_order_value"] == 40.0
    # Recency: 2023-01-16 - 2023-01-11 = 5 days
    assert c1["recency_days"] == 5.0
    # Tenure: 2023-01-16 - 2023-01-01 = 15 days
    assert c1["tenure_days"] == 15.0
    # Purchase interval between Jan 1 and Jan 11 = 10 days
    assert c1["avg_purchase_interval_days"] == 10.0
    # Product diversity = 2 unique items
    assert c1["product_diversity"] == 2

    # Customer 2 verification
    c2 = features.loc["C2"]
    assert c2["frequency"] == 1
    assert c2["monetary_value"] == 50.0
    assert c2["avg_order_value"] == 50.0
    assert c2["recency_days"] == 6.0
