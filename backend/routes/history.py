from typing import Dict, Optional
from fastapi import APIRouter, Depends, Query
from backend.services.engine_service import get_engine_service
from backend.services.auth_service import get_current_user

router = APIRouter(prefix="/api", tags=["history"])

@router.get("/history")
def get_prediction_history(
    customer_id: Optional[str] = None,
    segment: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    data_source: str = "user",
    current_user: Dict = Depends(get_current_user)
):
    srv = get_engine_service()
    page = int(page) if page and not hasattr(page, "default") else 1
    page_size = int(page_size) if page_size and not hasattr(page_size, "default") else 50
    src_val = "user" if not data_source or hasattr(data_source, "default") else str(data_source)
    uid = current_user.get("id") if isinstance(current_user, dict) else None

    with srv.db_manager.get_connection() as conn:
        cursor = conn.cursor()

        # Build dynamic query strictly isolated to current user
        where_clauses = []
        params = []

        if uid is not None:
            where_clauses.append("user_id = ?")
            params.append(uid)
        elif src_val == "user":
            where_clauses.append("1 = 0")  # Unauthenticated queries must never leak user records

        if src_val and src_val != "all":
            where_clauses.append("data_source = ?")
            params.append(src_val)

        if customer_id:
            where_clauses.append("customer_id LIKE ?")
            params.append(f"%{customer_id.strip()}%")

        if segment and segment != "All":
            where_clauses.append("customer_segment = ?")
            params.append(segment)

        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""

        # Total count query
        count_query = f"SELECT COUNT(*) FROM prediction_history{where_sql}"
        cursor.execute(count_query, params)
        total = cursor.fetchone()[0]

        # Paginated query
        limit_sql = " ORDER BY prediction_timestamp DESC LIMIT ? OFFSET ?"
        params.extend([page_size, (page - 1) * page_size])
        data_query = f"SELECT * FROM prediction_history{where_sql}{limit_sql}"

        cursor.execute(data_query, params)
        rows = cursor.fetchall()

        records = []
        for r in rows:
            records.append({
                "id": r["id"],
                "customer_id": r["customer_id"],
                "predicted_clv": round(float(r["predicted_clv"]), 2),
                "churn_probability": round(float(r["churn_probability"]) * 100, 1),
                "customer_segment": r["customer_segment"],
                "recommended_action": r["recommended_action"],
                "prediction_timestamp": r["prediction_timestamp"]
            })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
        "records": records
    }
