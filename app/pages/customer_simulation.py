"""Interactive What-If Customer Simulation Sandbox page."""

from pathlib import Path
import pandas as pd
import streamlit as st

from components.ui import get_segment_badge_html, render_metric_card
from src.database import DatabaseManager
from src.integration import RetainIQEngine


def render_customer_simulation(engine: RetainIQEngine, db_manager: DatabaseManager):
    """Render What-If Customer Simulation Sandbox."""
    st.markdown("## 🧪 What-If Retention Simulation Sandbox")
    st.markdown(
        "<p style='color: #94A3B8; margin-top: -10px; font-size: 0.95rem;'>"
        "Adjust customer behavioral parameters to test how interventions impact churn risk, projected revenue, and tactical recommendations."
        "</p>",
        unsafe_allow_html=True,
    )

    st.markdown(
        """
    <div class="sim-pill">
        ⚡ SIMULATION MODE (READ-ONLY) — Experiment with live model inferences without altering database records.
    </div>
    """,
        unsafe_allow_html=True,
    )

    # Load baseline customers from database for pre-fill
    df_all = db_manager.get_all_predictions()
    snapshot_path = Path("data/processed/customer_features_snapshot.csv")
    snapshot_df = (
        pd.read_csv(snapshot_path, index_col=0)
        if snapshot_path.exists()
        else pd.DataFrame()
    )
    if not snapshot_df.empty:
        snapshot_df.index = snapshot_df.index.astype(str)

    # 1. Option to prefill from existing customer
    col_pre1, col_pre2 = st.columns([1.5, 2])
    with col_pre1:
        prefill_option = st.selectbox(
            "Pre-fill with an existing customer baseline:",
            options=["-- Start with Custom Profile --"]
            + (df_all["customer_id"].tolist() if not df_all.empty else []),
            index=0,
        )

    # Default values
    defaults = {
        "recency_days": 45.0,
        "frequency": 4,
        "monetary_value": 850.0,
        "tenure_days": 180.0,
        "avg_order_value": 212.50,
        "avg_units_per_order": 120.0,
        "product_diversity": 25,
        "discount_dependency": 0.40,
        "avg_purchase_interval_days": 30.0,
    }

    baseline_result = None
    if (
        prefill_option != "-- Start with Custom Profile --"
        and not snapshot_df.empty
    ):
        if prefill_option in snapshot_df.index:
            defaults = snapshot_df.loc[prefill_option].to_dict()
            baseline_result = db_manager.get_customer_prediction(prefill_option)

    st.markdown("### 🎛️ Adjust Behavioral Levers")

    # Input Form
    with st.form("simulation_form"):
        col_inp1, col_inp2, col_inp3 = st.columns(3)

        with col_inp1:
            recency = st.slider(
                "Days Since Last Purchase (Recency):",
                min_value=1.0,
                max_value=365.0,
                value=float(defaults.get("recency_days", 45.0)),
                step=1.0,
                help="Fewer days since last purchase indicates active engagement",
            )
            frequency = st.number_input(
                "Lifetime Purchase Orders (Frequency):",
                min_value=1,
                max_value=250,
                value=int(defaults.get("frequency", 4)),
                step=1,
            )
            monetary = st.number_input(
                "Cumulative Historical Spend ($):",
                min_value=10.0,
                max_value=100000.0,
                value=float(defaults.get("monetary_value", 850.0)),
                step=50.0,
            )

        with col_inp2:
            tenure = st.slider(
                "Customer Tenure (Days):",
                min_value=1.0,
                max_value=375.0,
                value=float(defaults.get("tenure_days", 180.0)),
                step=1.0,
            )
            aov = st.number_input(
                "Average Order Value ($):",
                min_value=5.0,
                max_value=25000.0,
                value=float(
                    defaults.get("avg_order_value", monetary / max(frequency, 1))
                ),
                step=25.0,
            )
            interval = st.slider(
                "Avg Purchase Interval (Days):",
                min_value=0.0,
                max_value=180.0,
                value=float(defaults.get("avg_purchase_interval_days", 30.0)),
                step=1.0,
            )

        with col_inp3:
            diversity = st.number_input(
                "Product Diversity (Unique Items):",
                min_value=1,
                max_value=500,
                value=int(defaults.get("product_diversity", 25)),
                step=1,
            )
            discount_dep = st.slider(
                "Discount Item Ratio (0 = None, 1 = All):",
                min_value=0.0,
                max_value=1.0,
                value=float(defaults.get("discount_dependency", 0.40)),
                step=0.05,
            )
            units_per_order = st.number_input(
                "Average Units per Order:",
                min_value=1.0,
                max_value=5000.0,
                value=float(defaults.get("avg_units_per_order", 120.0)),
                step=10.0,
            )

        submit_btn = st.form_submit_button(
            "⚡ Run Live Simulation", use_container_width=True
        )

    # 2. Run Live Model Inference on Simulated Profile
    simulated_features = {
        "recency_days": recency,
        "frequency": frequency,
        "monetary_value": monetary,
        "tenure_days": tenure,
        "avg_order_value": aov,
        "avg_units_per_order": units_per_order,
        "product_diversity": diversity,
        "discount_dependency": discount_dep,
        "avg_purchase_interval_days": interval,
    }

    # Execute simulation (save_to_db=False ensures database safety)
    sim_result = engine.predict_single_customer(
        customer_id="SIMULATED_CUSTOMER",
        features=simulated_features,
        save_to_db=False,
    )

    st.markdown("---")
    st.markdown("### 📊 Simulation Outcomes")

    # If baseline is available, display Before vs After comparison
    if baseline_result:
        st.markdown(
            f"**Comparing against baseline customer: `{prefill_option}`**"
        )
        res_col1, res_col2 = st.columns(2)

        with res_col1:
            st.markdown("#### 🔵 Baseline State")
            render_metric_card(
                label="Baseline Projected CLV",
                value=f"${baseline_result['predicted_clv']:,.2f}",
                subtext="Recorded projection",
                border_color="#64748B",
            )
            render_metric_card(
                label="Baseline Churn Risk",
                value=f"{baseline_result['churn_probability'] * 100:.1f}%",
                subtext=f"Segment: {baseline_result['customer_segment']}",
                border_color="#64748B",
            )

        with res_col2:
            st.markdown("#### 🟢 Simulated State")
            clv_delta = (
                sim_result["predicted_clv"] - baseline_result["predicted_clv"]
            )
            churn_delta = (
                sim_result["churn_probability"]
                - baseline_result["churn_probability"]
            ) * 100

            render_metric_card(
                label="Simulated Projected CLV",
                value=f"${sim_result['predicted_clv']:,.2f}",
                subtext=f"Delta: {'+' if clv_delta >= 0 else ''}${clv_delta:,.2f}",
                border_color="#10B981" if clv_delta >= 0 else "#EF4444",
            )
            render_metric_card(
                label="Simulated Churn Risk",
                value=f"{sim_result['churn_probability'] * 100:.1f}%",
                subtext=f"Delta: {'+' if churn_delta >= 0 else ''}{churn_delta:.1f}% risk",
                border_color="#10B981" if churn_delta <= 0 else "#EF4444",
            )
    else:
        # Standard Single Simulation View
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            render_metric_card(
                label="Simulated 6-Month CLV",
                value=f"${sim_result['predicted_clv']:,.2f}",
                subtext="Model-forecasted revenue",
                border_color="#10B981",
            )
        with sc2:
            risk_color = (
                "#10B981"
                if sim_result["churn_probability"] < 0.35
                else "#F59E0B"
                if sim_result["churn_probability"] < 0.55
                else "#EF4444"
            )
            render_metric_card(
                label="Simulated Churn Risk",
                value=f"{sim_result['churn_probability'] * 100:.1f}%",
                subtext="Estimated lapse likelihood",
                border_color=risk_color,
            )
        with sc3:
            badge_html = get_segment_badge_html(sim_result["customer_segment"])
            st.markdown(
                f"""
            <div class="metric-card" style="border-top: 3px solid #8B5CF6; min-height: 125px;">
                <div class="metric-label">Simulated Segment</div>
                <div style="margin-top: 0.8rem;">{badge_html}</div>
            </div>
            """,
                unsafe_allow_html=True,
            )

    # Next Best Action Card
    st.markdown(
        f"""
    <div class="action-card">
        <h4 style="margin: 0; color: #60A5FA;">🎯 Prescribed Next Best Action: {sim_result['recommended_action']}</h4>
        <p style="margin: 0.6rem 0 0 0; color: #CBD5E1; font-size: 0.95rem; line-height: 1.6;">
            <b>Tactical Playbook:</b> {sim_result['action_tactics']}<br>
            <b>Channel:</b> {sim_result['recommended_channel']} | <b>Priority:</b> {sim_result['priority']}<br><br>
            <b>Model Explanation:</b> {sim_result['action_explanation']}
        </p>
    </div>
    """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    db = DatabaseManager()
    engine = RetainIQEngine()
    render_customer_simulation(engine, db)
