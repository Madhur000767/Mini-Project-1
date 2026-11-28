
"""End-to-end inference and action integration for RetainIQ.

Connects Phase 2 trained models (CLV & Churn) with the Phase 3 Action Engine
and SQLite database layer.
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Union

import joblib
import numpy as np
import pandas as pd
import sklearn  # Initialize scikit-learn runtime DLLs on Windows

from src.action_engine import ActionEngine
from src.database import DatabaseManager


logger = logging.getLogger("RetainIQEngine")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)


class RetainIQEngine:
    """Coordinates predictions, recommendations, and database persistence."""

    def __init__(
        self,
        churn_model_path: str = "models/churn_model.joblib",
        clv_model_path: str = "models/clv_model.joblib",
        db_path: Optional[str] = None,
        churn_threshold: float = 0.50,
        clv_high: float = 500.0,
        clv_med: float = 100.0
    ):
        """Load trained models and initialize supporting components."""

        self.churn_artifact = self._load_artifact(
            churn_model_path, "Churn"
        )
        self.clv_artifact = self._load_artifact(
            clv_model_path, "CLV"
        )

        self.churn_pipeline = self.churn_artifact["pipeline"]
        self.clv_pipeline = self.clv_artifact["pipeline"]

        # Keep separate feature lists for both models.
        self.churn_feature_names = self.churn_artifact["feature_names"]
        self.clv_feature_names = self.clv_artifact["feature_names"]
        self.feature_names = self.churn_feature_names

        if not self.churn_feature_names or not self.clv_feature_names:
            raise ValueError("Model feature lists cannot be empty.")

        self.action_engine = ActionEngine(
            churn_risk_threshold=churn_threshold,
            clv_high_threshold=clv_high,
            clv_medium_threshold=clv_med
        )

        self.db_manager = DatabaseManager(db_path=db_path)

        logger.info("RetainIQEngine initialized successfully.")

    def _load_artifact(self, path_str: str, model_type: str) -> dict:
        """Load a trained model artifact."""

        path = Path(path_str)

        if not path.exists():
            raise FileNotFoundError(
                f"{model_type} model artifact not found: {path.resolve()}"
            )

        artifact = joblib.load(path)

        if not isinstance(artifact, dict):
            raise ValueError(
                f"Invalid {model_type} artifact format. Expected a dictionary."
            )

        if "pipeline" not in artifact or "feature_names" not in artifact:
            raise KeyError(
                f"{model_type} artifact must contain 'pipeline' "
                "and 'feature_names'."
            )

        logger.info(
            "Loaded %s model: %s",
            model_type,
            artifact.get("model_name", "Unnamed")
        )

        return artifact

    @staticmethod
    def _prepare_features(
        data: pd.DataFrame,
        feature_names: list,
        model_name: str
    ) -> pd.DataFrame:
        """Validate and arrange input columns for a model."""

        missing_columns = [
            col for col in feature_names if col not in data.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing required features for {model_name} model: "
                f"{missing_columns}"
            )

        return data.loc[:, feature_names].copy()

    def _predict_churn_probability(
        self,
        churn_input: pd.DataFrame
    ) -> np.ndarray:
        """Return probability of churn (class 1)."""

        probabilities = self.churn_pipeline.predict_proba(churn_input)

        classes = getattr(self.churn_pipeline, "classes_", None)

        if classes is None:
            raise ValueError(
                "Churn model does not expose classes_. "
                "Cannot identify the churn class."
            )

        churn_class_indices = np.where(np.asarray(classes) == 1)[0]

        if len(churn_class_indices) == 0:
            raise ValueError(
                f"Churn class 1 not found in model classes: {classes}"
            )

        return probabilities[:, churn_class_indices[0]]

    def predict_single_customer(
        self,
        customer_id: str,
        features: Dict[str, Union[float, int]],
        save_to_db: bool = True,
        data_source: str = "user",
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Generate prediction and recommendation for one customer."""

        df_input = pd.DataFrame([features])

        # Prepare independent inputs for each model.
        churn_input = self._prepare_features(
            df_input,
            self.churn_feature_names,
            "Churn"
        )

        clv_input = self._prepare_features(
            df_input,
            self.clv_feature_names,
            "CLV"
        )

        # Model predictions.
        pred_clv = float(self.clv_pipeline.predict(clv_input)[0])
        pred_clv = max(0.0, pred_clv)

        churn_proba = float(
            self._predict_churn_probability(churn_input)[0]
        )

        # Generate customer segment and recommended action.
        profile = self.action_engine.evaluate_customer(
            predicted_clv=pred_clv,
            churn_probability=churn_proba,
            customer_id=str(customer_id),
            features=features
        )

        # Save prediction to database.
        if save_to_db:
            self.db_manager.save_prediction(
                customer_id=str(customer_id),
                predicted_clv=profile["predicted_clv"],
                churn_probability=profile["churn_probability"],
                customer_segment=profile["customer_segment"],
                recommended_action=profile["recommended_action"],
                action_explanation=profile["action_explanation"],
                recency_days=features.get("recency_days"),
                frequency=features.get("frequency"),
                monetary_value=features.get("monetary_value"),
                data_source=data_source,
                user_id=user_id
            )

        return profile

    def predict_batch(
        self,
        features_df: pd.DataFrame,
        save_to_db: bool = True,
        data_source: str = "user",
        user_id: Optional[int] = None
    ) -> pd.DataFrame:
        """Generate predictions and recommendations for multiple customers."""

        if features_df.empty:
            raise ValueError("Input customer dataset is empty.")

        logger.info(
            "Scoring batch of %s customers...",
            f"{len(features_df):,}"
        )

        df = features_df.copy()

        # Ensure customer_id is available as a column.
        if "customer_id" not in df.columns:
            df["customer_id"] = df.index.astype(str)

        df["customer_id"] = df["customer_id"].astype(str)

        # Prepare separate inputs for both models.
        churn_input = self._prepare_features(
            df,
            self.churn_feature_names,
            "Churn"
        )

        clv_input = self._prepare_features(
            df,
            self.clv_feature_names,
            "CLV"
        )

        # Batch predictions.
        pred_clvs = np.clip(
            self.clv_pipeline.predict(clv_input),
            0,
            None
        )

        churn_probas = self._predict_churn_probability(churn_input)

        df["predicted_clv"] = np.round(pred_clvs, 2)
        df["churn_probability"] = np.round(churn_probas, 4)

        # Generate segments and recommendations.
        segments = []
        actions = []
        explanations = []

        for _, row in df.iterrows():
            customer_id = str(row["customer_id"])

            # Pass available customer features to the Action Engine.
            feature_dict = row.drop(
                labels=[
                    "customer_id",
                    "predicted_clv",
                    "churn_probability"
                ],
                errors="ignore"
            ).to_dict()

            profile = self.action_engine.evaluate_customer(
                predicted_clv=float(row["predicted_clv"]),
                churn_probability=float(row["churn_probability"]),
                customer_id=customer_id,
                features=feature_dict
            )

            segments.append(profile["customer_segment"])
            actions.append(profile["recommended_action"])
            explanations.append(profile["action_explanation"])

        df["customer_segment"] = segments
        df["recommended_action"] = actions
        df["action_explanation"] = explanations

        # Persist results to SQLite.
        if save_to_db:
            self.db_manager.save_batch_predictions(df, data_source=data_source, user_id=user_id)

        logger.info(
            "Batch scoring completed for %s customers.",
            f"{len(df):,}"
        )

        return df


def run_batch_scoring_pipeline():
    """Score the saved customer snapshot and persist results as demo data."""

    snapshot_path = Path(
        "data/processed/customer_features_snapshot.csv"
    )

    if not snapshot_path.exists():
        raise FileNotFoundError(
            f"Customer snapshot not found: {snapshot_path.resolve()}"
        )

    snapshot_df = pd.read_csv(snapshot_path, index_col=0)

    engine = RetainIQEngine()

    scored_df = engine.predict_batch(
        snapshot_df,
        save_to_db=True,
        data_source="demo"
    )

    return scored_df


if __name__ == "__main__":
    run_batch_scoring_pipeline()
