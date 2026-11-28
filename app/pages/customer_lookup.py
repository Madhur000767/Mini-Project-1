"""Single Customer 360 Lookup & Action Recommendation page."""

from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st

from components.charts import plot_customer_benchmark
from components.ui import get_segment_badge_html, render_metric_card
from src.database import DatabaseManager


def render_customer_lookup(db_manager: DatabaseManager):
    """Render Single Customer 360 Lookup view."""
    st.markdown("## 🔍 Single Customer 360° Lookup")
    st.markdown(
        "<p style='color: #94A3B8; margin-top: -10px; font-size: 0.95rem;'>"
        "Inspect an individual customer's churn risk, forward value projection, and personalized next-best action plan."
        "</p>",
        unsafe_allow_html=True,
    )

    # Load all customer records from DB
    df_all = db_manager.get_all_predictions()

    if df_all.empty:
        st.warning("⚠️ No customer records available in database.")
        return

    # Load full snapshot features for deep behavioral signals
    snapshot_path = Path("data/processed/customer_features_snapshot.csv")
    snapshot_df = (
        pd.read_csv(snapshot_path, index_col=0)
        if snapshot_path.exists()
        else pd.DataFrame()
    )
    if not snapshot_df.empty:
        snapshot_df.index = snapshot_df.index.astype(str)

    # Customer Selection Controls
    all_customer_ids = df_all["customer_id"].tolist()

    # Pre-select interesting sample customers if available
    highlighted_samples = [
        cid
        for cid in ["17850", "17511", "18241", "18192", "16494"]
        if cid in all_customer_ids
    ]
    default_cid = (
        highlighted_samples[0] if highlighted_samples else all_customer_ids[0]
    )

    col_search1, col_search2 = st.columns([1.2, 1.8])

    with col_search1:
        selected_cid = st.selectbox(
            "Select or Search Customer ID:",
            options=all_customer_ids,
            index=(
                all_customer_ids.index(default_cid)
                if default_cid in all_customer_ids
                else 0
            ),
            help="Choose from 4,338 scored customer accounts",
        )

    with col_search2:
        st.markdown(
            """
        <div style="padding-top: 1.8rem; font-size: 0.85rem; color: #94A3B8;">
            <b>Quick Samples:</b>
            <code>17850</code> (High Risk), <code>17511</code> (Top Champion), <code>18241</code> (Potential VIP), <code>16494</code> (Low Value Risk)
        </div>
        """,
            unsafe_allow_html=True,
        )

    # Fetch customer record
    cust_rec = db_manager.get_customer_prediction(selected_cid)
    if not cust_rec:
        st.error(f"Customer ID '{selected_cid}' not found in database.")
        return

    st.markdown("---")

    # 1. Prediction & Score Header
    kpi1, kpi2, kpi3 = st.columns([1, 1, 1.2])

    with kpi1:
        render_metric_card(
            label="Projected 6-Month CLV",
            value=f"${cust_rec['predicted_clv']:,.2f}",
            subtext="ML-forecasted future revenue",
            border_color="#10B981",
        )

    with kpi2:
        churn_pct = cust_rec["churn_probability"] * 100
        risk_color = (
            "#10B981"
            if churn_pct < 35
            else "#F59E0B"
            if churn_pct < 55
            else "#EF4444"
        )
        render_metric_card(
            label="Churn Probability",
            value=f"{churn_pct:.1f}%",
            subtext=(
                "Low lapse risk"
                if churn_pct < 35
                else "Moderate risk"
                if churn_pct < 55
                else "CRITICAL AT-RISK"
            ),
            border_color=risk_color,
        )

    with kpi3:
        segment = cust_rec["customer_segment"]
        badge_html = get_segment_badge_html(segment)
        st.markdown(
            f"""
        <div class="metric-card" style="border-top: 3px solid #8B5CF6; min-height: 125px;">
            <div class="metric-label">Assigned Portfolio Segment</div>
            <div style="margin-top: 0.8rem;">{badge_html}</div>
            <div class="metric-sub" style="margin-top: 0.6rem;">Threshold: 50% Churn / $500 CLV</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # 2. Recommended Next Best Action & Strategy Card
    is_urgent = segment == "High Value At Risk"
    card_class = (
        "action-card urgent"
        if is_urgent
        else "action-card medium"
        if segment == "Champions"
        else "action-card"
    )
    priority_badge = (
        '<span style="background: #EF4444; color: white; padding: 2px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 700;">URGENT</span>'
        if is_urgent
        else '<span style="background: #3B82F6; color: white; padding: 2px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 700;">NORMAL</span>'
    )

    st.markdown(
        f"""
    <div class="{card_class}">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <h3 style="margin: 0; color: #F8FAFC;">🎯 Prescribed Next Best Action: {cust_rec['recommended_action']}</h3>
            {priority_badge}
        </div>
        <div style="margin-top: 1rem; color: #CBD5E1; font-size: 0.95rem; line-height: 1.6;">
            <b>Tactical Implementation:</b> {cust_rec['action_explanation']}
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # 3. Behavioral Features Breakdown
    st.markdown("### 📈 Customer Behavioral Signals")

    # Extract behavioral signals from snapshot or fallback to DB record
    features_dict = {}
    if not snapshot_df.empty and selected_cid in snapshot_df.index:
        features_dict = snapshot_df.loc[selected_cid].to_dict()
    else:
        features_dict = {
            "recency_days": cust_rec.get("recency_days", 0),
            "frequency": cust_rec.get("frequency", 0),
            "monetary_value": cust_rec.get("monetary_value", 0),
        }

    fb_col1, fb_col2, fb_col3, fb_col4, fb_col5 = st.columns(5)

    with fb_col1:
        st.markdown(
            f"""
        <div class="feature-box">
            <div class="feature-box-title">Recency</div>
            <div class="feature-box-val">{features_dict.get('recency_days', 0):.0f} days</div>
            <div style="font-size: 0.7rem; color: #64748B;">Since last order</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with fb_col2:
        st.markdown(
            f"""
        <div class="feature-box">
            <div class="feature-box-title">Frequency</div>
            <div class="feature-box-val">{int(features_dict.get('frequency', 0))} orders</div>
            <div style="font-size: 0.7rem; color: #64748B;">Lifetime orders</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with fb_col3:
        st.markdown(
            f"""
        <div class="feature-box">
            <div class="feature-box-title">Historical Spend</div>
            <div class="feature-box-val">${features_dict.get('monetary_value', 0):,.2f}</div>
            <div style="font-size: 0.7rem; color: #64748B;">Cumulative revenue</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with fb_col4:
        st.markdown(
            f"""
        <div class="feature-box">
            <div class="feature-box-title">Avg Order Value</div>
            <div class="feature-box-val">${features_dict.get('avg_order_value', 0):,.2f}</div>
            <div style="font-size: 0.7rem; color: #64748B;">Spend per order</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with fb_col5:
        st.markdown(
            f"""
        <div class="feature-box">
            <div class="feature-box-title">Order Interval</div>
            <div class="feature-box-val">{features_dict.get('avg_purchase_interval_days', 0):.1f} days</div>
            <div style="font-size: 0.7rem; color: #64748B;">Cadence gap</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    # 4. Comparative Benchmark Chart
    if not snapshot_df.empty:
        population_medians = snapshot_df.median().to_dict()
        st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)
        st.plotly_chart(
            plot_customer_benchmark(features_dict, population_medians),
            use_container_width=True,
        )


if __name__ == "__main__":
    db = DatabaseManager()
    render_customer_lookup(db)
