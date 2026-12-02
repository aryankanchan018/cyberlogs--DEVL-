"""Page 6 — Correlation Rules"""
import streamlit as st
import plotly.express as px
import pandas as pd
from dashboard.state import ensure_pipeline_run
from config import (
    CORRELATION_WINDOW_MINUTES,
    FAILED_LOGIN_THRESHOLD,
    MULTI_ACCOUNT_THRESHOLD,
    SCORE_WEIGHTS,
    RISK_THRESHOLDS,
)

RULE_DESCRIPTIONS = {
    "repeated_failed_logins":       ">= N failed logins from same IP+user within window",
    "success_after_failure_burst":  "Successful login after >= N failures from same IP+user",
    "multi_account_from_single_ip": "Single IP targets >= N distinct accounts within window",
    "firewall_block_with_auth":     "Firewall blocks + auth failures from same IP",
    "application_error_with_auth":  "App ERROR/CRITICAL events + auth events on same host",
}

RULE_ICONS = {
    "repeated_failed_logins":       "🔁",
    "success_after_failure_burst":  "⚡",
    "multi_account_from_single_ip": "👥",
    "firewall_block_with_auth":     "🔥",
    "application_error_with_auth":  "💥",
}

CHART_LAYOUT = dict(
    paper_bgcolor="#faf8f5", plot_bgcolor="#faf8f5",
    margin=dict(l=0, r=0, t=10, b=0),
    font=dict(family="Inter, sans-serif", color="#7a6f5e"),
)


def render():
    st.markdown("# ⚙️ Correlation Rules")

    result = ensure_pipeline_run()
    incidents: list[dict] = result["incidents"]

    st.markdown('<div class="section-title">Active Configuration</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("⏱️ Correlation Window",    f"{CORRELATION_WINDOW_MINUTES} min")
    c2.metric("🔑 Failed Login Threshold", FAILED_LOGIN_THRESHOLD)
    c3.metric("👥 Multi-Account Threshold", MULTI_ACCOUNT_THRESHOLD)

    st.markdown("---")
    st.markdown('<div class="section-title">Rule Definitions & Base Scores</div>',
                unsafe_allow_html=True)

    max_score = max(SCORE_WEIGHTS.values())
    for rule, base in SCORE_WEIGHTS.items():
        pct = int(base / max_score * 100)
        icon = RULE_ICONS.get(rule, "📌")
        desc = RULE_DESCRIPTIONS.get(rule, "")
        st.markdown(
            f'<div class="inc-card" style="margin-bottom:8px">'
            f'<div style="display:flex;justify-content:space-between;align-items:center">'
            f'<span style="font-size:0.9rem;color:#1a1a1a;font-weight:600">{icon} {rule.replace("_"," ").title()}</span>'
            f'<span style="color:#2e6da4;font-weight:700;font-size:1rem">{base} pts</span>'
            f'</div>'
            f'<div style="font-size:0.78rem;color:#7a6f5e;margin:6px 0 8px">{desc}</div>'
            f'<div style="background:#e0d8cc;border-radius:4px;height:4px">'
            f'<div style="background:#2e6da4;width:{pct}%;height:4px;border-radius:4px"></div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown('<div class="section-title">Risk Thresholds</div>', unsafe_allow_html=True)

    thresh_colors = {
        "critical": "#c0392b", "high": "#d4680a",
        "medium":   "#b8860b", "low":  "#2e7d32",
    }
    cols = st.columns(4)
    for col, (level, min_score) in zip(cols, RISK_THRESHOLDS.items()):
        color = thresh_colors.get(level, "#7a6f5e")
        col.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-value" style="color:{color};font-size:1.6rem">{min_score}+</div>'
            f'<div class="kpi-label">{level.upper()}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    if incidents:
        st.markdown("---")
        st.markdown('<div class="section-title">Rule Hit Statistics</div>',
                    unsafe_allow_html=True)

        hit_df = pd.DataFrame(incidents)["rule"].value_counts().reset_index()
        hit_df.columns = ["rule", "count"]
        hit_df["icon"]  = hit_df["rule"].map(RULE_ICONS).fillna("📌")
        hit_df["label"] = hit_df["icon"] + " " + hit_df["rule"].str.replace("_", " ").str.title()

        fig = px.bar(
            hit_df, x="label", y="count",
            template="plotly_white", color="count",
            color_continuous_scale=[[0, "#7aadcf"], [1, "#2e6da4"]],
            text="count",
        )
        fig.update_traces(textposition="outside", marker_line_width=0)
        fig.update_layout(**CHART_LAYOUT, height=280, coloraxis_showscale=False,
                          xaxis_tickangle=-15)
        fig.update_yaxes(showgrid=True, gridcolor="#e0d8cc")
        st.plotly_chart(fig, use_container_width=True)
