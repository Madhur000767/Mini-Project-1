from fastapi import APIRouter
from backend.services.engine_service import get_engine_service

router = APIRouter(prefix="/api", tags=["health"])

@router.get("/health")
def health_check():
    srv = get_engine_service()
    user_customers = srv.db_manager.get_all_predictions(data_source="user")
    return {
        "status": "healthy",
        "models_loaded": {
            "churn_model": srv.engine.churn_artifact.get("model_name", "Loaded"),
            "clv_model": srv.engine.clv_artifact.get("model_name", "Loaded")
        },
        "database_connected": srv.db_manager.db_path.exists(),
        "total_scored_customers": len(user_customers)
    }
