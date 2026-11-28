"""Customer Lifetime Value (CLV) Prediction Module for RetainIQ.

Implements model training, evaluation, and serialization for 6-month future customer revenue:
- Linear Regression (Baseline)
- Random Forest Regressor
- XGBoost Regressor

Handles positive skewness via log-transformation, avoids data leakage,
computes MAE, RMSE, and R2 on original dollar scales, and persists the best model artifact.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

logger = logging.getLogger("CLVModel")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")


class CLVModelTrainer:
    """Trains, compares, and packages CLV regression models."""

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
        """Load features and CLV targets, performing a reproducible train/test split."""
        X = pd.read_csv(features_path, index_col=0)
        y_df = pd.read_csv(targets_path, index_col=0)
        y = y_df["future_clv"]

        self.feature_names = list(X.columns)
        logger.info(f"Loaded {len(X)} customer instances with {len(self.feature_names)} features.")
        logger.info(f"Target future CLV - Mean: ${y.mean():.2f}, Median: ${y.median():.2f}, Max: ${y.max():.2f}")

        # Identical train/test split strategy as churn model for fair comparison
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state
        )
        logger.info(f"Train set: {len(X_train)} samples, Test set: {len(X_test)} samples.")
        return X_train, X_test, y_train, y_test

    def get_candidate_pipelines(self) -> Dict[str, Any]:
        """Define candidate models using log1p transformed target regressor to handle monetary skewness."""
        candidates = {
            "Linear Regression (Baseline)": TransformedTargetRegressor(
                regressor=Pipeline([
                    ("scaler", StandardScaler()),
                    ("regressor", Ridge(alpha=1.0, random_state=self.random_state))
                ]),
                func=np.log1p,
                inverse_func=np.expm1
            ),
            "Random Forest Regressor": TransformedTargetRegressor(
                regressor=Pipeline([
                    ("scaler", StandardScaler()),
                    ("regressor", RandomForestRegressor(
                        n_estimators=150,
                        max_depth=6,
                        min_samples_split=10,
                        min_samples_leaf=5,
                        random_state=self.random_state
                    ))
                ]),
                func=np.log1p,
                inverse_func=np.expm1
            ),
            "XGBoost Regressor": TransformedTargetRegressor(
                regressor=Pipeline([
                    ("scaler", StandardScaler()),
                    ("regressor", XGBRegressor(
                        n_estimators=100,
                        max_depth=4,
                        learning_rate=0.05,
                        subsample=0.8,
                        colsample_bytree=0.8,
                        random_state=self.random_state
                    ))
                ]),
                func=np.log1p,
                inverse_func=np.expm1
            )
        }
        return candidates

    def train_and_evaluate(
        self,
        X_train: pd.DataFrame,
        X_test: pd.DataFrame,
        y_train: pd.Series,
        y_test: pd.Series
    ) -> Dict[str, Dict[str, Any]]:
        """Train candidates and compute evaluation metrics on test set in real dollar terms."""
        candidates = self.get_candidate_pipelines()

        for name, model in candidates.items():
            logger.info(f"Training {name}...")
            model.fit(X_train, y_train)

            # Predict on unseen test data
            y_pred = model.predict(X_test)
            # Clip negative predictions at zero (revenue cannot be negative)
            y_pred = np.clip(y_pred, 0, None)

            mae = float(mean_absolute_error(y_test, y_pred))
            rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
            r2 = float(r2_score(y_test, y_pred))

            self.results[name] = {
                "mae": round(mae, 2),
                "rmse": round(rmse, 2),
                "r2_score": round(r2, 4),
                "model_pipeline": model
            }

            logger.info(f"{name} Results -> MAE: ${mae:.2f} | RMSE: ${rmse:.2f} | R2: {r2:.4f}")

        # Select best model based on lowest MAE (most reliable average revenue error)
        self.best_model_name = min(self.results, key=lambda k: self.results[k]["mae"])
        self.best_pipeline = self.results[self.best_model_name]["model_pipeline"]
        logger.info(
            f"Best CLV Model: {self.best_model_name} (MAE: ${self.results[self.best_model_name]['mae']})"
        )

        return self.results

    def save_best_model(self, output_path: str = "models/clv_model.joblib") -> Path:
        """Serialize best model pipeline artifact to disk."""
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
        logger.info(f"Successfully saved best CLV model artifact to {target_path.resolve()}")
        return target_path


def run_clv_training():
    """Standalone entry point for CLV regression training."""
    trainer = CLVModelTrainer()
    X_train, X_test, y_train, y_test = trainer.prepare_data()
    results = trainer.train_and_evaluate(X_train, X_test, y_train, y_test)
    trainer.save_best_model()
    return results


if __name__ == "__main__":
    run_clv_training()
