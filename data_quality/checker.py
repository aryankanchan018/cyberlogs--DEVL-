"""
data_quality/checker.py
=======================
Module 3 — Data Quality

Checks normalized DataFrames for four types of problems:
1. Exact duplicates        – identical rows (ignoring raw_id)
2. Missing mandatory fields – required columns are empty
3. Invalid timestamps      – timestamp_utc could not be parsed
4. Malformed records       – catch-all for other structural issues

Returns two DataFrames:
  - clean_df   : rows that passed all checks
  - rejected_df: rows that failed, with a 'rejection_reason' column
"""

import pandas as pd
from config import MANDATORY_FIELDS


def check_quality(df: pd.DataFrame, source: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Run all quality checks on a normalized DataFrame.

    Returns (clean_df, rejected_df).
    Rejected rows are removed from clean_df.
    """
    df = df.copy()
    df["rejection_reason"] = ""

    mandatory = MANDATORY_FIELDS.get(source, [])

    # ── 1. Invalid timestamps ─────────────────────────────────────────────────
    bad_ts_mask = df["timestamp_utc"].isna()
    df.loc[bad_ts_mask, "rejection_reason"] = _append_reason(
        df.loc[bad_ts_mask, "rejection_reason"], "invalid_timestamp"
    )

    # ── 2. Missing mandatory fields ───────────────────────────────────────────
    for field in mandatory:
        if field not in df.columns:
            df["rejection_reason"] = _append_reason(
                df["rejection_reason"], f"missing_column:{field}"
            )
        else:
            empty_mask = df[field].astype(str).str.strip() == ""
            df.loc[empty_mask, "rejection_reason"] = _append_reason(
                df.loc[empty_mask, "rejection_reason"], f"empty_field:{field}"
            )

    # ── 3. Exact duplicates ───────────────────────────────────────────────────
    # Compare on original columns (exclude our added metadata columns)
    meta_cols = {"raw_id", "source_file", "_raw_row", "timestamp_orig",
                 "timestamp_utc", "normalized_at", "rejection_reason",
                 "norm_src_ip", "norm_username", "norm_host", "norm_status",
                 "norm_dst_ip", "norm_action", "norm_level", "norm_message",
                 "event_category", "event_action"}
    compare_cols = [c for c in df.columns if c not in meta_cols]
    if compare_cols:
        dup_mask = df.duplicated(subset=compare_cols, keep="first")
        df.loc[dup_mask, "rejection_reason"] = _append_reason(
            df.loc[dup_mask, "rejection_reason"], "exact_duplicate"
        )

    # ── 4. Malformed records (extra structural checks) ────────────────────────
    if "norm_src_ip" in df.columns:
        bad_ip_mask = (
            (df["norm_src_ip"] != "") &
            (~df["norm_src_ip"].str.match(
                r"^(\d{1,3}\.){3}\d{1,3}$", na=False
            ))
        )
        df.loc[bad_ip_mask, "rejection_reason"] = _append_reason(
            df.loc[bad_ip_mask, "rejection_reason"], "malformed_ip"
        )

    # ── split ─────────────────────────────────────────────────────────────────
    rejected_mask = df["rejection_reason"] != ""
    rejected_df   = df[rejected_mask].copy()
    clean_df      = df[~rejected_mask].copy()
    clean_df      = clean_df.drop(columns=["rejection_reason"])

    return clean_df, rejected_df


def check_all(
    normalized_dict: dict[str, pd.DataFrame]
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Run quality checks on every source. Returns (clean_dict, rejected_dict)."""
    clean, rejected = {}, {}
    for source, df in normalized_dict.items():
        clean[source], rejected[source] = check_quality(df, source)
    return clean, rejected


def quality_summary(
    clean_dict: dict[str, pd.DataFrame],
    rejected_dict: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    """Return a summary DataFrame for display in the dashboard."""
    rows = []
    for source in set(list(clean_dict) + list(rejected_dict)):
        c = len(clean_dict.get(source, []))
        r = len(rejected_dict.get(source, []))
        total = c + r
        rows.append({
            "source":        source,
            "total_records": total,
            "clean":         c,
            "rejected":      r,
            "rejection_rate": round(r / total * 100, 1) if total else 0,
        })
    return pd.DataFrame(rows)


# ── internal helper ───────────────────────────────────────────────────────────

def _append_reason(series: pd.Series, reason: str) -> pd.Series:
    """Append a reason string, comma-separated, to existing reasons."""
    return series.apply(
        lambda x: f"{x},{reason}" if x else reason
    )
