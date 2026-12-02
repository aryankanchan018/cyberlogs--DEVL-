"""
config.py — Central configuration loaded from .env
All modules import from here so settings are in one place.
"""
import os
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "cyberlog")

CORRELATION_WINDOW_MINUTES = int(os.getenv("CORRELATION_WINDOW_MINUTES", 5))
FAILED_LOGIN_THRESHOLD = int(os.getenv("FAILED_LOGIN_THRESHOLD", 3))
MULTI_ACCOUNT_THRESHOLD = int(os.getenv("MULTI_ACCOUNT_THRESHOLD", 3))

# Mandatory fields per log source
MANDATORY_FIELDS = {
    "authentication": ["timestamp", "src_ip", "username", "event_type", "status"],
    "firewall":       ["timestamp", "src_ip", "dst_ip", "action", "protocol"],
    "application":    ["timestamp", "host", "level", "message"],
}

# Risk score weights
SCORE_WEIGHTS = {
    "repeated_failed_logins":        40,
    "success_after_failure_burst":   35,
    "multi_account_from_single_ip":  30,
    "firewall_block_with_auth":      25,
    "application_error_with_auth":   20,
}

RISK_THRESHOLDS = {
    "critical": 70,
    "high":     50,
    "medium":   30,
    "low":       0,
}
