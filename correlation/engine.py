"""
correlation/engine.py
=====================
Module 5 — Event Correlation

Detects suspicious patterns by grouping related events within a
configurable time window.  Each rule is a plain Python function
that returns a list of incident dicts.

Rules implemented:
  R1 – Repeated failed logins (brute-force indicator)
  R2 – Successful login after a failure burst (possible compromise)
  R3 – Multiple accounts targeted from one IP (credential stuffing)
  R4 – Firewall blocks correlated with auth failures (same IP, same window)
  R5 – Application errors correlated with auth events (same host, same window)

IMPORTANT: correlation is an investigation lead, not proof of an attack.
"""

import uuid
from datetime import timedelta
import pandas as pd
from config import (
    CORRELATION_WINDOW_MINUTES,
    FAILED_LOGIN_THRESHOLD,
    MULTI_ACCOUNT_THRESHOLD,
)


# ── helpers ───────────────────────────────────────────────────────────────────

def _window(ts: pd.Timestamp, minutes: int) -> pd.Timestamp:
    return ts + timedelta(minutes=minutes)


def _event_ids(df: pd.DataFrame) -> list[str]:
    return df["event_id"].tolist()


# ── Rule R1: Repeated failed logins ──────────────────────────────────────────

def rule_repeated_failed_logins(
    auth_df: pd.DataFrame,
    window_min: int = CORRELATION_WINDOW_MINUTES,
    threshold: int = FAILED_LOGIN_THRESHOLD,
) -> list[dict]:
    """
    Flag any (src_ip, username) pair that has >= threshold failures
    within a rolling time window.
    """
    incidents = []
    failures = auth_df[
        (auth_df["event_category"] == "authentication") &
        (auth_df["norm_status"] == "failure") &
        auth_df["timestamp_utc"].notna()
    ].copy().sort_values("timestamp_utc")

    for (ip, user), group in failures.groupby(["norm_src_ip", "norm_username"]):
        if not ip or not user:
            continue
        times = group["timestamp_utc"].tolist()
        # Sliding window
        for i, start_ts in enumerate(times):
            end_ts = _window(start_ts, window_min)
            window_events = group[
                (group["timestamp_utc"] >= start_ts) &
                (group["timestamp_utc"] <= end_ts)
            ]
            if len(window_events) >= threshold:
                incidents.append({
                    "incident_id":   str(uuid.uuid4()),
                    "rule":          "repeated_failed_logins",
                    "description":   (
                        f"{len(window_events)} failed login attempts for user "
                        f"'{user}' from IP {ip} within {window_min} minutes."
                    ),
                    "src_ip":        ip,
                    "username":      user,
                    "first_seen":    str(window_events["timestamp_utc"].min()),
                    "last_seen":     str(window_events["timestamp_utc"].max()),
                    "event_ids":     _event_ids(window_events),
                    "event_count":   len(window_events),
                    "status":        "new",
                    "analyst_notes": "",
                })
                break  # one incident per (ip, user) pair

    return incidents


# ── Rule R2: Success after failure burst ─────────────────────────────────────

