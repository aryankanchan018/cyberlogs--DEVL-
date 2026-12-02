"""
datasets/generate.py
====================
Generates three realistic synthetic CSV log files:
  - authentication.csv  (login events)
  - firewall.csv        (network block/allow events)
  - application.csv     (app-level warnings/errors)

Includes normal activity, attack patterns, duplicates,
malformed timestamps, and missing fields so every
data-quality module has something to detect.

Run directly:  python -m datasets.generate
"""

import csv
import random
import os
from datetime import datetime, timedelta, timezone

# ── reproducible randomness ──────────────────────────────────────────────────
random.seed(42)

# ── fictional actors ─────────────────────────────────────────────────────────
NORMAL_USERS   = ["alice", "bob", "carol", "dave", "eve", "frank"]
ATTACKER_IPS   = ["10.0.0.99", "192.168.50.200", "172.16.8.77"]
NORMAL_IPS     = [f"192.168.1.{i}" for i in range(10, 30)]
INTERNAL_HOSTS = ["web-01", "db-01", "auth-srv", "app-02", "proxy-01"]
PROTOCOLS      = ["TCP", "UDP", "ICMP"]
APP_LEVELS     = ["INFO", "WARNING", "ERROR", "CRITICAL"]

BASE_TIME = datetime(2024, 6, 1, 8, 0, 0, tzinfo=timezone.utc)


