"""
scoring/scorer.py
=================
Module 6 — Risk Scoring

Assigns a transparent, rule-based risk score to each incident.
Every score contribution is recorded so analysts can see exactly
why a score was assigned.

Score → Priority mapping:
  >= 70  → Critical
  >= 50  → High
  >= 30  → Medium
  <  30  → Low

IMPORTANT: A high score means "worth investigating", not "confirmed attack".
"""

from config import SCORE_WEIGHTS, RISK_THRESHOLDS


def score_incident(incident: dict) -> dict:
    """
    Calculate a risk score for one incident dict.

    Adds to the incident:
        score            – total numeric score (0–100)
        priority         – Critical / High / Medium / Low
        score_breakdown  – list of {rule, points, reason} dicts
    """
    breakdown = []
    total = 0

    rule = incident.get("rule", "")
    count = incident.get("event_count", 0)

    # ── base score from the triggered rule ───────────────────────────────────
    base = SCORE_WEIGHTS.get(rule, 10)
    breakdown.append({
        "rule":   rule,
        "points": base,
        "reason": f"Base score for rule '{rule}'",
    })
    total += base

    # ── bonus: high event count ───────────────────────────────────────────────
    if count >= 10:
        pts = 20
        breakdown.append({"rule": "high_event_count", "points": pts,
                          "reason": f"{count} correlated events (≥10)"})
        total += pts
    elif count >= 6:
        pts = 10
        breakdown.append({"rule": "moderate_event_count", "points": pts,
                          "reason": f"{count} correlated events (≥6)"})
        total += pts

    # ── bonus: success_after_failure_burst is especially suspicious ───────────
    if rule == "success_after_failure_burst":
        pts = 15
        breakdown.append({"rule": "successful_compromise_indicator", "points": pts,
                          "reason": "Successful login after failure burst"})
        total += pts

    # ── bonus: multi-source correlation (firewall + auth) ─────────────────────
    if rule in ("firewall_block_with_auth", "application_error_with_auth"):
        pts = 10
        breakdown.append({"rule": "multi_source_correlation", "points": pts,
                          "reason": "Events correlated across multiple log sources"})
        total += pts

    # ── cap at 100 ────────────────────────────────────────────────────────────
    total = min(total, 100)

    # ── priority label ────────────────────────────────────────────────────────
    if total >= RISK_THRESHOLDS["critical"]:
        priority = "Critical"
    elif total >= RISK_THRESHOLDS["high"]:
        priority = "High"
    elif total >= RISK_THRESHOLDS["medium"]:
        priority = "Medium"
    else:
        priority = "Low"

    incident["score"]           = total
    incident["priority"]        = priority
    incident["score_breakdown"] = breakdown
    return incident


def score_all(incidents: list[dict]) -> list[dict]:
    """Score every incident in a list."""
    return [score_incident(inc) for inc in incidents]