def rule_success_after_failure_burst(
    auth_df: pd.DataFrame,
    window_min: int = CORRELATION_WINDOW_MINUTES,
    threshold: int = FAILED_LOGIN_THRESHOLD,
) -> list[dict]:
    """
    Flag a successful login that follows >= threshold failures from the
    same IP for the same user within the window.
    """
    incidents = []
    auth_sorted = auth_df[
        (auth_df["event_category"] == "authentication") &
        auth_df["timestamp_utc"].notna()
    ].sort_values("timestamp_utc")

    for (ip, user), group in auth_sorted.groupby(["norm_src_ip", "norm_username"]):
        if not ip or not user:
            continue
        successes = group[group["norm_status"] == "success"]
        failures  = group[group["norm_status"] == "failure"]
        for _, succ_row in successes.iterrows():
            succ_ts = succ_row["timestamp_utc"]
            start_ts = succ_ts - timedelta(minutes=window_min)
            prior_failures = failures[
                (failures["timestamp_utc"] >= start_ts) &
                (failures["timestamp_utc"] < succ_ts)
            ]
            if len(prior_failures) >= threshold:
                evidence = pd.concat([prior_failures, group.loc[[succ_row.name]]])
                incidents.append({
                    "incident_id":   str(uuid.uuid4()),
                    "rule":          "success_after_failure_burst",
                    "description":   (
                        f"Successful login for '{user}' from {ip} after "
                        f"{len(prior_failures)} failures within {window_min} minutes."
                    ),
                    "src_ip":        ip,
                    "username":      user,
                    "first_seen":    str(evidence["timestamp_utc"].min()),
                    "last_seen":     str(succ_ts),
                    "event_ids":     _event_ids(evidence),
                    "event_count":   len(evidence),
                    "status":        "new",
                    "analyst_notes": "",
                })

    return incidents


# ── Rule R3: Multi-account targeting ─────────────────────────────────────────

def rule_multi_account_from_single_ip(
    auth_df: pd.DataFrame,
    window_min: int = CORRELATION_WINDOW_MINUTES,
    threshold: int = MULTI_ACCOUNT_THRESHOLD,
) -> list[dict]:
    """
    Flag an IP that targets >= threshold distinct usernames within the window.
    """
    incidents = []
    failures = auth_df[
        (auth_df["event_category"] == "authentication") &
        (auth_df["norm_status"] == "failure") &
        auth_df["timestamp_utc"].notna()
    ].sort_values("timestamp_utc")

    for ip, group in failures.groupby("norm_src_ip"):
        if not ip:
            continue
        times = group["timestamp_utc"].tolist()
        for start_ts in times:
            end_ts = _window(start_ts, window_min)
            window_events = group[
                (group["timestamp_utc"] >= start_ts) &
                (group["timestamp_utc"] <= end_ts)
            ]
            distinct_users = window_events["norm_username"].nunique()
            if distinct_users >= threshold:
                incidents.append({
                    "incident_id":   str(uuid.uuid4()),
                    "rule":          "multi_account_from_single_ip",
                    "description":   (
                        f"IP {ip} targeted {distinct_users} distinct accounts "
                        f"within {window_min} minutes."
                    ),
                    "src_ip":        ip,
                    "username":      ", ".join(window_events["norm_username"].unique()),
                    "first_seen":    str(window_events["timestamp_utc"].min()),
                    "last_seen":     str(window_events["timestamp_utc"].max()),
                    "event_ids":     _event_ids(window_events),
                    "event_count":   len(window_events),
                    "status":        "new",
                    "analyst_notes": "",
                })
                break

    return incidents


# ── Rule R4: Firewall blocks + auth failures ──────────────────────────────────

def rule_firewall_block_with_auth(
    unified_df: pd.DataFrame,
    window_min: int = CORRELATION_WINDOW_MINUTES,
) -> list[dict]:
    """
    Flag an IP that has both firewall blocks AND auth failures within the window.
    """
    incidents = []
    df = unified_df[unified_df["timestamp_utc"].notna()].copy()

    fw_blocks = df[
        (df["event_category"] == "firewall") &
        (df["norm_status"] == "block")
    ]
    auth_fails = df[
        (df["event_category"] == "authentication") &
        (df["norm_status"] == "failure")
    ]

    for ip, fw_group in fw_blocks.groupby("norm_src_ip"):
        if not ip:
            continue
        af_group = auth_fails[auth_fails["norm_src_ip"] == ip]
        if af_group.empty:
            continue
        for _, fw_row in fw_group.iterrows():
            fw_ts = fw_row["timestamp_utc"]
            start_ts = fw_ts - timedelta(minutes=window_min)
            end_ts   = fw_ts + timedelta(minutes=window_min)
            related_auth = af_group[
                (af_group["timestamp_utc"] >= start_ts) &
                (af_group["timestamp_utc"] <= end_ts)
            ]
            if not related_auth.empty:
                evidence = pd.concat([fw_group.loc[[fw_row.name]], related_auth])
                incidents.append({
                    "incident_id":   str(uuid.uuid4()),
                    "rule":          "firewall_block_with_auth",
                    "description":   (
                        f"IP {ip} has firewall blocks and {len(related_auth)} "
                        f"auth failures within {window_min} minutes."
                    ),
                    "src_ip":        ip,
                    "username":      ", ".join(related_auth["norm_username"].unique()),
                    "first_seen":    str(evidence["timestamp_utc"].min()),
                    "last_seen":     str(evidence["timestamp_utc"].max()),
                    "event_ids":     _event_ids(evidence),
                    "event_count":   len(evidence),
                    "status":        "new",
                    "analyst_notes": "",
                })
                break  # one incident per IP

    return incidents


