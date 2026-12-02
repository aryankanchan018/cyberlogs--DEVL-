"""Page 3 — Data Quality"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from dashboard.state import ensure_pipeline_run

CHART_LAYOUT = dict(
    paper_bgcolor="#0d1117", plot_bgcolor="#0d1117",
    margin=dict(l=0, r=0, t=10, b=0),
    font=dict(family="Inter, sans-serif", color="#8b949e"),
)


def render():
    st.markdown("# 🔍 Data Quality")

    result = ensure_pipeline_run()
    qs: pd.DataFrame          = result["quality_summary"]
    rejected_dict: dict       = result["rejected_dict"]

    if qs.empty:
        st.info("No quality data available.")
        return

    # ── top KPIs ──────────────────────────────────────────────────────────────
    total_records  = int(qs["total_records"].sum())
    total_clean    = int(qs["clean"].sum())
    total_rejected = int(qs["rejected"].sum())
    overall_rate   = round(total_rejected / total_records * 100, 1) if total_records else 0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Records",  f"{total_records:,}")
    k2.metric("Clean",          f"{total_clean:,}")
    k3.metric("Rejected",       f"{total_rejected:,}")
    k4.metric("Rejection Rate", f"{overall_rate}%")

    st.markdown("<div style='margin-top:12px'></div>", unsafe_allow_html=True)

    # ── charts ────────────────────────────────────────────────────────────────
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        st.markdown('<div class="section-title">Clean vs Rejected</div>', unsafe_allow_html=True)
        fig = px.bar(
            qs, x="source", y=["clean", "rejected"],
            barmode="stack", template="plotly_dark",
            color_discrete_map={"clean": "#3fb950", "rejected": "#ff7b72"},
            labels={"value": "Records", "variable": ""},
        )
        fig.update_layout(**CHART_LAYOUT, height=250,
                          legend=dict(orientation="h", y=-0.3))
        fig.update_yaxes(showgrid=True, gridcolor="#21262d")
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Rejection Rate %</div>', unsafe_allow_html=True)
        fig2 = px.bar(
            qs, x="source", y="rejection_rate",
            template="plotly_dark", color="rejection_rate",
            color_continuous_scale=[[0, "#3fb950"], [0.5, "#e3b341"], [1, "#ff7b72"]],
            labels={"rejection_rate": "%"},
            text="rejection_rate",
        )
        fig2.update_traces(texttemplate="%{text}%", textposition="outside")
        fig2.update_layout(**CHART_LAYOUT, height=250, coloraxis_showscale=False)
        fig2.update_yaxes(showgrid=True, gridcolor="#21262d")
        st.plotly_chart(fig2, use_container_width=True)

    with col_c:
        st.markdown('<div class="section-title">Overall Health</div>', unsafe_allow_html=True)
        gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=round(total_clean / total_records * 100, 1) if total_records else 0,
            number={"suffix": "%", "font": {"color": "#3fb950", "size": 28}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#8b949e"},
                "bar":  {"color": "#3fb950"},
                "bgcolor": "#161b22",
                "steps": [
                    {"range": [0,  60], "color": "rgba(255,123,114,0.15)"},
                    {"range": [60, 80], "color": "rgba(227,179,65,0.15)"},
                    {"range": [80,100], "color": "rgba(63,185,80,0.15)"},
                ],
                "threshold": {"line": {"color": "#58a6ff", "width": 2}, "value": 80},
            },
            title={"text": "Clean Records", "font": {"color": "#8b949e", "size": 12}},
        ))
        gauge.update_layout(**CHART_LAYOUT, height=250)
        st.plotly_chart(gauge, use_container_width=True)

    # ── per-source summary table ───────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-title">Per-Source Summary</div>', unsafe_allow_html=True)
    st.dataframe(
        qs,
        use_container_width=True,
        hide_index=True,
        column_config={
            "rejection_rate": st.column_config.ProgressColumn(
                "Rejection Rate %", min_value=0, max_value=100
            ),
        },
    )

    # ── rejected records drill-down ───────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-title">Rejected Records Drill-Down</div>',
                unsafe_allow_html=True)

    source_sel = st.selectbox("Select Source", list(rejected_dict.keys()))
    rej_df = rejected_dict.get(source_sel, pd.DataFrame())

    if rej_df.empty:
        st.success(f"✅ No rejected records for **{source_sel}**.")
    else:
        reason_counts = (
            rej_df["rejection_reason"]
            .str.split(",").explode()
            .value_counts().reset_index()
        )
        reason_counts.columns = ["Rejection Reason", "Count"]

        rc1, rc2 = st.columns([1, 2])
        with rc1:
            st.dataframe(reason_counts, use_container_width=True, hide_index=True)
        with rc2:
            fig3 = px.pie(
                reason_counts, names="Rejection Reason", values="Count",
                template="plotly_dark", hole=0.4,
                color_discrete_sequence=["#ff7b72", "#ffa657", "#e3b341", "#8b949e"],
            )
            fig3.update_layout(**CHART_LAYOUT, height=220, showlegend=True,
                               legend=dict(orientation="h", y=-0.3))
            st.plotly_chart(fig3, use_container_width=True)

        with st.expander(f"📄 Show {len(rej_df)} raw rejected rows"):
            st.dataframe(rej_df.reset_index(drop=True), use_container_width=True, height=280)
