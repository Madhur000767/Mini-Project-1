"""Churn Prediction Module for RetainIQ.

Implements model training, evaluation, and serialization for customer churn prediction:
- Logistic Regression (Baseline)
- Random Forest Classifier
- XGBoost Classifier

Handles class imbalance, ensures zero data leakage, computes key classification metrics,
and saves the best model artifact.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

logger = logging.getLogger("ChurnModel")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")


class ChurnModelTrainer:
    """Trains, compares, and packages churn classification models."""

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.models: Dict[str, Any] = {}
        self.results: Dict[str, Dict[str, Any]] = {}
        self.best_model_name: str = ""
        self.best_pipeline: Any = None
        self.feature_names: list = []

    def prepare_data(
        self,
        features_path: str = "data/processed/customer_features_train.csv",
        targets_path: str = "data/processed/customer_targets_train.csv",
        test_size: float = 0.2
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        """Load features and targets, performing a stratified train/test split."""
        X = pd.read_csv(features_path, index_col=0)
        y_df = pd.read_csv(targets_path, index_col=0)
        y = y_df["is_churned"]

        self.feature_names = list(X.columns)
        logger.info(f"Loaded {len(X)} customer instances with {len(self.feature_names)} features.")
        logger.info(f"Churn class distribution: {y.value_counts(normalize=True).to_dict()}")

        # Stratified split ensures exact class ratio in both train and test sets
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state, stratify=y
        )
        logger.info(f"Train set: {len(X_train)} samples, Test set: {len(X_test)} samples.")
        return X_train, X_test, y_train, y_test

    def get_candidate_pipelines(self, y_train: pd.Series) -> Dict[str, Pipeline]:
        """Define candidate models with appropriate class-weight handling."""
        neg_count = (y_train == 0).sum()
        pos_count = (y_train == 1).sum()
        scale_pos_weight = neg_count / max(pos_count, 1)

        pipelines = {
            "Logistic Regression (Baseline)": Pipeline([
                ("scaler", StandardScaler()),
                ("classifier", LogisticRegression(
                    class_weight="balanced",
                    max_iter=1000,
                    random_state=self.random_state
                ))
            ]),
            "Random Forest Classifier": Pipeline([
                ("scaler", StandardScaler()),
                ("classifier", RandomForestClassifier(
                    n_estimators=150,
                    max_depth=6,
                    min_samples_split=10,
                    min_samples_leaf=5,
                    class_weight="balanced",
                    random_state=self.random_state
                ))
            ]),
            "XGBoost Classifier": Pipeline([
                ("scaler", StandardScaler()),
                ("classifier", XGBClassifier(
                    n_estimators=100,
                    max_depth=4,
                    learning_rate=0.05,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    scale_pos_weight=scale_pos_weight,
                    eval_metric="logloss",
                    random_state=self.random_state
                ))
            ])
        }
        return pipelines

    def train_and_evaluate(
        self,
        X_train: pd.DataFrame,
        X_test: pd.DataFrame,
        y_train: pd.Series,
        y_test: pd.Series
    ) -> Dict[str, Dict[str, Any]]:
        """Fit all candidates on training set, evaluate on test set without leakage."""
        pipelines = self.get_candidate_pipelines(y_train)

        for name, pipe in pipelines.items():
            logger.info(f"Training {name}...")
            # Fit pipeline (scaler fits ONLY on X_train)
            pipe.fit(X_train, y_train)

            # Predict labels and probability
            y_pred = pipe.predict(X_test)
            y_proba = pipe.predict_proba(X_test)[:, 1]

            # Evaluation metrics
            precision = float(precision_score(y_test, y_pred, zero_division=0))
            recall = float(recall_score(y_test, y_pred))
            f1 = float(f1_score(y_test, y_pred))
            roc_auc = float(roc_auc_score(y_test, y_proba))
            cm = confusion_matrix(y_test, y_pred).tolist()

            self.results[name] = {
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "f1_score": round(f1, 4),
                "roc_auc": round(roc_auc, 4),
                "confusion_matrix": cm,
                "model_pipeline": pipe
            }

            logger.info(
                f"{name} Results -> ROC-AUC: {roc_auc:.4f} | F1: {f1:.4f} | "
                f"Precision: {precision:.4f} | Recall: {recall:.4f}"
            )

        # Select best model primarily by ROC-AUC
        self.best_model_name = max(self.results, key=lambda k: self.results[k]["roc_auc"])
        self.best_pipeline = self.results[self.best_model_name]["model_pipeline"]
        logger.info(f"Best Churn Model: {self.best_model_name} (ROC-AUC: {self.results[self.best_model_name]['roc_auc']})")

        return self.results

    def save_best_model(self, output_path: str = "models/churn_model.joblib") -> Path:
        """Serialize the best pipeline artifact to disk."""
        target_path = Path(output_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)

        artifact = {
            "model_name": self.best_model_name,
            "pipeline": self.best_pipeline,
            "feature_names": self.feature_names,
            "metrics": {
                k: v for k, v in self.results[self.best_model_name].items() if k != "model_pipeline"
            }
        }
        joblib.dump(artifact, target_path)
        logger.info(f"Successfully saved best churn model artifact to {target_path.resolve()}")
        return target_path


def run_churn_training():
    """Standalone entry point for churn model training."""
    trainer = ChurnModelTrainer()
    X_train, X_test, y_train, y_test = trainer.prepare_data()
    results = trainer.train_and_evaluate(X_train, X_test, y_train, y_test)
    trainer.save_best_model()
    return results


if __name__ == "__main__":
    run_churn_training()
