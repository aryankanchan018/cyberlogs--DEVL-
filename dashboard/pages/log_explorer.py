"""Page 2 — Log Explorer"""
import streamlit as st
import pandas as pd
from dashboard.state import ensure_pipeline_run

STATUS_ICONS = {
    "success": "✅", "failure": "❌", "block": "🚫",
    "allow": "✔️", "error": "🔴", "critical": "🔴",
    "warning": "🟡", "info": "🔵",
}

COL_RENAME = {
    "timestamp_utc":  "Timestamp (UTC)",
    "event_category": "Category",
    "event_action":   "Action",
    "norm_src_ip":    "Source IP",
    "norm_username":  "Username",
    "norm_host":      "Host",
    "norm_status":    "Status",
    "source_file":    "Source",
}


def render():
    st.markdown("# 📋 Log Explorer")

    result = ensure_pipeline_run()
    df: pd.DataFrame = result["unified_df"].copy()

    if df.empty:
        st.info("No events available.")
        return

    total = len(df)

    # ── sidebar filters ───────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### Filters")

        categories = ["All"] + sorted(df["event_category"].dropna().unique().tolist())
        cat = st.selectbox("Category", categories)

        statuses = ["All"] + sorted(df["norm_status"].dropna().unique().tolist())
        status = st.selectbox("Status", statuses)

        ip_filter   = st.text_input("Source IP contains", "")
        user_filter = st.text_input("Username contains", "")

        st.markdown("---")
        if st.button("🔄 Reset Filters", use_container_width=True):
            st.rerun()

    # ── apply filters ─────────────────────────────────────────────────────────
    if cat != "All":
        df = df[df["event_category"] == cat]
    if status != "All":
        df = df[df["norm_status"] == status]
    if ip_filter:
        df = df[df["norm_src_ip"].str.contains(ip_filter, case=False, na=False)]
    if user_filter:
        df = df[df["norm_username"].str.contains(user_filter, case=False, na=False)]

    # ── stats bar ─────────────────────────────────────────────────────────────
    m1, m2, m3 = st.columns(3)
    m1.metric("Showing", f"{len(df):,}")
    m2.metric("Total Events", f"{total:,}")
    m3.metric("Filtered Out", f"{total - len(df):,}")

    st.markdown("<div style='margin-top:8px'></div>", unsafe_allow_html=True)

    # ── table ─────────────────────────────────────────────────────────────────
    display_cols = [
        "timestamp_utc", "event_category", "event_action",
        "norm_src_ip", "norm_username", "norm_host", "norm_status", "source_file",
    ]
    cols = [c for c in display_cols if c in df.columns]
    out = df[cols].rename(columns=COL_RENAME).reset_index(drop=True)

    st.dataframe(
        out,
        use_container_width=True,
        height=480,
        column_config={
            "Timestamp (UTC)": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm:ss"),
            "Category": st.column_config.TextColumn(),
        },
    )

    # ── export ────────────────────────────────────────────────────────────────
    st.download_button(
        label="⬇️ Export CSV",
        data=out.to_csv(index=False).encode(),
        file_name="cyberlog_events.csv",
        mime="text/csv",
        use_container_width=True,
    )
