"""End-to-end data processing pipeline for RetainIQ.

Runs:
1. Data loading
2. Data cleaning & validation
3. Feature engineering (Temporal ML training split + Full customer snapshot)
4. Persisting processed outputs to data/processed/
"""

import argparse
import json
import logging
from pathlib import Path
import pandas as pd

from src.data_loader import DataLoader
from src.data_cleaner import DataCleaner
from src.feature_engineering import FeatureEngineer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger("RetainIQ-Pipeline")


def run_pipeline(
    raw_file_path: str = None,
    output_dir: str = "data/processed",
    prediction_window_days: int = 90
):
    """Execute the end-to-end data ingestion and feature generation pipeline.

    Args:
        raw_file_path: Path to raw transaction file (CSV/XLSX). If None, searches data/raw/.
        output_dir: Destination folder for cleaned datasets and feature sets.
        prediction_window_days: Prediction horizon in days for ML training targets.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    logger.info("=" * 60)
    logger.info("  RETAINIQ: DATA PROCESSING & FEATURE PIPELINE")
    logger.info("=" * 60)

    # 1. Load Data
    loader = DataLoader()
    raw_df = loader.load_data(raw_file_path)
    summary = loader.inspect_dataset(raw_df)

    # 2. Clean Data
    cleaner = DataCleaner()
    clean_df, report = cleaner.clean(raw_df)

    # Save cleaned transactions
    clean_transactions_path = out_path / "cleaned_transactions.csv"
    logger.info(f"Saving cleaned transactions to {clean_transactions_path}...")
    clean_df.to_csv(clean_transactions_path, index=False)

    # Save cleaning audit report
    report_path = out_path / "cleaning_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)
    logger.info(f"Saved cleaning report to {report_path}")

    # 3. Feature Engineering
    engineer = FeatureEngineer()

    # A. Temporal Split for Model Training (Prevents data leakage)
    logger.info("Generating temporal train/target split for model training...")
    try:
        features_train, targets_train = engineer.create_temporal_split_dataset(
            clean_df,
            prediction_window_days=prediction_window_days
        )
        features_train_path = out_path / "customer_features_train.csv"
        targets_train_path = out_path / "customer_targets_train.csv"

        features_train.to_csv(features_train_path)
        targets_train.to_csv(targets_train_path)
        logger.info(f"Saved training features to {features_train_path}")
        logger.info(f"Saved training targets to {targets_train_path}")
    except ValueError as e:
        logger.warning(f"Could not create temporal split: {e}. Skipping temporal split.")

    # B. Full Snapshot Features (For production scoring of all existing customers)
    logger.info("Generating full snapshot features for all historical customers...")
    features_full = engineer.compute_features(clean_df)
    features_full_path = out_path / "customer_features_snapshot.csv"
    features_full.to_csv(features_full_path)
    logger.info(f"Saved full customer feature snapshot to {features_full_path}")

    logger.info("=" * 60)
    logger.info("  PIPELINE COMPLETED SUCCESSFULLY!")
    logger.info(f"  Processed Customers: {len(features_full):,}")
    logger.info(f"  Cleaned Transactions: {len(clean_df):,}")
    logger.info(f"  Outputs saved in: {out_path.resolve()}")
    logger.info("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RetainIQ Data Preparation Pipeline")
    parser.add_argument(
        "--input",
        type=str,
        default=None,
        help="Path to raw dataset file (CSV/Excel). If omitted, finds file in data/raw/"
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="data/processed",
        help="Directory to save processed features and cleaned data"
    )
    parser.add_argument(
        "--prediction_window",
        type=int,
        default=90,
        help="Future horizon in days to evaluate churn and CLV for ML training"
    )
    args = parser.parse_args()

    run_pipeline(
        raw_file_path=args.input,
        output_dir=args.output_dir,
        prediction_window_days=args.prediction_window
    )
