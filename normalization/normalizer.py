"""
normalization/normalizer.py
===========================
Module 2 — Data Normalization

Takes raw DataFrames from the ingestion module and produces a
unified, clean schema.  Original values are always preserved.

Normalization steps:
1. Parse and convert timestamps to UTC ISO-8601.
2. Lowercase and strip IP addresses, usernames, hostnames.
3. Map source-specific column names to a common schema.
4. Add a normalized_at timestamp.
"""

import uuid
import pandas as pd
from datetime import timezone
from dateutil import parser as dateutil_parser


# ── timestamp helpers ─────────────────────────────────────────────────────────

def _parse_ts(value: str) -> pd.Timestamp | None:
    """Try to parse a timestamp string; return None if it fails."""
    if not value or not isinstance(value, str):
        return None
    try:
        dt = dateutil_parser.parse(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return pd.Timestamp(dt).tz_convert("UTC")
    except Exception:
        return None


def _normalize_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["timestamp_orig"] = df["timestamp"]
    df["timestamp_utc"]  = df["timestamp"].apply(_parse_ts)
    return df


# ── field normalizers ─────────────────────────────────────────────────────────

def _clean_str(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower()


# ── per-source schema mapping ─────────────────────────────────────────────────

def _normalize_auth(df: pd.DataFrame) -> pd.DataFrame:
    df = _normalize_timestamps(df)
    df["norm_src_ip"]   = _clean_str(df.get("src_ip",   pd.Series([""] * len(df))))
    df["norm_username"] = _clean_str(df.get("username", pd.Series([""] * len(df))))
    df["norm_host"]     = _clean_str(df.get("host",     pd.Series([""] * len(df))))
    df["norm_status"]   = _clean_str(df.get("status",   pd.Series([""] * len(df))))
    df["event_category"] = "authentication"
    df["event_action"]   = _clean_str(df.get("event_type", pd.Series([""] * len(df))))
    return df


def _normalize_firewall(df: pd.DataFrame) -> pd.DataFrame:
    df = _normalize_timestamps(df)
    df["norm_src_ip"] = _clean_str(df.get("src_ip", pd.Series([""] * len(df))))
    df["norm_dst_ip"] = _clean_str(df.get("dst_ip", pd.Series([""] * len(df))))
    df["norm_host"]   = _clean_str(df.get("host",   pd.Series([""] * len(df))))
    df["norm_action"] = _clean_str(df.get("action", pd.Series([""] * len(df))))
    df["event_category"] = "firewall"
    df["event_action"]   = df["norm_action"]
    df["norm_username"]  = ""
    df["norm_status"]    = df["norm_action"]
    return df


def _normalize_application(df: pd.DataFrame) -> pd.DataFrame:
    df = _normalize_timestamps(df)
    df["norm_host"]    = _clean_str(df.get("host",  pd.Series([""] * len(df))))
    df["norm_level"]   = _clean_str(df.get("level", pd.Series([""] * len(df))))
    df["norm_message"] = df.get("message", pd.Series([""] * len(df))).astype(str).str.strip()
    df["event_category"] = "application"
    df["event_action"]   = df["norm_level"]
    df["norm_src_ip"]    = ""
    df["norm_username"]  = ""
    df["norm_status"]    = df["norm_level"]
    return df


# ── public API ────────────────────────────────────────────────────────────────

NORMALIZERS = {
    "authentication": _normalize_auth,
    "firewall":        _normalize_firewall,
    "application":     _normalize_application,
}


def normalize(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """
    Normalize a raw DataFrame for the given source.

    Parameters
    ----------
    df     : raw DataFrame from ingestion
    source : one of 'authentication', 'firewall', 'application'

    Returns
    -------
    DataFrame with unified normalized columns added.
    """
    if source not in NORMALIZERS:
        raise ValueError(f"Unknown source '{source}'. "
                         f"Expected one of {list(NORMALIZERS)}")
    normalized = NORMALIZERS[source](df)
    normalized["normalized_at"] = pd.Timestamp.utcnow().isoformat()
    return normalized


def normalize_all(raw_dict: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Normalize every source in a dict returned by ingestion.load_all_from_dir."""
    return {src: normalize(df, src) for src, df in raw_dict.items()}
