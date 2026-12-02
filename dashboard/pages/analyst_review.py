"""Page 7 — Analyst Review"""
import streamlit as st
import pandas as pd
from dashboard.state import ensure_pipeline_run

STATUSES = ["new", "investigating", "confirmed", "false_positive", "resolved"]

STATUS_COLORS = {
    "new":           "#58a6ff",
    "investigating": "#e3b341",
    "confirmed":     "#ff7b72",
    "false_positive":"#8b949e",
    "resolved":      "#3fb950",
}

STATUS_ICONS = {
    "new":           "🆕",
    "investigating": "🔍",
    "confirmed":     "🚨",
    "false_positive":"✖️",
    "resolved":      "✅",
}

PRIORITY_COLORS = {
    "Critical": "#ff7b72",
    "High":     "#ffa657",
    "Medium":   "#e3b341",
    "Low":      "#3fb950",
}


def _status_badge(status: str) -> str:
    color = STATUS_COLORS.get(status, "#8b949e")
    icon  = STATUS_ICONS.get(status, "")
    return (
        f'<span style="background:rgba(0,0,0,0.3);border:1px solid {color};'
        f'color:{color};border-radius:4px;padding:2px 8px;font-size:0.75rem;font-weight:600">'
        f'{icon} {status.replace("_"," ").title()}</span>'
    )