# ── Rule R5: App errors + auth events ────────────────────────────────────────

def rule_application_error_with_auth(
    unified_df: pd.DataFrame,
    window_min: int = CORRELATION_WINDOW_MINUTES,
) -> list[dict]:
    """
    Flag a host that has application ERROR/CRITICAL events and auth failures
    within the same time window.
    """
    incidents = []
    df = unified_df[unified_df["timestamp_utc"].notna()].copy()

    app_errors = df[
        (df["event_category"] == "application") &
        (df["norm_status"].isin(["error", "critical"]))
    ]
    auth_events = df[df["event_category"] == "authentication"]

    for host, app_group in app_errors.groupby("norm_host"):
        if not host:
            continue
        auth_on_host = auth_events[auth_events["norm_host"] == host]
        if auth_on_host.empty:
            continue
        for _, app_row in app_group.iterrows():
            app_ts   = app_row["timestamp_utc"]
            start_ts = app_ts - timedelta(minutes=window_min)
            end_ts   = app_ts + timedelta(minutes=window_min)
            related_auth = auth_on_host[
                (auth_on_host["timestamp_utc"] >= start_ts) &
                (auth_on_host["timestamp_utc"] <= end_ts)
            ]
            if not related_auth.empty:
                evidence = pd.concat([app_group.loc[[app_row.name]], related_auth])
                incidents.append({
                    "incident_id":   str(uuid.uuid4()),
                    "rule":          "application_error_with_auth",
                    "description":   (
                        f"Host '{host}' has application errors and "
                        f"{len(related_auth)} auth events within {window_min} minutes."
                    ),
                    "src_ip":        "",
                    "username":      ", ".join(related_auth["norm_username"].unique()),
                    "first_seen":    str(evidence["timestamp_utc"].min()),
                    "last_seen":     str(evidence["timestamp_utc"].max()),
                    "event_ids":     _event_ids(evidence),
                    "event_count":   len(evidence),
                    "status":        "new",
                    "analyst_notes": "",
                })
                break

    return incidents


# ── public API ────────────────────────────────────────────────────────────────

def run_all_rules(
    unified_df: pd.DataFrame,
    window_min: int = CORRELATION_WINDOW_MINUTES,
) -> list[dict]:
    """
    Run all correlation rules and return a deduplicated list of incidents.
    """
    auth_df = unified_df[unified_df["event_category"] == "authentication"].copy()

    all_incidents = (
        rule_repeated_failed_logins(auth_df, window_min)
        + rule_success_after_failure_burst(auth_df, window_min)
        + rule_multi_account_from_single_ip(auth_df, window_min)
        + rule_firewall_block_with_auth(unified_df, window_min)
        + rule_application_error_with_auth(unified_df, window_min)
    )

    # Deduplicate: same rule + same src_ip + same username → keep first
    seen = set()
    unique = []
    for inc in all_incidents:
        key = (inc["rule"], inc["src_ip"], inc["username"])
        if key not in seen:
            seen.add(key)
            unique.append(inc)

    return unique
