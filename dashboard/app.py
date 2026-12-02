"""
dashboard/app.py
================
Main Streamlit entry point.
Run with:  streamlit run dashboard/app.py
"""

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st

st.set_page_config(
    page_title="CyberLog — Incident Triage",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

  html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

  /* Background */
  .stApp { background-color: #faf8f5; color: #2d2d2d; }

  /* Sidebar */
  section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #f5f0e8 0%, #ede8df 100%);
    border-right: 1px solid #d9d0c0;
  }
  section[data-testid="stSidebar"] * { color: #2d2d2d !important; }
  section[data-testid="stSidebar"] .stRadio label {
    padding: 6px 10px;
    border-radius: 6px;
    transition: background 0.15s;
  }
  section[data-testid="stSidebar"] .stRadio label:hover { background: #e0d8cc; }

  /* Logo area */
  .sidebar-logo {
    display: flex; align-items: center; gap: 10px;
    padding: 4px 0 12px 0;
  }
  .sidebar-logo-icon { font-size: 2rem; }
  .sidebar-logo-text { font-size: 1.2rem; font-weight: 700; color: #1a1a1a !important; }
  .sidebar-logo-sub  { font-size: 0.72rem; color: #7a6f5e !important; letter-spacing: 0.05em; text-transform: uppercase; }

  /* Nav badge */
  .nav-badge {
    display: inline-block; background: #ff7b72;
    color: #fff !important; font-size: 0.65rem; font-weight: 700;
    border-radius: 10px; padding: 1px 6px; margin-left: 6px;
    vertical-align: middle;
  }

  /* KPI cards */
  .kpi-card {
    background: linear-gradient(135deg, #ffffff 0%, #fdf9f4 100%);
    border: 1px solid #e0d8cc;
    border-radius: 10px;
    padding: 18px 16px 14px;
    text-align: center;
    transition: border-color 0.2s, transform 0.15s;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
  }
  .kpi-card:hover { border-color: #c8a96e; transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
  .kpi-value { font-size: 2.1rem; font-weight: 700; line-height: 1.1; }
  .kpi-label { font-size: 0.72rem; color: #7a6f5e; margin-top: 5px; letter-spacing: 0.04em; text-transform: uppercase; }
  .kpi-blue     { color: #2e6da4; }
  .kpi-purple   { color: #7c4daa; }
  .kpi-red      { color: #c0392b; }
  .kpi-orange   { color: #d4680a; }
  .kpi-gray     { color: #7a6f5e; }

  /* Priority badges */
  .badge {
    display: inline-block; border-radius: 4px;
    padding: 2px 8px; font-size: 0.75rem; font-weight: 600;
  }
  .badge-critical { background: rgba(192,57,43,0.1);  color: #c0392b; border: 1px solid rgba(192,57,43,0.25); }
  .badge-high     { background: rgba(212,104,10,0.1);  color: #d4680a; border: 1px solid rgba(212,104,10,0.25); }
  .badge-medium   { background: rgba(184,134,11,0.1);  color: #b8860b; border: 1px solid rgba(184,134,11,0.25); }
  .badge-low      { background: rgba(46,125,50,0.1);   color: #2e7d32; border: 1px solid rgba(46,125,50,0.25); }

  /* Priority text */
  .p-critical { color: #c0392b; font-weight: 700; }
  .p-high     { color: #d4680a; font-weight: 700; }
  .p-medium   { color: #b8860b; font-weight: 600; }
  .p-low      { color: #2e7d32; font-weight: 600; }

  /* Section titles */
  h1, h2, h3 { color: #1a1a1a !important; }
  .section-title {
    font-size: 0.8rem; font-weight: 600; letter-spacing: 0.08em;
    text-transform: uppercase; color: #7a6f5e;
    border-bottom: 1px solid #e0d8cc;
    padding-bottom: 8px; margin-bottom: 14px; margin-top: 4px;
  }

  /* Disclaimer */
  .disclaimer {
    background: rgba(200,169,110,0.12);
    border-left: 3px solid #c8a96e;
    padding: 8px 14px; border-radius: 0 6px 6px 0;
    font-size: 0.82rem; color: #7a6f5e; margin-bottom: 16px;
  }

  /* Incident card */
  .inc-card {
    background: #ffffff; border: 1px solid #e0d8cc;
    border-radius: 10px; padding: 16px 20px; margin-bottom: 12px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.05);
  }
  .inc-card:hover { border-color: #c8a96e; box-shadow: 0 4px 12px rgba(0,0,0,0.08); }

  /* Tables */
  .stDataFrame { background: #ffffff !important; }
  div[data-testid="stMetricValue"] { color: #2e6da4; font-weight: 700; }
  div[data-testid="stMetricLabel"] { color: #7a6f5e !important; font-size: 0.75rem !important; }

  /* Buttons */
  .stButton > button {
    background: #ffffff; border: 1px solid #d9d0c0;
    color: #2d2d2d; border-radius: 6px; font-weight: 500;
    transition: all 0.15s;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  }
  .stButton > button:hover {
    background: #fdf9f4; border-color: #c8a96e; color: #8a6a2a;
  }

  /* Divider */
  hr { border-color: #e0d8cc !important; margin: 16px 0 !important; }

  /* Scrollbar */
  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: #faf8f5; }
  ::-webkit-scrollbar-thumb { background: #d9d0c0; border-radius: 3px; }
  ::-webkit-scrollbar-thumb:hover { background: #c8a96e; }
</style>
""", unsafe_allow_html=True)

from dashboard.pages import (
    overview, log_explorer, data_quality,
    incident_correlation, event_timeline,
    correlation_rules, analyst_review
)

PAGES = {
    "🏠  Overview":            overview,
    "📋  Log Explorer":        log_explorer,
    "🔍  Data Quality":        data_quality,
    "🔗  Incident Correlation": incident_correlation,
    "📅  Event Timeline":      event_timeline,
    "⚙️  Correlation Rules":   correlation_rules,
    "👤  Analyst Review":      analyst_review,
}

with st.sidebar:
    st.markdown(
        '<div class="sidebar-logo">'
        '<span class="sidebar-logo-icon">🛡️</span>'
        '<div><div class="sidebar-logo-text">CyberLog</div>'
        '<div class="sidebar-logo-sub">Incident Triage Platform</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown("---")

    # Show critical badge count next to nav if pipeline already ran
    from dashboard.state import get_result
    _res = get_result()
    _critical = sum(1 for i in _res["incidents"] if i.get("priority") == "Critical") if _res else 0

    _page_labels = list(PAGES.keys())
    selection = st.radio("Navigation", _page_labels, label_visibility="collapsed")

    if _critical:
        st.markdown(
            f'<div style="margin-top:-8px;padding-left:4px;font-size:0.75rem;color:#8b949e">'
            f'<span class="nav-badge">{_critical} critical</span> active</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown(
        "<div style='font-size:0.72rem;color:#7a6f5e;line-height:1.6'>"
        "⚠️ Alerts are investigation leads,<br>not proof of attacks.</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div style='font-size:0.68rem;color:#b0a898;margin-top:16px'>v1.0 · CyberLog</div>",
        unsafe_allow_html=True,
    )

PAGES[selection].render()