def render():
    st.markdown("# 👤 Analyst Review")
    st.markdown(
        '<div class="disclaimer">ℹ️ Status changes are session-only and reset on pipeline re-run.</div>',
        unsafe_allow_html=True,
    )

    result = ensure_pipeline_run()
    incidents: list[dict] = result["incidents"]

    if not incidents:
        st.info("No incidents to review.")
        return

    if "analyst_incidents" not in st.session_state:
        st.session_state["analyst_incidents"] = [dict(i) for i in incidents]

    inc_list: list[dict] = st.session_state["analyst_incidents"]

    # ── progress summary ──────────────────────────────────────────────────────
    status_counts = pd.Series([i["status"] for i in inc_list]).value_counts()
    resolved  = status_counts.get("resolved", 0) + status_counts.get("false_positive", 0)
    remaining = len(inc_list) - resolved
    pct = int(resolved / len(inc_list) * 100) if inc_list else 0

    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Total",       len(inc_list))
    p2.metric("Remaining",   remaining)
    p3.metric("Resolved",    resolved)
    p4.metric("Progress",    f"{pct}%")

    st.markdown(
        f'<div style="background:#21262d;border-radius:4px;height:6px;margin:8px 0 16px">'
        f'<div style="background:#3fb950;width:{pct}%;height:6px;border-radius:4px;'
        f'transition:width 0.3s"></div></div>',
        unsafe_allow_html=True,
    )

    # ── sidebar: incident list ────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### Incidents")
        for idx, inc in enumerate(inc_list):
            pri_color = PRIORITY_COLORS.get(inc["priority"], "#8b949e")
            st.markdown(
                f'<div style="padding:6px 8px;border-radius:6px;margin-bottom:4px;'
                f'border-left:3px solid {pri_color};background:#161b22;cursor:pointer">'
                f'<div style="font-size:0.78rem;color:#e6edf3;font-weight:600">'
                f'{inc["incident_id"][:8]}…</div>'
                f'<div style="font-size:0.7rem;color:#8b949e">{inc["rule"].replace("_"," ")}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("---")
        labels = [
            f"{i['incident_id'][:8]}... [{i['priority']}] {i['rule'].replace('_',' ')}"
            for i in inc_list
        ]
        sel_idx = st.selectbox(
            "Jump to",
            range(len(labels)),
            format_func=lambda i: labels[i],
        )

    inc = inc_list[sel_idx]
    pri_color = PRIORITY_COLORS.get(inc["priority"], "#8b949e")

    # ── incident card ─────────────────────────────────────────────────────────
    st.markdown(
        f'<div class="inc-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:12px">'
        f'<div>'
        f'<div style="font-size:0.72rem;color:#8b949e;font-family:monospace;margin-bottom:4px">'
        f'{inc["incident_id"]}</div>'
        f'<div style="font-size:1rem;color:#e6edf3;font-weight:600">'
        f'{inc["rule"].replace("_"," ").title()}</div>'
        f'</div>'
        f'<div style="text-align:right">'
        f'<div style="font-size:1.8rem;font-weight:700;color:{pri_color}">{inc["score"]}</div>'
        f'<div style="font-size:0.7rem;color:#8b949e">RISK SCORE</div>'
        f'</div>'
        f'</div>'
        f'<div style="font-size:0.88rem;color:#c9d1d9;margin-bottom:14px">{inc["description"]}</div>'
        f'<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:0.8rem;color:#8b949e">'
        + (f'<span>🌐 <code style="color:#58a6ff">{inc["src_ip"]}</code></span>' if inc.get("src_ip") else "")
        + (f'<span>👤 <code style="color:#58a6ff">{inc["username"]}</code></span>' if inc.get("username") else "")
        + f'<span>📦 {inc["event_count"]} events</span>'
        + f'<span>🕐 {str(inc["first_seen"])[:19]}</span>'
        + f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── metrics row ───────────────────────────────────────────────────────────
    col_a, col_b, col_c = st.columns(3)
    col_a.markdown(
        f'<div style="text-align:center;padding:8px">'
        f'<div style="font-size:1.1rem;font-weight:700;color:{pri_color}">{inc["priority"]}</div>'
        f'<div style="font-size:0.7rem;color:#8b949e;text-transform:uppercase">Priority</div>'
        f'</div>', unsafe_allow_html=True,
    )
    col_b.markdown(
        f'<div style="text-align:center;padding:8px">'
        + _status_badge(inc["status"])
        + f'<div style="font-size:0.7rem;color:#8b949e;text-transform:uppercase;margin-top:4px">Status</div>'
        f'</div>', unsafe_allow_html=True,
    )
    col_c.markdown(
        f'<div style="text-align:center;padding:8px">'
        f'<div style="font-size:1.1rem;font-weight:700;color:#c9d1d9">{inc["event_count"]}</div>'
        f'<div style="font-size:0.7rem;color:#8b949e;text-transform:uppercase">Events</div>'
        f'</div>', unsafe_allow_html=True,
    )

    # ── score breakdown ───────────────────────────────────────────────────────
    bd = inc.get("score_breakdown", [])
    if bd:
        with st.expander("📊 Score Breakdown"):
            st.dataframe(pd.DataFrame(bd), use_container_width=True, hide_index=True)

    # ── update form ───────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-title">Update Incident</div>', unsafe_allow_html=True)

    col_s, col_n = st.columns([1, 2])
    with col_s:
        new_status = st.selectbox(
            "Status",
            STATUSES,
            index=STATUSES.index(inc["status"]) if inc["status"] in STATUSES else 0,
            format_func=lambda s: f"{STATUS_ICONS.get(s,'')} {s.replace('_',' ').title()}",
        )
    with col_n:
        new_notes = st.text_area(
            "Analyst Notes",
            value=inc.get("analyst_notes", ""),
            height=100,
            placeholder="Add investigation notes, IOCs, or findings…",
        )

    if st.button("💾 Save Changes", use_container_width=True, type="primary"):
        inc_list[sel_idx]["status"]        = new_status
        inc_list[sel_idx]["analyst_notes"] = new_notes
        st.success(f"✅ Incident updated → {STATUS_ICONS.get(new_status,'')} {new_status.replace('_',' ').title()}")
        st.rerun()

    # ── all incidents table ───────────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-title">All Incidents</div>', unsafe_allow_html=True)

    summary_df = pd.DataFrame(inc_list)[
        ["incident_id", "priority", "score", "rule", "status", "analyst_notes"]
    ].copy()
    summary_df["incident_id"] = summary_df["incident_id"].str[:8] + "…"
    summary_df = summary_df.sort_values("score", ascending=False)

    st.dataframe(
        summary_df,
        use_container_width=True,
        height=260,
        column_config={
            "score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100),
        },
    )
