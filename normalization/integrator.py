"""
normalization/integrator.py
===========================
Module 4 — Data Integration

Merges clean DataFrames from all three sources into one unified
events DataFrame, sorted chronologically.

Each event gets a unique event_id and retains its source reference.
"""

import uuid
import pandas as pd


# Columns we keep in the unified view
UNIFIED_COLS = [
    "event_id",
    "timestamp_utc",
    "event_category",
    "event_action",
    "norm_src_ip",
    "norm_username",
    "norm_host",
    "norm_status",
    "source_file",
    "raw_id",
    "normalized_at",
]


def integrate(clean_dict: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Merge all clean source DataFrames into one unified events table.

    Parameters
    ----------
    clean_dict : dict of source_name → clean DataFrame

    Returns
    -------
    Unified DataFrame sorted by timestamp_utc ascending.
    """
    frames = []
    for source, df in clean_dict.items():
        if df.empty:
            continue
        # Keep only columns that exist
        cols = [c for c in UNIFIED_COLS if c in df.columns]
        sub = df[cols].copy()
        # Add any missing unified columns as empty strings
        for col in UNIFIED_COLS:
            if col not in sub.columns:
                sub[col] = ""
        frames.append(sub)

    if not frames:
        return pd.DataFrame(columns=UNIFIED_COLS)

    unified = pd.concat(frames, ignore_index=True)

    # Assign unique event IDs
    unified["event_id"] = [str(uuid.uuid4()) for _ in range(len(unified))]

    # Sort chronologically; rows with null timestamps go to the end
    unified = unified.sort_values("timestamp_utc", na_position="last").reset_index(drop=True)

    return unified
