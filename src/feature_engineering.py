"""Feature engineering module for RetainIQ.

Aggregates transaction-level data to customer-level behavioural profiles:
- Recency (days since last purchase)
- Frequency (count of distinct purchase orders)
- Monetary Value (total spend)
- Customer Tenure (days from first purchase to snapshot date)
- Average Order Value (AOV)
- Purchase Interval (mean days between repeat purchases)
- Product/Category Diversity (count of distinct products purchased)
- Discount / Low-Price Sensitivity ratio
"""

import logging
from typing import Optional, Tuple
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class FeatureEngineer:
    """Computes customer-level RFM, tenure, and behavioural indicators."""

    def __init__(self, reference_date: Optional[pd.Timestamp] = None):
        """Initialize FeatureEngineer.

        Args:
            reference_date: Snapshot date for recency and tenure calculations.
                            If None, defaults to max(invoice_date) + 1 day.
        """
        self.reference_date = reference_date

    def compute_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute customer-level feature matrix from cleaned transaction logs.

        Args:
            df: Cleaned transaction dataframe containing:
                customer_id, invoice, invoice_date, quantity, unit_price, total_amount.

        Returns:
            pd.DataFrame: Customer-level feature table indexed by customer_id.
        """
        logger.info("Computing customer-level features...")

        if df.empty:
            raise ValueError("Input dataframe is empty. Cannot compute features.")

        # Determine reference date if not provided
        ref_date = self.reference_date
        if ref_date is None:
            ref_date = df["invoice_date"].max() + pd.Timedelta(days=1)
        else:
            ref_date = pd.to_datetime(ref_date)

        logger.info(f"Using reference/snapshot date: {ref_date}")

        # 1. Base customer aggregations
        # Group by customer_id
        grouped = df.groupby("customer_id")

        features = grouped.agg(
            first_purchase=("invoice_date", "min"),
            last_purchase=("invoice_date", "max"),
            frequency=("invoice", "nunique"),
            total_units=("quantity", "sum"),
            monetary_value=("total_amount", "sum")
        )

        # 2. Recency: days since most recent purchase
        features["recency_days"] = (ref_date - features["last_purchase"]).dt.total_seconds() / (24 * 3600)
        features["recency_days"] = features["recency_days"].round(1)

        # 3. Customer Tenure: days since very first purchase
        features["tenure_days"] = (ref_date - features["first_purchase"]).dt.total_seconds() / (24 * 3600)
        features["tenure_days"] = features["tenure_days"].round(1)

        # 4. Average Order Value (AOV)
        features["avg_order_value"] = (features["monetary_value"] / features["frequency"]).round(2)

        # 5. Average Units Per Order
        features["avg_units_per_order"] = (features["total_units"] / features["frequency"]).round(2)

        # 6. Product / Category Diversity
        if "stock_code" in df.columns:
            product_diversity = grouped["stock_code"].nunique()
            features["product_diversity"] = product_diversity
        elif "description" in df.columns:
            features["product_diversity"] = grouped["description"].nunique()
        else:
            features["product_diversity"] = 1

        # 7. Discount / Low-Price Dependency Ratio
        # Measures the proportion of purchases with unit price below the catalog median price
        median_unit_price = df["unit_price"].median()
        low_price_purchases = df[df["unit_price"] < median_unit_price].groupby("customer_id")["invoice"].count()
        total_items_purchased = grouped["invoice"].count()
        features["discount_dependency"] = (low_price_purchases / total_items_purchased).fillna(0.0).round(3)

        # 8. Purchase Interval: average days between repeat orders
        logger.info("Calculating purchase intervals for repeat buyers...")
        purchase_intervals = self._calculate_purchase_intervals(df)
        features = features.join(purchase_intervals)

        # Fill interval for single-purchase customers with their tenure (or 0)
        # Using tenure_days as a surrogate avoids NaN for downstream models while preserving signal
        features["avg_purchase_interval_days"] = features["avg_purchase_interval_days"].fillna(0.0).round(1)

        # Drop raw datetime anchor columns from final feature set
        feature_cols = [
            "recency_days",
            "frequency",
            "monetary_value",
            "tenure_days",
            "avg_order_value",
            "avg_units_per_order",
            "product_diversity",
            "discount_dependency",
            "avg_purchase_interval_days"
        ]

        final_features = features[feature_cols].copy()
        logger.info(f"Feature engineering complete: {len(final_features):,} customer profiles generated.")
        return final_features

    def _calculate_purchase_intervals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate the average interval (in days) between distinct purchase dates."""
        # Get unique order dates per customer
        unique_orders = (
            df[["customer_id", "invoice", "invoice_date"]]
            .drop_duplicates(subset=["customer_id", "invoice"])
            .sort_values(by=["customer_id", "invoice_date"])
        )

        # Calculate time difference between consecutive orders
        unique_orders["prev_order_date"] = unique_orders.groupby("customer_id")["invoice_date"].shift(1)
        unique_orders["days_since_prev"] = (
            (unique_orders["invoice_date"] - unique_orders["prev_order_date"]).dt.total_seconds() / (24 * 3600)
        )

        avg_intervals = unique_orders.groupby("customer_id")["days_since_prev"].mean().to_frame(
            name="avg_purchase_interval_days"
        )
        return avg_intervals

    def create_temporal_split_dataset(
        self,
        df: pd.DataFrame,
        prediction_window_days: int = 90
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Split transaction history into observation and future windows to prevent data leakage.

        Features are computed strictly from [T_start, Cutoff].
        Labels (Future Churn and Future CLV) are evaluated in [Cutoff, Cutoff + prediction_window_days].

        Args:
            df: Cleaned transaction dataframe.
            prediction_window_days: Number of days in the target prediction horizon.

        Returns:
            Tuple[pd.DataFrame, pd.DataFrame]: (features_df, targets_df)
        """
        max_date = df["invoice_date"].max()
        cutoff_date = max_date - pd.Timedelta(days=prediction_window_days)
        logger.info(
            f"Creating temporal split: Observation period ends at {cutoff_date}, "
            f"Prediction window is {prediction_window_days} days (up to {max_date})."
        )

        obs_df = df[df["invoice_date"] <= cutoff_date].copy()
        future_df = df[df["invoice_date"] > cutoff_date].copy()

        if obs_df.empty or future_df.empty:
            raise ValueError(
                f"Insufficient temporal span. Dataset max date is {max_date}, "
                f"cannot create a {prediction_window_days}-day future evaluation window."
            )

        # 1. Compute features using only historical observation data
        features_engineer = FeatureEngineer(reference_date=cutoff_date)
        features_df = features_engineer.compute_features(obs_df)

        # 2. Compute true labels from the future window
        # Active customers in future window
        future_spenders = future_df.groupby("customer_id")["total_amount"].sum()

        targets = pd.DataFrame(index=features_df.index)
        # Future revenue (CLV target)
        targets["future_clv"] = targets.index.map(future_spenders).fillna(0.0).round(2)
        # Churn target: 1 if customer did NOT purchase in the future window, 0 if they remained active
        targets["is_churned"] = (targets["future_clv"] == 0.0).astype(int)

        logger.info(
            f"Temporal split dataset created: {len(features_df)} customers, "
            f"Churn rate in prediction window: {targets['is_churned'].mean():.2%}"
        )

        return features_df, targets
