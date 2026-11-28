"""Engine and Database Service Layer for RetainIQ FastAPI Backend."""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd
import numpy as np

# Ensure root directory is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure Windows C-runtime DLLs for scikit-learn are registered
if os.name == "nt":
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass

from src.integration import RetainIQEngine
from src.database import DatabaseManager
from backend.services.groq_service import get_groq_service


class EngineService:
    """Singleton service providing access to ML models, SQLite DB, and customer snapshots."""

    _instance = None

    def __init__(self):
        default_db_path = PROJECT_ROOT / "data" / "database" / "retainiq.db"
        self.db_path = Path(os.getenv("DATABASE_PATH", str(default_db_path)))

        self.db_manager = DatabaseManager(db_path=self.db_path)
        self.groq_service = get_groq_service()

        self.engine = RetainIQEngine(
            churn_model_path=str(PROJECT_ROOT / "models" / "churn_model.joblib"),
            clv_model_path=str(PROJECT_ROOT / "models" / "clv_model.joblib"),
            db_path=str(self.db_path)
        )
        # Load snapshot features for deep customer lookups & medians
        snapshot_path = PROJECT_ROOT / "data" / "processed" / "customer_features_snapshot.csv"
        if snapshot_path.exists():
            self.snapshot_df = pd.read_csv(snapshot_path, index_col=0)
            self.snapshot_df.index = self.snapshot_df.index.astype(str)
            self.population_medians = self.snapshot_df.median().to_dict()
        else:
            self.snapshot_df = pd.DataFrame()
            self.population_medians = {}

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


def get_engine_service() -> EngineService:
    return EngineService.get_instance()
