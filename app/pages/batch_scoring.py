"""Batch CSV Customer Scoring page for RetainIQ."""

import io
from pathlib import Path
import pandas as pd
import streamlit as st

from components.charts import plot_segment_donut
from components.ui import render_metric_card
from src.database import DatabaseManager
from src.integration import RetainIQEngine


def render_batch_scoring(engine: RetainIQEngine, db_manager: DatabaseManager):
    """Render Batch CSV Scoring view."""
    st.markdown("## 📁 Batch Customer CSV Scoring")
    st.markdown(
        "<p style='color: #94A3B8; margin-top: -10px; font-size: 0.95rem;'>"
        "Upload a batch CSV file of customer profiles to run bulk ML inference, portfolio segmentation, and retention action generation."
        "</p>",
        unsafe_allow_html=True,
    )

    # 1. Downloadable Template Generator
    col_t1, col_t2 = st.columns([1.5, 1])

    with col_t1:
        st.markdown(
            "Upload your customer features CSV file below. The file should contain customer behavioral metrics."
        )

    with col_t2:
        # Generate sample template CSV
        template_df = pd.DataFrame(
            [
                {
                    "customer_id": "CUST_9001",
                    "recency_days": 12.0,
                    "frequency": 8,
                    "monetary_value": 3200.0,
                    "tenure_days": 240.0,
                    "avg_order_value": 400.0,
                    "avg_units_per_order": 65.0,
                    "product_diversity": 45,
                    "discount_dependency": 0.25,
                    "avg_purchase_interval_days": 28.0,
                },
                {
                    "customer_id": "CUST_9002",
                    "recency_days": 210.0,
                    "frequency": 2,
                    "monetary_value": 150.0,
                    "tenure_days": 250.0,
                    "avg_order_value": 75.0,
                    "avg_units_per_order": 10.0,
                    "product_diversity": 5,
                    "discount_dependency": 0.60,
                    "avg_purchase_interval_days": 40.0,
                },
                {
                    "customer_id": "CUST_9003",
                    "recency_days": 115.0,
                    "frequency": 12,
                    "monetary_value": 4500.0,
                    "tenure_days": 320.0,
                    "avg_order_value": 375.0,
                    "avg_units_per_order": 80.0,
                    "product_diversity": 60,
                    "discount_dependency": 0.30,
                    "avg_purchase_interval_days": 20.0,
                },
            ]
        )
        csv_template = template_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Sample CSV Template",
            data=csv_template,
            file_name="retainiq_customer_template.csv",
            mime="text/csv",
            use_container_width=True,
        )

    # 2. File Upload Box
    uploaded_file = st.file_uploader(
        "Choose a CSV file to score", type=["csv"]
    )

    save_db_toggle = st.checkbox(
        "Automatically commit scored results to SQLite database", value=True
    )

    if uploaded_file is not None:
        try:
            input_df = pd.read_csv(uploaded_file)
            st.success(
                f"Successfully parsed CSV: {len(input_df):,} customer rows loaded."
            )

            # Validate input columns
            required_cols = engine.feature_names
            missing_cols = [c for c in required_cols if c not in input_df.columns]

            if missing_cols:
                # If only core RFM columns exist, offer smart fallback imputation
                st.warning(
                    f"Notice: Missing optional feature columns: {missing_cols}. Imputing baseline averages."
                )
                for col in missing_cols:
                    if col == "product_diversity":
                        input_df[col] = 10
                    elif col == "discount_dependency":
                        input_df[col] = 0.40
                    elif col == "avg_purchase_interval_days":
                        input_df[col] = 30.0
                    elif col == "tenure_days":
                        input_df[col] = input_df.get("recency_days", 90.0)
                    elif col == "avg_order_value":
                        input_df[col] = input_df["monetary_value"] / input_df[
                            "frequency"
                        ].clip(lower=1)
                    elif col == "avg_units_per_order":
                        input_df[col] = 50.0

            # Execute batch scoring
            with st.spinner("Scoring customer accounts with ML models..."):
                scored_df = engine.predict_batch(
                    input_df, save_to_db=save_db_toggle
                )

            # 3. Batch Scoring Results Overview
            st.markdown("---")
            st.markdown("### 📊 Scored Portfolio Summary")

            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_metric_card(
                    "Total Scored",
                    f"{len(scored_df):,}",
                    "Uploaded accounts",
                    "#3B82F6",
                )
            with k2:
                avg_risk = scored_df["churn_probability"].mean()
                render_metric_card(
                    "Avg Churn Risk",
                    f"{avg_risk * 100:.1f}%",
                    "Expected lapse",
                    "#F59E0B",
                )
            with k3:
                tot_clv = scored_df["predicted_clv"].sum()
                render_metric_card(
                    "Projected CLV",
                    f"${tot_clv:,.0f}",
                    "6-Month forward total",
                    "#10B981",
                )
            with k4:
                at_risk = len(
                    scored_df[
                        scored_df["customer_segment"] == "High Value At Risk"
                    ]
                )
                render_metric_card(
                    "High-Value At Risk",
                    f"{at_risk:,}",
                    "Requires urgent action",
                    "#EF4444",
                )

            col_res_chart, col_res_tbl = st.columns([1, 1.4])
            with col_res_chart:
                st.plotly_chart(
                    plot_segment_donut(scored_df), use_container_width=True
                )

            with col_res_tbl:
                st.markdown("#### Scored Records Preview")
                display_cols = [
                    "customer_id",
                    "customer_segment",
                    "predicted_clv",
                    "churn_probability",
                    "recommended_action",
                ]
                st.dataframe(
                    scored_df[display_cols].head(10), use_container_width=True
                )

            # Download Scored CSV
            scored_csv = scored_df.to_csv(index=False)
            st.download_button(
                label="📥 Export Scored Results to CSV",
                data=scored_csv,
                file_name="retainiq_scored_customers.csv",
                mime="text/csv",
                use_container_width=True,
            )

        except Exception as e:
            st.error(f"Error processing CSV: {e}")


if __name__ == "__main__":
    db = DatabaseManager()
    engine = RetainIQEngine()
    render_batch_scoring(engine, db)
