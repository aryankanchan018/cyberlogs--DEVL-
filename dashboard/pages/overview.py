"""Page 1 — Overview Dashboard"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from dashboard.state import ensure_pipeline_run
from database.store import get_backend_status

PRIORITY_COLORS = {
    "Critical": "#ff7b72",
    "High":     "#ffa657",
    "Medium":   "#e3b341",
    "Low":      "#3fb950",
}

CHART_LAYOUT = dict(
    paper_bgcolor="#0d1117", plot_bgcolor="#0d1117",
    margin=dict(l=0, r=0, t=10, b=0),
    font=dict(family="Inter, sans-serif", color="#8b949e"),
)


def _kpi(col, value, label, color_cls, icon):
    col.markdown(
        f'<div class="kpi-card">'
        f'<div style="font-size:1.4rem;margin-bottom:4px">{icon}</div>'
        f'<div class="kpi-value {color_cls}">{value:,}</div>'
        f'<div class="kpi-label">{label}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render():
    st.markdown("# 🏠 Overview")
    st.markdown(
        '<div class="disclaimer">⚠️ Alerts are investigation leads only — '
        'they do not confirm malicious activity.</div>',
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown("### Controls")
        if st.button("🔄 Re-run Pipeline", use_container_width=True):
            ensure_pipeline_run(force=True)
            st.rerun()

    result = ensure_pipeline_run()
    unified_df = result["unified_df"]
    incidents  = result["incidents"]
    qs         = result["quality_summary"]
    backend    = get_backend_status()

    # ── KPI row ───────────────────────────────────────────────────────────────
    total_events    = len(unified_df)
    total_incidents = len(incidents)
    critical_count  = sum(1 for i in incidents if i.get("priority") == "Critical")
    high_count      = sum(1 for i in incidents if i.get("priority") == "High")
    total_rejected  = int(qs["rejected"].sum()) if not qs.empty else 0

    c1, c2, c3, c4, c5 = st.columns(5)
    _kpi(c1, total_events,    "Total Events",      "kpi-blue",   "📊")
    _kpi(c2, total_incidents, "Incidents",         "kpi-purple", "🔗")
    _kpi(c3, critical_count,  "Critical",          "kpi-red",    "🔴")
    _kpi(c4, high_count,      "High",              "kpi-orange", "🟠")
    _kpi(c5, total_rejected,  "Rejected Records",  "kpi-gray",   "⚠️")

    st.markdown("<div style='margin-top:20px'></div>", unsafe_allow_html=True)

    # ── charts row ────────────────────────────────────────────────────────────
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        st.markdown('<div class="section-title">Events Over Time</div>', unsafe_allow_html=True)
        if not unified_df.empty and "timestamp_utc" in unified_df.columns:
            ts_df = unified_df.dropna(subset=["timestamp_utc"]).copy()
            ts_df["bucket"] = ts_df["timestamp_utc"].dt.floor("10min")
            counts = ts_df.groupby(["bucket", "event_category"]).size().reset_index(name="count")
            fig = px.area(
                counts, x="bucket", y="count", color="event_category",
                color_discrete_map={
                    "authentication": "#58a6ff",
                    "firewall":       "#3fb950",
                    "application":    "#e3b341",
                },
                template="plotly_dark",
            )
            fig.update_layout(**CHART_LAYOUT, height=230,
                              legend=dict(orientation="h", y=-0.35, font=dict(size=11)))
            fig.update_xaxes(showgrid=False)
            fig.update_yaxes(showgrid=True, gridcolor="#21262d")
            st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Event Categories</div>', unsafe_allow_html=True)
        if not unified_df.empty:
            cat_counts = unified_df["event_category"].value_counts().reset_index()
            cat_counts.columns = ["category", "count"]
            fig2 = px.pie(
                cat_counts, names="category", values="count",
                color_discrete_sequence=["#58a6ff", "#3fb950", "#e3b341"],
                template="plotly_dark", hole=0.55,
            )
            fig2.update_traces(textposition="outside", textinfo="percent+label",
                               marker=dict(line=dict(color="#0d1117", width=2)))
            fig2.update_layout(**CHART_LAYOUT, height=230,
                               legend=dict(orientation="h", y=-0.2, font=dict(size=11)),
                               showlegend=False)
            st.plotly_chart(fig2, use_container_width=True)

    with col_c:
        st.markdown('<div class="section-title">Incident Severity</div>', unsafe_allow_html=True)
        if incidents:
            sev_df = pd.DataFrame(incidents)["priority"].value_counts().reset_index()
            sev_df.columns = ["priority", "count"]
            fig3 = px.bar(
                sev_df, x="priority", y="count",
                color="priority", color_discrete_map=PRIORITY_COLORS,
                template="plotly_dark", text="count",
            )
            fig3.update_traces(textposition="outside", marker_line_width=0)
            fig3.update_layout(**CHART_LAYOUT, height=230, showlegend=False)
            fig3.update_yaxes(showgrid=True, gridcolor="#21262d")
            st.plotly_chart(fig3, use_container_width=True)

    # ── incidents table ───────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-title">Recent Incidents</div>', unsafe_allow_html=True)
    if incidents:
        inc_df = pd.DataFrame(incidents)[
            ["incident_id", "priority", "score", "rule", "src_ip",
             "username", "event_count", "first_seen", "status"]
        ].copy()
        inc_df["incident_id"] = inc_df["incident_id"].str[:8] + "…"
        inc_df = inc_df.sort_values("score", ascending=False)
        st.dataframe(
            inc_df,
            use_container_width=True,
            height=300,
            column_config={
                "score":    st.column_config.ProgressColumn("Score", min_value=0, max_value=100),
                "priority": st.column_config.TextColumn("Priority"),
            },
        )
    else:
        st.info("No incidents detected.")

    # ── backend status ────────────────────────────────────────────────────────
    st.markdown("---")
    be_icon = "✅" if backend["connected"] else "⚠️"
    st.caption(
        f"🗄️ Backend: **{backend['backend']}** &nbsp;|&nbsp; "
        f"{be_icon} {'Connected' if backend['connected'] else 'CSV fallback'}"
    )