def _ts(offset_minutes: float) -> str:
    return (BASE_TIME + timedelta(minutes=offset_minutes)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


# ── authentication events ────────────────────────────────────────────────────
def _auth_rows() -> list[dict]:
    rows = []
    t = 0  # minutes from BASE_TIME

    # 1. Normal successful logins
    for user in NORMAL_USERS:
        ip = random.choice(NORMAL_IPS)
        rows.append({"timestamp": _ts(t), "src_ip": ip, "dst_ip": "192.168.1.5",
                     "username": user, "event_type": "login", "status": "success",
                     "host": "auth-srv", "session_id": f"S{1000+len(rows)}"})
        t += random.uniform(1, 5)

    # 2. Repeated failed logins from attacker IP (brute-force pattern)
    attacker = ATTACKER_IPS[0]
    target_user = "alice"
    for _ in range(6):
        rows.append({"timestamp": _ts(t), "src_ip": attacker, "dst_ip": "192.168.1.5",
                     "username": target_user, "event_type": "login", "status": "failure",
                     "host": "auth-srv", "session_id": f"S{1000+len(rows)}"})
        t += random.uniform(0.3, 1.2)

    # 3. Successful login after failure burst (same IP, same user)
    rows.append({"timestamp": _ts(t), "src_ip": attacker, "dst_ip": "192.168.1.5",
                 "username": target_user, "event_type": "login", "status": "success",
                 "host": "auth-srv", "session_id": f"S{1000+len(rows)}"})
    t += 2

    # 4. Multi-account targeting from single IP
    attacker2 = ATTACKER_IPS[1]
    for user in ["bob", "carol", "dave", "eve"]:
        rows.append({"timestamp": _ts(t), "src_ip": attacker2, "dst_ip": "192.168.1.5",
                     "username": user, "event_type": "login", "status": "failure",
                     "host": "auth-srv", "session_id": f"S{1000+len(rows)}"})
        t += random.uniform(0.5, 1.5)

    # 5. More normal activity
    for _ in range(30):
        user = random.choice(NORMAL_USERS)
        ip   = random.choice(NORMAL_IPS)
        status = random.choices(["success", "failure"], weights=[85, 15])[0]
        rows.append({"timestamp": _ts(t), "src_ip": ip, "dst_ip": "192.168.1.5",
                     "username": user, "event_type": "login", "status": status,
                     "host": "auth-srv", "session_id": f"S{1000+len(rows)}"})
        t += random.uniform(1, 8)

    # 6. Logout events
    for user in NORMAL_USERS[:3]:
        rows.append({"timestamp": _ts(t), "src_ip": random.choice(NORMAL_IPS),
                     "dst_ip": "192.168.1.5", "username": user,
                     "event_type": "logout", "status": "success",
                     "host": "auth-srv", "session_id": f"S{1000+len(rows)}"})
        t += random.uniform(2, 6)

    # 7. Exact duplicate record
    rows.append(rows[0].copy())

    # 8. Malformed timestamp
    rows.append({"timestamp": "NOT-A-DATE", "src_ip": "10.0.0.1",
                 "dst_ip": "192.168.1.5", "username": "ghost",
                 "event_type": "login", "status": "failure",
                 "host": "auth-srv", "session_id": "S9999"})

    # 9. Missing mandatory field (username missing)
    rows.append({"timestamp": _ts(t + 1), "src_ip": "10.0.0.2",
                 "dst_ip": "192.168.1.5", "username": "",
                 "event_type": "login", "status": "failure",
                 "host": "auth-srv", "session_id": "S9998"})

    return rows


# ── firewall events ──────────────────────────────────────────────────────────
def _fw_rows() -> list[dict]:
    rows = []
    t = 0

    # Normal allow traffic
    for _ in range(25):
        rows.append({"timestamp": _ts(t), "src_ip": random.choice(NORMAL_IPS),
                     "dst_ip": f"10.0.0.{random.randint(1,20)}",
                     "src_port": random.randint(1024, 65535),
                     "dst_port": random.choice([80, 443, 22, 3306]),
                     "protocol": random.choice(PROTOCOLS),
                     "action": "allow", "bytes": random.randint(200, 5000),
                     "host": random.choice(INTERNAL_HOSTS)})
        t += random.uniform(0.5, 3)

    # Blocks from attacker IPs (correlated with auth failures)
    for ip in ATTACKER_IPS:
        for _ in range(5):
            rows.append({"timestamp": _ts(t), "src_ip": ip,
                         "dst_ip": "192.168.1.5",
                         "src_port": random.randint(1024, 65535),
                         "dst_port": 22,
                         "protocol": "TCP", "action": "block",
                         "bytes": 0, "host": "proxy-01"})
            t += random.uniform(0.2, 1.0)

    # Duplicate
    rows.append(rows[0].copy())

    # Missing dst_ip
    rows.append({"timestamp": _ts(t + 1), "src_ip": "10.0.0.99",
                 "dst_ip": "", "src_port": 4444, "dst_port": 80,
                 "protocol": "TCP", "action": "block", "bytes": 0,
                 "host": "proxy-01"})

    return rows


# ── application events ───────────────────────────────────────────────────────
def _app_rows() -> list[dict]:
    rows = []
    t = 0

    messages = {
        "INFO":     ["User session started", "Config reloaded", "Health check OK",
                     "Cache cleared", "Scheduled job completed"],
        "WARNING":  ["High memory usage", "Slow DB query detected",
                     "Rate limit approaching", "Deprecated API called"],
        "ERROR":    ["Database connection failed", "Unhandled exception in handler",
                     "Authentication service timeout", "File not found"],
        "CRITICAL": ["Service crash detected", "Disk full on /var",
                     "SSL certificate expired", "Intrusion attempt logged"],
    }

    for _ in range(40):
        level = random.choices(APP_LEVELS, weights=[60, 20, 15, 5])[0]
        rows.append({"timestamp": _ts(t),
                     "host": random.choice(INTERNAL_HOSTS),
                     "level": level,
                     "message": random.choice(messages[level]),
                     "service": random.choice(["auth-api", "web-app", "db-proxy",
                                               "scheduler", "monitor"]),
                     "pid": random.randint(1000, 9999)})
        t += random.uniform(0.5, 5)

    # Errors correlated with attacker window (t ≈ 10–20 min from BASE_TIME)
    for i in range(5):
        rows.append({"timestamp": _ts(10 + i * 0.8),
                     "host": "auth-srv",
                     "level": "ERROR",
                     "message": "Authentication service timeout",
                     "service": "auth-api",
                     "pid": 2048})

    # Duplicate
    rows.append(rows[0].copy())

    # Malformed timestamp
    rows.append({"timestamp": "2024-13-45T99:99:99Z", "host": "web-01",
                 "level": "WARNING", "message": "Bad timestamp test",
                 "service": "web-app", "pid": 1111})

    # Missing host
    rows.append({"timestamp": _ts(t + 2), "host": "",
                 "level": "ERROR", "message": "Missing host test",
                 "service": "monitor", "pid": 2222})

    return rows


# ── write CSV ────────────────────────────────────────────────────────────────
def generate_datasets(output_dir: str = "datasets") -> dict[str, str]:
    os.makedirs(output_dir, exist_ok=True)
    files = {}

    specs = [
        ("authentication.csv", _auth_rows()),
        ("firewall.csv",       _fw_rows()),
        ("application.csv",    _app_rows()),
    ]

    for filename, rows in specs:
        path = os.path.join(output_dir, filename)
        if rows:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
        files[filename] = path
        print(f"  Generated {len(rows):>4} rows -> {path}")

    return files


if __name__ == "__main__":
    print("Generating synthetic datasets…")
    generate_datasets()
    print("Done.")
