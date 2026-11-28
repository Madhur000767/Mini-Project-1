"""Customer endpoints for RetainIQ: list with advanced filters and detail view."""

from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
import pandas as pd
from backend.services.engine_service import get_engine_service
from backend.services.auth_service import get_current_user

router = APIRouter(prefix="/api", tags=["customers"])

PRIORITY_MAP = {
    "High Value At Risk": "Urgent",
    "Needs Attention": "High",
    "Champions": "Medium",
    "Potential VIP": "Medium",
    "Low Value Risk": "Low",
    "Standard / Casual": "Low",
}

SEGMENT_MAP = {
    "all": "All",
    "valuable customers at risk": "High Value At Risk",
    "high value at risk": "High Value At Risk",
    "champions": "Champions",
    "potential vip": "Potential VIP",
    "needs attention": "Needs Attention",
    "low value risk": "Low Value Risk",
    "standard / casual": "Standard / Casual",
    "standard": "Standard / Casual",
}


@router.get("/customers")
def list_customers(
    page: int = 1,
    page_size: int = 25,
    search: Optional[str] = None,
    segment: Optional[str] = None,
    churn_tier: Optional[str] = None,
    min_churn: Optional[float] = None,
    max_churn: Optional[float] = None,
    min_clv: Optional[float] = None,
    max_clv: Optional[float] = None,
    min_recency: Optional[float] = None,
    max_recency: Optional[float] = None,
    min_frequency: Optional[int] = None,
    max_frequency: Optional[int] = None,
    data_source: str = "user",
    current_user: Dict = Depends(get_current_user),
):
    """Filter and explore customers strictly isolated for the authenticated user."""
    page = int(page) if page else 1
    page_size = int(page_size) if page_size else 25
    srv = get_engine_service()
    filter_src = None if data_source == "all" else data_source
    uid = current_user.get("id") if isinstance(current_user, dict) else None
    df = srv.db_manager.get_all_predictions(user_id=uid, data_source=filter_src)

    if df.empty:
        return {"total": 0, "page": page, "page_size": page_size, "total_pages": 1, "customers": []}

    # Optional Customer ID search
    if search:
        search_clean = str(search).strip().lower()
        df = df[df["customer_id"].astype(str).str.lower().str.contains(search_clean)]

    # 1. Customer Segment Filter
    if segment and segment != "All":
        target_seg = SEGMENT_MAP.get(segment.strip().lower(), segment.strip())
        if target_seg != "All":
            df = df[df["customer_segment"] == target_seg]

    # 2. Churn Risk: Preset Tier (Low, Medium, High)
    if churn_tier and churn_tier != "All":
        tier_clean = churn_tier.strip().capitalize()
        if tier_clean == "Low":
            df = df[df["churn_probability"] < 0.35]
        elif tier_clean == "Medium":
            df = df[(df["churn_probability"] >= 0.35) & (df["churn_probability"] < 0.50)]
        elif tier_clean == "High":
            df = df[df["churn_probability"] >= 0.50]

    # Churn Risk: Custom Range (handles either percentage 0-100 or fraction 0.0-1.0)
    if min_churn is not None:
        norm_min = min_churn / 100.0 if min_churn > 1.0 else min_churn
        df = df[df["churn_probability"] >= norm_min]

    if max_churn is not None:
        norm_max = max_churn / 100.0 if max_churn > 1.0 else max_churn
        df = df[df["churn_probability"] <= norm_max]

    # 3. Expected CLV Filter
    if min_clv is not None:
        df = df[df["predicted_clv"] >= float(min_clv)]

    if max_clv is not None:
        df = df[df["predicted_clv"] <= float(max_clv)]

    # 4. Recency Filter (days since last purchase)
    if min_recency is not None:
        df = df[df["recency_days"] >= float(min_recency)]

    if max_recency is not None:
        df = df[df["recency_days"] <= float(max_recency)]

    # 5. Frequency Filter (total number of orders)
    if min_frequency is not None:
        df = df[df["frequency"] >= int(min_frequency)]

    if max_frequency is not None:
        df = df[df["frequency"] <= int(max_frequency)]

    total = len(df)
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    page_df = df.iloc[start_idx:end_idx]

    customers = []
    for _, row in page_df.iterrows():
        seg = str(row["customer_segment"])
        customers.append({
            "customer_id": str(row["customer_id"]),
            "customer_segment": seg,
            "predicted_clv": round(float(row["predicted_clv"]), 2),
            "churn_probability": round(float(row["churn_probability"]) * 100, 1),
            "recency_days": round(float(row.get("recency_days", 0) or 0), 1),
            "frequency": int(row.get("frequency", 0) or 0),
            "monetary_value": round(float(row.get("monetary_value", 0) or 0), 2),
            "recommended_action": str(row["recommended_action"]),
            "priority": PRIORITY_MAP.get(seg, "Medium"),
            "action_explanation": str(row.get("action_explanation", "")),
            "prediction_timestamp": str(row["prediction_timestamp"])
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
        "customers": customers
    }


@router.get("/customers/{customer_id}")
def get_customer_detail(
    customer_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Retrieve in-depth customer behavioral signals, retention tactics, and historical predictions strictly for current user."""
    srv = get_engine_service()
    cid = str(customer_id).strip()
    uid = current_user.get("id") if isinstance(current_user, dict) else None
    rec = srv.db_manager.get_customer_prediction(cid, user_id=uid, data_source="demo" if uid is None else None)

    if not rec:
        raise HTTPException(status_code=404, detail=f"Customer ID '{customer_id}' not found in your account.")

    # Fetch deep snapshot features if available
    features = {}
    if not srv.snapshot_df.empty and cid in srv.snapshot_df.index:
        raw_feat = srv.snapshot_df.loc[cid].to_dict()
        for k, v in raw_feat.items():
            features[k] = round(float(v), 2) if isinstance(v, (float, int)) else v
    else:
        features = {
            "recency_days": round(float(rec.get("recency_days", 0) or 0), 1),
            "frequency": int(rec.get("frequency", 0) or 0),
            "monetary_value": round(float(rec.get("monetary_value", 0) or 0), 2),
            "tenure_days": 180.0,
            "avg_order_value": round(float(rec.get("monetary_value", 0) or 0) / max(int(rec.get("frequency", 1) or 1), 1), 2),
            "avg_units_per_order": 50.0,
            "product_diversity": 20,
            "discount_dependency": 0.40,
            "avg_purchase_interval_days": 30.0
        }

    # Fetch history isolated to current user
    history_df = srv.db_manager.get_prediction_history(cid, user_id=uid, data_source="demo" if uid is None else "user")
    history = []
    if not history_df.empty:
        for _, h in history_df.iterrows():
            history.append({
                "timestamp": h["prediction_timestamp"],
                "predicted_clv": round(float(h["predicted_clv"]), 2),
                "churn_probability": round(float(h["churn_probability"]) * 100, 1),
                "customer_segment": h["customer_segment"],
                "recommended_action": h["recommended_action"]
            })

    # Strategy details from ActionEngine
    strategy = srv.engine.action_engine.get_strategy(rec["customer_segment"])

    # Groq AI deep retention analysis
    ai_analysis = srv.groq_service.analyze_customer(
        customer_id=cid,
        features=features,
        prediction={
            "predicted_clv": round(float(rec["predicted_clv"]), 2),
            "churn_probability": round(float(rec["churn_probability"]) * 100, 1),
            "customer_segment": rec["customer_segment"],
            "recommended_action": rec["recommended_action"]
        }
    )

    return {
        "customer_id": cid,
        "predicted_clv": round(float(rec["predicted_clv"]), 2),
        "churn_probability": round(float(rec["churn_probability"]) * 100, 1),
        "customer_segment": rec["customer_segment"],
        "recommended_action": rec["recommended_action"],
        "action_tactics": strategy.get("tactics", ""),
        "recommended_channel": strategy.get("channel", "Email"),
        "priority": strategy.get("priority", "Medium"),
        "action_explanation": rec["action_explanation"],
        "ai_analysis": ai_analysis,
        "features": features,
        "population_medians": {k: round(float(v), 2) for k, v in srv.population_medians.items()} if srv.population_medians else {},
        "history": history
    }
