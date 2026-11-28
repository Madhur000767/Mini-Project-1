import io
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from typing import Dict, Optional
import pandas as pd
from backend.services.engine_service import get_engine_service
from backend.services.data_normalizer import normalize_customer_dataframe
from backend.services.auth_service import get_current_user

router = APIRouter(prefix="/api", tags=["predict"])


class PredictRequest(BaseModel):
    customer_id: str = Field(default="SIMULATED_CUSTOMER")
    recency_days: float = Field(default=45.0, ge=0.0)
    frequency: int = Field(default=4, ge=1)
    monetary_value: float = Field(default=850.0, ge=0.0)
    tenure_days: float = Field(default=180.0, ge=0.0)
    avg_order_value: float = Field(default=212.50, ge=0.0)
    avg_units_per_order: float = Field(default=120.0, ge=0.0)
    product_diversity: int = Field(default=25, ge=1)
    discount_dependency: float = Field(default=0.40, ge=0.0, le=1.0)
    avg_purchase_interval_days: float = Field(default=30.0, ge=0.0)
    save_to_db: bool = Field(default=False)


@router.post("/predict")
def predict_single(
    req: PredictRequest,
    current_user: Dict = Depends(get_current_user)
):
    srv = get_engine_service()

    features = {
        "recency_days": req.recency_days,
        "frequency": req.frequency,
        "monetary_value": req.monetary_value,
        "tenure_days": req.tenure_days,
        "avg_order_value": req.avg_order_value,
        "avg_units_per_order": req.avg_units_per_order,
        "product_diversity": req.product_diversity,
        "discount_dependency": req.discount_dependency,
        "avg_purchase_interval_days": req.avg_purchase_interval_days
    }

    try:
        uid = current_user.get("id") if isinstance(current_user, dict) else None
        profile = srv.engine.predict_single_customer(
            customer_id=req.customer_id,
            features=features,
            save_to_db=req.save_to_db,
            data_source="user",
            user_id=uid
        )

        ai_analysis = srv.groq_service.analyze_customer(
            customer_id=req.customer_id,
            features=features,
            prediction={
                "predicted_clv": profile["predicted_clv"],
                "churn_probability": round(profile["churn_probability"] * 100, 1),
                "customer_segment": profile["customer_segment"],
                "recommended_action": profile["recommended_action"]
            }
        )

        return {
            "customer_id": profile["customer_id"],
            "predicted_clv": profile["predicted_clv"],
            "churn_probability": round(profile["churn_probability"] * 100, 1),
            "customer_segment": profile["customer_segment"],
            "recommended_action": profile["recommended_action"],
            "action_tactics": profile.get("action_tactics", ""),
            "recommended_channel": profile.get("recommended_channel", "Email"),
            "priority": profile.get("priority", "Medium"),
            "action_explanation": profile["action_explanation"],
            "ai_analysis": ai_analysis,
            "features": features
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference error: {str(e)}")


@router.post("/batch-predict")
async def batch_predict(
    file: UploadFile = File(...),
    save_to_db: bool = Form(False),
    current_user: Dict = Depends(get_current_user)
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Invalid file type. Only CSV files are supported.")

    srv = get_engine_service()

    try:
        content = await file.read()
        df = pd.read_csv(io.BytesIO(content))

        if df.empty:
            raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

        # Intelligent data normalization: maps arbitrary headers (via Groq AI + fuzzy aliases),
        # cleans currencies/punctuation, and derives missing metrics per-row from actual data
        try:
            df, norm_stats = normalize_customer_dataframe(df)
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))

        # Run batch prediction strictly isolated for current authenticated user
        uid = current_user.get("id") if isinstance(current_user, dict) else None
        scored_df = srv.engine.predict_batch(
            df,
            save_to_db=save_to_db,
            data_source="user",
            user_id=uid
        )

        # Summary calculations
        total_scored = len(scored_df)
        avg_churn = float(scored_df["churn_probability"].mean() * 100)
        tot_clv = float(scored_df["predicted_clv"].sum())
        high_risk_cnt = int((scored_df["customer_segment"] == "High Value At Risk").sum())

        # Format records for response
        records = []
        for _, row in scored_df.iterrows():
            records.append({
                "customer_id": str(row["customer_id"]),
                "predicted_clv": round(float(row["predicted_clv"]), 2),
                "churn_probability": round(float(row["churn_probability"]) * 100, 1),
                "customer_segment": row["customer_segment"],
                "recommended_action": row["recommended_action"],
                "recency_days": round(float(row.get("recency_days", 0) or 0), 1),
                "frequency": int(row.get("frequency", 0) or 0),
                "monetary_value": round(float(row.get("monetary_value", 0) or 0), 2)
            })

        # Segment distribution
        seg_counts = scored_df["customer_segment"].value_counts().to_dict()
        segments_summary = [{"segment": k, "count": int(v)} for k, v in seg_counts.items()]

        return {
            "total_scored": total_scored,
            "avg_churn_risk": round(avg_churn, 1),
            "total_predicted_clv": round(tot_clv, 2),
            "high_risk_count": high_risk_cnt,
            "segments": segments_summary,
            "records": records,
            "normalization_stats": norm_stats
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch scoring error: {str(e)}")
