"""Page 5 — Event Timeline"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from dashboard.state import ensure_pipeline_run

CHART_LAYOUT = dict(
    paper_bgcolor="#faf8f5", plot_bgcolor="#ffffff",
    margin=dict(l=0, r=0, t=10, b=0),
    font=dict(family="Inter, sans-serif", color="#7a6f5e"),
)

CAT_COLORS = {
    "authentication": "#2e6da4",
    "firewall":       "#2e7d32",
    "application":    "#b8860b",
}


def render():
    st.markdown("# 📅 Event Timeline")

    result = ensure_pipeline_run()
    df = result["unified_df"].copy()
    incidents = result["incidents"]

    if df.empty or "timestamp_utc" not in df.columns:
        st.info("No timeline data available.")
        return

    df = df.dropna(subset=["timestamp_utc"])

    with st.sidebar:
        st.markdown("### Controls")
        categories = ["All"] + sorted(df["event_category"].dropna().unique().tolist())
        cat = st.selectbox("Category", categories)
        max_points = st.slider("Max points", 200, 5000, 2000, step=200)
        show_incidents = st.toggle("Show incident markers", value=True)

    if cat != "All":
        df = df[df["event_category"] == cat]

    df = df.sort_values("timestamp_utc").tail(max_points)

    m1, m2, m3 = st.columns(3)
    m1.metric("Events Shown", f"{len(df):,}")
    m2.metric("Time Span",
              f"{(df['timestamp_utc'].max() - df['timestamp_utc'].min()).seconds // 60} min"
              if len(df) > 1 else "—")
    m3.metric("Incidents", len(incidents))

    st.markdown("<div style='margin-top:8px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-title">Event Scatter</div>', unsafe_allow_html=True)

    fig = px.scatter(
        df,
        x="timestamp_utc",
        y="event_category",
        color="event_category",
        color_discrete_map=CAT_COLORS,
        symbol="norm_status",
        hover_data=["norm_src_ip", "norm_username", "norm_host", "event_action", "norm_status"],
        template="plotly_white",
    )
    fig.update_traces(marker=dict(size=7, opacity=0.75, line=dict(width=0)))

    if show_incidents and incidents:
        inc_df = pd.DataFrame(incidents)
        inc_df["first_seen"] = pd.to_datetime(inc_df["first_seen"], utc=True, errors="coerce")
        inc_df = inc_df.dropna(subset=["first_seen"])
        if not inc_df.empty:
            fig.add_trace(go.Scatter(
                x=inc_df["first_seen"],
                y=["authentication"] * len(inc_df),
                mode="markers",
                marker=dict(symbol="diamond", size=12, color="#c0392b",
                            line=dict(color="#ffffff", width=1)),
                name="Incident",
                hovertext=inc_df["rule"] + " [" + inc_df["priority"] + "]",
                hoverinfo="text+x",
            ))

    fig.update_layout(
        **CHART_LAYOUT, height=380,
        xaxis_title="Time (UTC)", yaxis_title="",
        legend=dict(orientation="h", y=-0.18, font=dict(size=11)),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="#e0d8cc")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.markdown('<div class="section-title">Event Density (10-min buckets)</div>',
                unsafe_allow_html=True)

    df["bucket"] = df["timestamp_utc"].dt.floor("10min")
    heat = df.groupby(["bucket", "event_category"]).size().reset_index(name="count")

    fig2 = px.density_heatmap(
        heat, x="bucket", y="event_category", z="count",
        color_continuous_scale=[[0, "#faf8f5"], [0.3, "#c8dff0"], [1, "#2e6da4"]],
        template="plotly_white",
    )
    fig2.update_layout(**CHART_LAYOUT, height=220,
                       coloraxis_colorbar=dict(tickfont=dict(color="#7a6f5e")))
    st.plotly_chart(fig2, use_container_width=True)
