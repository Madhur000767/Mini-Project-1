"""Prediction History & Database Audit Log page for RetainIQ."""

import pandas as pd
import streamlit as st

from components.ui import get_segment_badge_html
from src.database import DatabaseManager


def render_prediction_history(db_manager: DatabaseManager):
    """Render Prediction History & Database Audit Log view."""
    st.markdown("## 📜 Prediction History & Audit Log")
    st.markdown(
        "<p style='color: #94A3B8; margin-top: -10px; font-size: 0.95rem;'>"
        "Query historical customer scoring runs, inspect audit trails, and export custom filtered datasets directly from SQLite."
        "</p>",
        unsafe_allow_html=True,
    )

    # 1. Fetch latest predictions from SQLite
    df = db_manager.get_all_predictions()

    if df.empty:
        st.info("No records currently stored in the database.")
        return

    # 2. Interactive Filtering Controls
    with st.expander("🔍 Filter & Query Records", expanded=True):
        fcol1, fcol2, fcol3 = st.columns(3)

        with fcol1:
            all_segments = sorted(df["customer_segment"].unique().tolist())
            selected_segments = st.multiselect(
                "Filter by Customer Segment:",
                options=all_segments,
                default=all_segments,
            )

        with fcol2:
            min_clv, max_clv = float(df["predicted_clv"].min()), float(
                df["predicted_clv"].max()
            )
            clv_filter = st.slider(
                "Minimum Projected 6-Mo CLV ($):",
                min_value=0.0,
                max_value=min(max_clv, 10000.0),
                value=0.0,
                step=50.0,
            )

        with fcol3:
            churn_range = st.slider(
                "Churn Probability Range:",
                min_value=0.0,
                max_value=1.0,
                value=(0.0, 1.0),
                step=0.05,
            )

        search_query = st.text_input(
            "Search Customer ID (partial match):", ""
        ).strip()

    # Apply filters
    filtered_df = df[
        (df["customer_segment"].isin(selected_segments))
        & (df["predicted_clv"] >= clv_filter)
        & (df["churn_probability"] >= churn_range[0])
        & (df["churn_probability"] <= churn_range[1])
    ]

    if search_query:
        filtered_df = filtered_df[
            filtered_df["customer_id"].astype(str).str.contains(search_query)
        ]

    st.markdown(
        f"**Displaying {len(filtered_df):,} of {len(df):,} total customer records**"
    )

    # 3. Formatted Data Table
    display_cols = [
        "customer_id",
        "customer_segment",
        "predicted_clv",
        "churn_probability",
        "recommended_action",
        "recency_days",
        "frequency",
        "monetary_value",
        "prediction_timestamp",
    ]

    # Present formatted table
    st.dataframe(
        filtered_df[display_cols].rename(
            columns={
                "customer_id": "Customer ID",
                "customer_segment": "Segment",
                "predicted_clv": "Projected CLV ($)",
                "churn_probability": "Churn Risk",
                "recommended_action": "Prescribed Action",
                "recency_days": "Recency (Days)",
                "frequency": "Frequency",
                "monetary_value": "Historical Spend ($)",
                "prediction_timestamp": "Timestamp",
            }
        ),
        use_container_width=True,
        height=380,
    )

    # Download Button
    csv_data = filtered_df.to_csv(index=False)
    st.download_button(
        label="📥 Export Filtered Records (CSV)",
        data=csv_data,
        file_name="retainiq_filtered_history.csv",
        mime="text/csv",
    )

    st.markdown("---")

    # 4. Single Customer Historical Audit Drilldown
    st.markdown("### ⏱️ Individual Customer Audit History")
    drilldown_cid = st.selectbox(
        "Select Customer to view audit trail history:",
        options=filtered_df["customer_id"].tolist()
        if not filtered_df.empty
        else df["customer_id"].head(50).tolist(),
    )

    if drilldown_cid:
        history_df = db_manager.get_prediction_history(drilldown_cid)
        if not history_df.empty:
            st.markdown(
                f"**Audit log entries for Customer `{drilldown_cid}`:**"
            )
            st.dataframe(
                history_df[
                    [
                        "prediction_timestamp",
                        "customer_segment",
                        "predicted_clv",
                        "churn_probability",
                        "recommended_action",
                    ]
                ],
                use_container_width=True,
            )
        else:
            st.info(f"No previous historical iterations found for Customer {drilldown_cid}.")


if __name__ == "__main__":
    db = DatabaseManager()
    render_prediction_history(db)
