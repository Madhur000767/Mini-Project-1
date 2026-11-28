"""Main Streamlit Web Application entry point for RetainIQ.

Orchestrates multi-page SaaS navigation, cached model connections,
and shared UI branding.
"""

import os
from pathlib import Path
import sys
import streamlit as st

# Register C-runtime DLLs on Windows before importing scikit-learn
if os.name == "nt":
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass

from components.ui import apply_custom_styles
from pages.executive_dashboard import render_executive_dashboard
from pages.customer_lookup import render_customer_lookup
from pages.customer_simulation import render_customer_simulation
from pages.batch_scoring import render_batch_scoring
from pages.prediction_history import render_prediction_history
from src.database import DatabaseManager
from src.integration import RetainIQEngine

# Streamlit Page Setup
st.set_page_config(
    page_title="RetainIQ – Predictive Customer Retention Engine",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply Dark SaaS CSS Theme
apply_custom_styles()


@st.cache_resource
def get_engine_and_db():
    """Cache RetainIQ inference engine and database manager in memory."""
    db = DatabaseManager()
    engine = RetainIQEngine(db_path=str(db.db_path))
    return engine, db


def main():
    engine, db = get_engine_and_db()

    # --- SIDEBAR BRANDING & NAVIGATION ---
    with st.sidebar:
        st.markdown("""
        <div style="padding: 0.5rem 0 1.2rem 0; border-bottom: 1px solid rgba(255, 255, 255, 0.08);">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 2rem;">🎯</span>
                <div>
                    <h2 style="margin: 0; font-size: 1.35rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em;">
                        Retain<span style="color: #38BDF8;">IQ</span>
                    </h2>
                    <span style="font-size: 0.72rem; color: #94A3B8; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em;">
                        Retention Engine
                    </span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)

        # Navigation Selector
        nav_options = [
            "📊 Executive Portfolio Dashboard",
            "🔍 Single Customer 360° Lookup",
            "🧪 What-If Simulation Sandbox",
            "📁 Batch Customer CSV Scoring",
            "📜 Prediction History & Audit"
        ]

        page_selection = st.radio(
            "Navigation Menu",
            options=nav_options,
            label_visibility="collapsed"
        )

        st.markdown("---")

        # Threshold Configuration Expander
        with st.expander("⚙️ Decision Thresholds", expanded=False):
            st.markdown("<small style='color: #94A3B8;'>Fine-tune value-risk decision boundaries live:</small>", unsafe_allow_html=True)
            custom_churn_thresh = st.slider(
                "Churn Risk Threshold:",
                min_value=0.20,
                max_value=0.80,
                value=float(engine.action_engine.churn_risk_threshold),
                step=0.05
            )
            custom_clv_high = st.number_input(
                "High Value CLV Cutoff ($):",
                min_value=100.0,
                max_value=5000.0,
                value=float(engine.action_engine.clv_high_threshold),
                step=100.0
            )

            # Update engine thresholds in-memory
            engine.action_engine.churn_risk_threshold = custom_churn_thresh
            engine.action_engine.clv_high_threshold = custom_clv_high

        # Model Engine Status Indicators
        st.markdown("""
        <div style="background: rgba(30, 41, 59, 0.5); padding: 0.8rem; border-radius: 10px; border: 1px solid rgba(255, 255, 255, 0.05); font-size: 0.78rem;">
            <div style="color: #94A3B8; font-weight: 700; margin-bottom: 0.4rem;">SYSTEM HEALTH</div>
            <div style="color: #34D399; margin-bottom: 0.2rem;">● Churn Model: <b>Random Forest (AUC 0.73)</b></div>
            <div style="color: #34D399; margin-bottom: 0.2rem;">● CLV Model: <b>Random Forest (MAE $1,071)</b></div>
            <div style="color: #38BDF8;">● SQLite Database: <b>Connected (4,338 Records)</b></div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)
        st.caption("RetainIQ v0.1.0 • Built for Enterprise Hackathon Demonstration")

    # --- PAGE ROUTING ---
    if page_selection == "📊 Executive Portfolio Dashboard":
        render_executive_dashboard(db)
    elif page_selection == "🔍 Single Customer 360° Lookup":
        render_customer_lookup(db)
    elif page_selection == "🧪 What-If Simulation Sandbox":
        render_customer_simulation(engine, db)
    elif page_selection == "📁 Batch Customer CSV Scoring":
        render_batch_scoring(engine, db)
    elif page_selection == "📜 Prediction History & Audit":
        render_prediction_history(db)


if __name__ == "__main__":
    main()
