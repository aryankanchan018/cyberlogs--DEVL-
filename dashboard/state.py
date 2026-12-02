"""
dashboard/state.py
==================
Shared session-state helpers.
Runs the pipeline once and caches results in st.session_state
so every page can access the same data without re-running.
"""

import streamlit as st
from pipeline import run_pipeline


def ensure_pipeline_run(force: bool = False) -> dict:
    """
    Run the pipeline if not already cached, or if force=True.
    Returns the result dict.
    """
    if force or "pipeline_result" not in st.session_state:
        with st.spinner("Running pipeline..."):
            result = run_pipeline(regenerate=True, clear_db=False)
        st.session_state["pipeline_result"] = result
    return st.session_state["pipeline_result"]


def get_result() -> dict | None:
    return st.session_state.get("pipeline_result")
