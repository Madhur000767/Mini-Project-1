"""FastAPI routes for Groq AI Smart Filtering & Customer Analysis."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Dict, Optional
from backend.services.groq_service import get_groq_service
from backend.services.auth_service import get_current_user

router = APIRouter(prefix="/api/ai", tags=["groq_ai"])


class FilterQueryRequest(BaseModel):
    query: str = Field(..., description="Natural language search/filter query from analyst")


class CustomerAnalysisRequest(BaseModel):
    customer_id: str
    features: Dict[str, Any]
    prediction: Dict[str, Any]


class PortfolioAnalysisRequest(BaseModel):
    total_customers: int = 0
    total_predicted_clv: float = 0.0
    avg_churn_risk: float = 0.0
    high_risk_count: int = 0
    high_risk_revenue: float = 0.0


@router.post("/filter")
def parse_ai_filter(
    req: FilterQueryRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Translate natural language request into structured database filter parameters."""
    srv = get_groq_service()
    try:
        parsed_filter = srv.parse_natural_language_filter(req.query)
        return {
            "status": "success",
            "query": req.query,
            "filter": parsed_filter
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI filter parsing error: {str(e)}")


@router.post("/analyze-customer")
def analyze_customer(
    req: CustomerAnalysisRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Generate in-depth retention analysis strictly matched to the customer telemetry."""
    srv = get_groq_service()
    try:
        analysis = srv.analyze_customer(
            customer_id=req.customer_id,
            features=req.features,
            prediction=req.prediction
        )
        return {
            "status": "success",
            "customer_id": req.customer_id,
            "analysis": analysis
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI customer analysis error: {str(e)}")


@router.post("/analyze-portfolio")
def analyze_portfolio(
    req: PortfolioAnalysisRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Generate executive retention insights synthesized by Groq across portfolio totals."""
    srv = get_groq_service()
    try:
        metrics = req.model_dump()
        cohort_analysis = srv.analyze_cohort(metrics)
        return {
            "status": "success",
            "insights": cohort_analysis
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI portfolio analysis error: {str(e)}")
