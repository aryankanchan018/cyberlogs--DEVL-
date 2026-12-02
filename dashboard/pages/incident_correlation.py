"""Page 4 — Incident Correlation"""
import streamlit as st
import plotly.express as px
import pandas as pd
from dashboard.state import ensure_pipeline_run

PRIORITY_COLORS = {
    "Critical": "#c0392b",
    "High":     "#d4680a",
    "Medium":   "#b8860b",
    "Low":      "#2e7d32",
}

PRIORITY_ORDER = ["Critical", "High", "Medium", "Low"]

CHART_LAYOUT = dict(
    paper_bgcolor="#faf8f5", plot_bgcolor="#faf8f5",
    margin=dict(l=0, r=0, t=10, b=0),
    font=dict(family="Inter, sans-serif", color="#7a6f5e"),
)


def _badge(priority: str) -> str:
    cls = f"badge-{priority.lower()}"
    return f'<span class="badge {cls}">{priority}</span>'


def render():
    st.markdown("# 🔗 Incident Correlation")
    st.markdown(
        '<div class="disclaimer">⚠️ Correlation identifies suspicious patterns — '
        'not confirmed attacks.</div>',
        unsafe_allow_html=True,
    )

    result = ensure_pipeline_run()
    incidents: list[dict] = result["incidents"]

    if not incidents:
        st.info("No incidents detected.")
        return

    inc_df = pd.DataFrame(incidents)

    with st.sidebar:
        st.markdown("### Filters")
        priorities  = ["All"] + PRIORITY_ORDER
        pri_filter  = st.selectbox("Priority", priorities)
        rules       = ["All"] + sorted(inc_df["rule"].unique().tolist())
        rule_filter = st.selectbox("Rule", rules)

    filtered = inc_df.copy()
    if pri_filter != "All":
        filtered = filtered[filtered["priority"] == pri_filter]
    if rule_filter != "All":
        filtered = filtered[filtered["rule"] == rule_filter]

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown('<div class="section-title">Incidents by Rule</div>', unsafe_allow_html=True)
        rule_counts = inc_df["rule"].value_counts().reset_index()
        rule_counts.columns = ["rule", "count"]
        fig = px.bar(
            rule_counts, x="count", y="rule", orientation="h",
            template="plotly_white", color="count",
            color_continuous_scale=[[0, "#7aadcf"], [1, "#2e6da4"]],
            text="count",
        )
        fig.update_traces(textposition="outside")
        fig.update_layout(**CHART_LAYOUT, height=240, yaxis_title="",
                          coloraxis_showscale=False)
        fig.update_xaxes(showgrid=False)
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Severity Distribution</div>',
                    unsafe_allow_html=True)
        sev_counts = inc_df["priority"].value_counts().reset_index()
        sev_counts.columns = ["priority", "count"]
        fig2 = px.pie(
            sev_counts, names="priority", values="count",
            color="priority", color_discrete_map=PRIORITY_COLORS,
            template="plotly_white", hole=0.5,
        )
        fig2.update_traces(textposition="outside", textinfo="percent+label",
                           marker=dict(line=dict(color="#faf8f5", width=2)))
        fig2.update_layout(**CHART_LAYOUT, height=240, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    st.markdown(
        f'<div class="section-title">Incidents '
        f'<span style="color:#2e6da4;font-weight:700">{len(filtered)}</span> shown</div>',
        unsafe_allow_html=True,
    )

    table_cols = ["incident_id", "priority", "score", "rule", "src_ip",
                  "username", "event_count", "first_seen", "status"]
    display = filtered[[c for c in table_cols if c in filtered.columns]].copy()
    display["incident_id"] = display["incident_id"].str[:8] + "..."
    display = display.sort_values("score", ascending=False)

    st.dataframe(
        display.reset_index(drop=True), use_container_width=True, height=280,
        column_config={
            "score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100),
        },
    )

    st.markdown("---")
    st.markdown('<div class="section-title">Incident Detail</div>', unsafe_allow_html=True)

    if filtered.empty:
        return

    inc_options = list(filtered.reset_index(drop=True).iterrows())
    option_labels = [
        f"{row['incident_id'][:8]}... {row['rule']} [{row['priority']}]"
        for _, row in inc_options
    ]
    sel_idx = st.selectbox(
        "Select Incident",
        range(len(option_labels)),
        format_func=lambda i: option_labels[i],
    )
    inc = filtered.reset_index(drop=True).iloc[sel_idx]
    pri = inc["priority"]
    pri_color = PRIORITY_COLORS.get(pri, "#7a6f5e")

    st.markdown(
        f'<div class="inc-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">'
        f'<span style="font-size:0.85rem;color:#7a6f5e;font-family:monospace">{inc["incident_id"][:16]}...</span>'
        f'{_badge(pri)}'
        f'</div>'
        f'<div style="font-size:0.95rem;color:#2d2d2d;margin-bottom:12px">{inc["description"]}</div>'
        f'<div style="display:flex;gap:24px;font-size:0.82rem;color:#7a6f5e">'
        f'<span>🎯 Score: <strong style="color:{pri_color}">{inc["score"]}</strong></span>'
        f'<span>📦 Events: <strong style="color:#2d2d2d">{inc["event_count"]}</strong></span>'
        f'<span>🕐 {str(inc["first_seen"])[:19]}</span>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if inc.get("src_ip"):
        st.markdown(f"**Source IP:** `{inc['src_ip']}`")
    if inc.get("username"):
        st.markdown(f"**Username(s):** `{inc['username']}`")

    breakdown = inc.get("score_breakdown", [])
    if breakdown:
        with st.expander("📊 Score Breakdown"):
            st.dataframe(pd.DataFrame(breakdown), use_container_width=True, hide_index=True)
