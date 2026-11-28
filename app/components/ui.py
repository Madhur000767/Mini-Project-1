"""Custom UI styling and reusable HTML/CSS components for RetainIQ."""

import streamlit as st


def apply_custom_styles():
    """Inject modern SaaS dark-theme styling into the Streamlit app."""
    custom_css = """
    <style>
        /* Base typography & theme overrides */
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        /* Top Header Styling */
        .header-container {
            padding: 1.2rem 1.8rem;
            background: linear-gradient(135deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.9) 100%);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 16px;
            margin-bottom: 1.8rem;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
            backdrop-filter: blur(12px);
        }

        /* Custom KPI Metric Cards */
        .metric-card {
            background: linear-gradient(145deg, #1E293B 0%, #0F172A 100%);
            border: 1px solid rgba(255, 255, 255, 0.06);
            border-radius: 14px;
            padding: 1.4rem;
            position: relative;
            overflow: hidden;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
            transition: transform 0.2s ease, border-color 0.2s ease;
        }

        .metric-card:hover {
            transform: translateY(-2px);
            border-color: rgba(59, 130, 246, 0.4);
        }

        .metric-label {
            font-size: 0.85rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #94A3B8;
            margin-bottom: 0.4rem;
        }

        .metric-value {
            font-size: 1.85rem;
            font-weight: 800;
            color: #F8FAFC;
            line-height: 1.2;
        }

        .metric-sub {
            font-size: 0.8rem;
            color: #64748B;
            margin-top: 0.4rem;
        }

        /* Segment Badges */
        .segment-badge {
            display: inline-block;
            padding: 0.35rem 0.85rem;
            font-size: 0.8rem;
            font-weight: 700;
            border-radius: 9999px;
            letter-spacing: 0.025em;
            text-transform: uppercase;
        }

        .badge-champions {
            background-color: rgba(16, 185, 129, 0.15);
            color: #34D399;
            border: 1px solid rgba(52, 211, 153, 0.3);
        }

        .badge-potential-vip {
            background-color: rgba(59, 130, 246, 0.15);
            color: #60A5FA;
            border: 1px solid rgba(96, 165, 250, 0.3);
        }

        .badge-needs-attention {
            background-color: rgba(245, 158, 11, 0.15);
            color: #FBBF24;
            border: 1px solid rgba(251, 191, 36, 0.3);
        }

        .badge-high-value-risk {
            background-color: rgba(239, 68, 68, 0.15);
            color: #F87171;
            border: 1px solid rgba(248, 113, 113, 0.4);
            animation: pulse-border 2s infinite;
        }

        .badge-low-value-risk {
            background-color: rgba(148, 163, 184, 0.12);
            color: #CBD5E1;
            border: 1px solid rgba(203, 213, 225, 0.2);
        }

        .badge-standard {
            background-color: rgba(100, 116, 139, 0.15);
            color: #94A3B8;
            border: 1px solid rgba(148, 163, 184, 0.2);
        }

        @keyframes pulse-border {
            0%, 100% { border-color: rgba(248, 113, 113, 0.4); }
            50% { border-color: rgba(248, 113, 113, 0.8); }
        }

        /* Action Recommendation Cards */
        .action-card {
            background: linear-gradient(135deg, rgba(30, 41, 59, 0.8) 0%, rgba(15, 23, 42, 0.95) 100%);
            border-left: 4px solid #3B82F6;
            border-radius: 12px;
            padding: 1.4rem;
            margin-top: 1rem;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.25);
        }

        .action-card.urgent {
            border-left-color: #EF4444;
            background: linear-gradient(135deg, rgba(69, 10, 10, 0.3) 0%, rgba(15, 23, 42, 0.95) 100%);
        }

        .action-card.medium {
            border-left-color: #10B981;
        }

        /* Feature grid styling */
        .feature-box {
            background: rgba(30, 41, 59, 0.5);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 10px;
            padding: 0.9rem;
            text-align: center;
        }

        .feature-box-title {
            font-size: 0.75rem;
            color: #94A3B8;
            font-weight: 600;
            text-transform: uppercase;
        }

        .feature-box-val {
            font-size: 1.2rem;
            font-weight: 700;
            color: #F1F5F9;
            margin-top: 0.2rem;
        }

        /* Simulation mode pill */
        .sim-pill {
            background: rgba(245, 158, 11, 0.15);
            color: #F59E0B;
            border: 1px dashed rgba(245, 158, 11, 0.5);
            padding: 0.3rem 0.8rem;
            border-radius: 8px;
            font-size: 0.8rem;
            font-weight: 600;
            display: inline-block;
            margin-bottom: 0.8rem;
        }
    </style>
    """
    st.markdown(custom_css, unsafe_allow_html=True)


def render_metric_card(label: str, value: str, subtext: str = "", border_color: str = "#3B82F6"):
    """Render a modern SaaS KPI metric card."""
    card_html = f"""
    <div class="metric-card" style="border-top: 3px solid {border_color};">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        <div class="metric-sub">{subtext}</div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)


def get_segment_badge_html(segment: str) -> str:
    """Return styled HTML badge for a customer segment."""
    mapping = {
        "Champions": ("badge-champions", "👑 Champions"),
        "Potential VIP": ("badge-potential-vip", "⭐ Potential VIP"),
        "High Value At Risk": ("badge-high-value-risk", "🚨 High Value At Risk"),
        "Needs Attention": ("badge-needs-attention", "⚠️ Needs Attention"),
        "Low Value Risk": ("badge-low-value-risk", "📉 Low Value Risk"),
        "Standard / Casual": ("badge-standard", "☕ Standard / Casual")
    }
    css_class, display_text = mapping.get(segment, ("badge-standard", segment))
    return f'<span class="segment-badge {css_class}">{display_text}</span>'
