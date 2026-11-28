from typing import Dict
from fastapi import APIRouter, Depends, Query
import numpy as np
import pandas as pd
from backend.services.engine_service import get_engine_service
from backend.services.auth_service import get_current_user

router = APIRouter(prefix="/api", tags=["dashboard"])

SEGMENT_COLORS = {
    "Champions": "#10B981",          # Emerald Green
    "Potential VIP": "#3B82F6",       # Cobalt Blue
    "Needs Attention": "#F59E0B",     # Warning Amber
    "High Value At Risk": "#EF4444",  # Danger Crimson
    "Low Value Risk": "#64748B",      # Slate Grey
    "Standard / Casual": "#94A3B8"    # Soft Neutral
}

@router.get("/dashboard")
def get_dashboard_data(
    data_source: str = "user",
    current_user: Dict = Depends(get_current_user)
):
    srv = get_engine_service()
    src_val = "user" if not data_source or hasattr(data_source, "default") else str(data_source)
    filter_src = None if src_val == "all" else src_val
    uid = current_user.get("id") if isinstance(current_user, dict) else None
    df = srv.db_manager.get_all_predictions(user_id=uid, data_source=filter_src)

    if df.empty:
        return {
            "summary": {
                "total_customers": 0,
                "total_predicted_clv": 0.0,
                "avg_churn_risk": 0.0,
                "high_risk_count": 0,
                "high_risk_revenue": 0.0
            },
            "segments": [],
            "clv_distribution": [],
            "churn_distribution": [],
            "scatter_points": [],
            "insights": []
        }

    total_customers = len(df)
    total_clv = float(df["predicted_clv"].sum())
    avg_churn = float(df["churn_probability"].mean())

    high_risk_df = df[df["customer_segment"] == "High Value At Risk"]
    high_risk_count = len(high_risk_df)
    high_risk_revenue = float(high_risk_df["predicted_clv"].sum())

    # Segment summary strictly isolated for current user
    summary_df = srv.db_manager.get_segment_summary(user_id=uid, data_source=filter_src)
    segments = []
    for _, row in summary_df.iterrows():
        seg_name = row["customer_segment"]
        cnt = int(row["total_customers"])
        segments.append({
            "segment": seg_name,
            "count": cnt,
            "percentage": round((cnt / total_customers) * 100, 1),
            "color": SEGMENT_COLORS.get(seg_name, "#94A3B8"),
            "avg_churn_risk": round(float(row["avg_churn_risk"]) * 100, 1),
            "avg_predicted_clv": round(float(row["avg_predicted_clv"]), 2),
            "total_predicted_clv": round(float(row["total_predicted_clv"]), 2)
        })

    # CLV Distribution Bins
    clv_bins = [0, 50, 100, 250, 500, 1000, 2500, float("inf")]
    clv_labels = ["$0-$50", "$50-$100", "$100-$250", "$250-$500", "$500-$1K", "$1K-$2.5K", "$2.5K+"]
    df["clv_bin"] = pd.cut(df["predicted_clv"], bins=clv_bins, labels=clv_labels, right=False)
    clv_dist_counts = df["clv_bin"].value_counts()[clv_labels].to_dict()
    clv_distribution = [{"range": k, "count": int(v)} for k, v in clv_dist_counts.items()]

    # Churn Risk Distribution Bins (10% increments)
    churn_bins = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01]
    churn_labels = ["0-10%", "10-20%", "20-30%", "30-40%", "40-50%", "50-60%", "60-70%", "70-80%", "80-90%", "90-100%"]
    df["churn_bin"] = pd.cut(df["churn_probability"], bins=churn_bins, labels=churn_labels, right=False)
    churn_dist_counts = df["churn_bin"].value_counts()[churn_labels].to_dict()
    churn_distribution = [{"range": k, "count": int(v)} for k, v in churn_dist_counts.items()]

    # Sampled Scatter plot points (up to 800 points for crisp 60fps rendering in Recharts)
    sample_size = min(800, len(df))
    sampled_df = df.sample(n=sample_size, random_state=42) if len(df) > sample_size else df
    scatter_points = []
    for _, row in sampled_df.iterrows():
        scatter_points.append({
            "id": str(row["customer_id"]),
            "churn": round(float(row["churn_probability"]) * 100, 1),
            "clv": round(float(row["predicted_clv"]), 2),
            "segment": row["customer_segment"],
            "color": SEGMENT_COLORS.get(row["customer_segment"], "#94A3B8")
        })

    # Insights synthesis
    champions_row = summary_df[summary_df["customer_segment"] == "Champions"]
    champ_rev = float(champions_row["total_predicted_clv"].values[0]) if not champions_row.empty else 0.0
    champ_pct = round((champ_rev / max(total_clv, 1.0)) * 100, 1)

    pot_vip_row = summary_df[summary_df["customer_segment"] == "Potential VIP"]
    pot_cnt = int(pot_vip_row["total_customers"].values[0]) if not pot_vip_row.empty else 0

    insights = [
        {
            "id": 1,
            "title": "High Revenue Concentration in Champions",
            "type": "opportunity",
            "stat": f"{champ_pct}% of total pipeline",
            "description": f"${champ_rev:,.2f} of predicted 6-month revenue is anchored in Champions who have an average churn risk of only {champions_row['avg_churn_risk'].values[0] * 100:.1f}%. Avoid margin-eroding discounts."
        },
        {
            "id": 2,
            "title": "Expansion Pipeline (Potential VIPs)",
            "type": "growth",
            "stat": f"{pot_cnt:,} accounts",
            "description": f"{pot_cnt:,} customers have steady engagement with moderate spend. Targeted cross-selling and category discovery can graduate them into Top-Tier Champions."
        },
        {
            "id": 3,
            "title": "Urgent High-Value Retention",
            "type": "risk",
            "stat": f"${high_risk_revenue:,.2f} at risk",
            "description": f"{high_risk_count} accounts with high forward value show critical dormancy. Prioritize direct concierge outreach and executive escalation."
        }
    ]

    return {
        "summary": {
            "total_customers": total_customers,
            "total_predicted_clv": round(total_clv, 2),
            "avg_churn_risk": round(avg_churn * 100, 1),
            "high_risk_count": high_risk_count,
            "high_risk_revenue": round(high_risk_revenue, 2)
        },
        "segments": segments,
        "clv_distribution": clv_distribution,
        "churn_distribution": churn_distribution,
        "scatter_points": scatter_points,
        "insights": insights
    }
