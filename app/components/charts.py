"""Interactive Plotly visualization components for RetainIQ."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Global SaaS Dark Theme Palette
SEGMENT_COLORS = {
    "Champions": "#10B981",          # Emerald Green
    "Potential VIP": "#3B82F6",       # Cobalt Blue
    "Needs Attention": "#F59E0B",     # Warning Amber
    "High Value At Risk": "#EF4444",  # Danger Crimson
    "Low Value Risk": "#64748B",      # Slate Grey
    "Standard / Casual": "#94A3B8"    # Soft Neutral
}

DARK_LAYOUT = dict(
    paper_bgcolor="rgba(15, 23, 42, 0.4)",
    plot_bgcolor="rgba(15, 23, 42, 0.2)",
    font=dict(family="Plus Jakarta Sans, sans-serif", color="#CBD5E1"),
    margin=dict(l=20, r=20, t=40, b=20),
    xaxis=dict(gridcolor="rgba(255, 255, 255, 0.06)", zerolinecolor="rgba(255, 255, 255, 0.1)"),
    yaxis=dict(gridcolor="rgba(255, 255, 255, 0.06)", zerolinecolor="rgba(255, 255, 255, 0.1)")
)


def plot_segment_donut(df: pd.DataFrame) -> go.Figure:
    """Render a clean donut chart showing customer distribution by segment."""
    counts = df["customer_segment"].value_counts().reset_index()
    counts.columns = ["Segment", "Count"]

    colors = [SEGMENT_COLORS.get(seg, "#64748B") for seg in counts["Segment"]]

    fig = go.Figure(data=[
        go.Pie(
            labels=counts["Segment"],
            values=counts["Count"],
            hole=0.55,
            marker=dict(colors=colors, line=dict(color="#0F172A", width=2)),
            textinfo="percent+label",
            hoverinfo="label+value+percent",
            textposition="outside"
        )
    ])

    fig.update_layout(
        **DARK_LAYOUT,
        title=dict(text="<b>Customer Portfolio Segmentation</b>", font=dict(size=16, color="#F8FAFC")),
        showlegend=False,
        height=320
    )
    return fig


def plot_value_risk_scatter(
    df: pd.DataFrame,
    churn_threshold: float = 0.50,
    clv_threshold: float = 500.0,
    max_points: int = 1500
) -> go.Figure:
    """Render interactive Value vs Risk matrix scatter plot."""
    # Subsample if large to maintain 60fps interactivity
    sample_df = df.sample(n=min(len(df), max_points), random_state=42) if len(df) > max_points else df.copy()

    # Create readable percentage strings for hover
    sample_df["churn_pct"] = (sample_df["churn_probability"] * 100).round(1).astype(str) + "%"
    sample_df["clv_formatted"] = "$" + sample_df["predicted_clv"].apply(lambda x: f"{x:,.2f}")

    fig = px.scatter(
        sample_df,
        x="churn_probability",
        y="predicted_clv",
        color="customer_segment",
        color_discrete_map=SEGMENT_COLORS,
        custom_data=["customer_id", "clv_formatted", "churn_pct", "customer_segment"],
        log_y=True,  # Logarithmic scale handles heavy tail wholesale orders cleanly
        labels={
            "churn_probability": "Churn Risk Probability (0.0 → 1.0)",
            "predicted_clv": "Predicted 6-Month CLV ($ - Log Scale)",
            "customer_segment": "Segment"
        }
    )

    fig.update_traces(
        marker=dict(size=7, opacity=0.75, line=dict(width=0.5, color="#FFFFFF")),
        hovertemplate=(
            "<b>Customer %{customdata[0]}</b><br>"
            "Segment: %{customdata[3]}<br>"
            "Projected 6-Mo CLV: %{customdata[1]}<br>"
            "Churn Risk: %{customdata[2]}<extra></extra>"
        )
    )

    # Add quadrant dividing lines
    fig.add_vline(
        x=churn_threshold, line_dash="dash", line_color="rgba(239, 68, 68, 0.4)",
        annotation_text=f"Risk Cutoff ({churn_threshold:.2f})", annotation_position="top left",
        annotation_font=dict(color="#EF4444", size=10)
    )
    fig.add_hline(
        y=clv_threshold, line_dash="dash", line_color="rgba(16, 185, 129, 0.4)",
        annotation_text=f"High Value Cutoff (${clv_threshold:,.0f})", annotation_position="bottom right",
        annotation_font=dict(color="#10B981", size=10)
    )

    fig.update_layout(
        **DARK_LAYOUT,
        title=dict(text="<b>Value vs. Risk Decision Matrix</b>", font=dict(size=16, color="#F8FAFC")),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
        height=450
    )
    return fig


def plot_churn_distribution(df: pd.DataFrame) -> go.Figure:
    """Render churn probability histogram distribution."""
    fig = px.histogram(
        df,
        x="churn_probability",
        nbins=25,
        color_discrete_sequence=["#3B82F6"],
        labels={"churn_probability": "Churn Probability", "count": "Customer Count"}
    )
    fig.update_traces(marker=dict(line=dict(color="#0F172A", width=1)))
    fig.update_layout(
        **DARK_LAYOUT,
        title=dict(text="<b>Portfolio Churn Probability Distribution</b>", font=dict(size=14, color="#F8FAFC")),
        height=280,
        bargap=0.08
    )
    return fig


def plot_customer_benchmark(customer_features: dict, population_medians: dict) -> go.Figure:
    """Render a comparative horizontal bar chart comparing a customer against benchmark medians."""
    metrics = ["recency_days", "frequency", "monetary_value", "avg_order_value"]
    labels = ["Recency (Days)", "Frequency (Orders)", "Monetary Spend ($)", "Avg Order Value ($)"]

    cust_vals = [customer_features.get(m, 0.0) for m in metrics]
    med_vals = [population_medians.get(m, 1.0) for m in metrics]

    # Ratio relative to median (1.0 = exactly median)
    ratios = [round(c / max(m, 0.001), 2) for c, m in zip(cust_vals, med_vals)]

    bar_colors = ["#34D399" if r >= 1.0 else "#F87171" for r in ratios]

    fig = go.Figure(go.Bar(
        x=ratios,
        y=labels,
        orientation="h",
        marker=dict(color=bar_colors),
        text=[f"{r:.1f}x Median" for r in ratios],
        textposition="outside"
    ))

    fig.add_vline(x=1.0, line_dash="dash", line_color="#94A3B8", annotation_text="Portfolio Median")

    fig.update_layout(
        **DARK_LAYOUT,
        title=dict(text="<b>Behavioral Profile vs. Portfolio Median</b>", font=dict(size=14, color="#F8FAFC")),
        height=260,
        xaxis=dict(title="Ratio to Median (1.0x = Average)", gridcolor="rgba(255,255,255,0.06)")
    )
    return fig
