"""
database/store.py
=================
Module 8 — Database Storage

Tries to connect to MongoDB.  If unavailable, falls back to
local CSV/JSON files in a 'db_fallback/' directory.

Collections / files:
  raw_logs           – original ingested rows
  normalized_events  – unified events after normalization
  incidents          – correlated + scored incidents
  correlation_rules  – rule definitions and thresholds
"""

import os
import json
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone

try:
    from pymongo import MongoClient
    from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
    PYMONGO_AVAILABLE = True
except ImportError:
    PYMONGO_AVAILABLE = False

from config import MONGODB_URI, MONGODB_DB

FALLBACK_DIR = Path("db_fallback")


# ── connection ────────────────────────────────────────────────────────────────

def _get_db():
    """Return (db_object, is_mongo: bool)."""
    if not PYMONGO_AVAILABLE:
        return None, False
    try:
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
        return client[MONGODB_DB], True
    except Exception:
        return None, False


# ── save helpers ──────────────────────────────────────────────────────────────

def _save_mongo(db, collection: str, records: list[dict]) -> int:
    if not records:
        return 0
    col = db[collection]
    col.insert_many(records)
    return len(records)


def _save_fallback(collection: str, records: list[dict]) -> int:
    FALLBACK_DIR.mkdir(exist_ok=True)
    path = FALLBACK_DIR / f"{collection}.json"
    existing = []
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []
    existing.extend(records)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(existing, f, default=str, indent=2)
    return len(records)


# ── load helpers ──────────────────────────────────────────────────────────────

def _load_mongo(db, collection: str) -> list[dict]:
    return list(db[collection].find({}, {"_id": 0}))


def _load_fallback(collection: str) -> list[dict]:
    path = FALLBACK_DIR / f"{collection}.json"
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


# ── public API ────────────────────────────────────────────────────────────────

def save_raw_logs(raw_dict: dict[str, pd.DataFrame]) -> dict:
    db, is_mongo = _get_db()
    saved = {}
    for source, df in raw_dict.items():
        records = df.to_dict("records")
        for r in records:
            r["_source"] = source
            r["_saved_at"] = datetime.now(timezone.utc).isoformat()
        n = _save_mongo(db, "raw_logs", records) if is_mongo else _save_fallback("raw_logs", records)
        saved[source] = n
    return {"backend": "mongodb" if is_mongo else "csv_fallback", "saved": saved}


def save_normalized_events(unified_df: pd.DataFrame) -> dict:
    db, is_mongo = _get_db()
    records = _df_to_records(unified_df)
    n = _save_mongo(db, "normalized_events", records) if is_mongo else _save_fallback("normalized_events", records)
    return {"backend": "mongodb" if is_mongo else "csv_fallback", "saved": n}


def save_incidents(incidents: list[dict]) -> dict:
    db, is_mongo = _get_db()
    records = [dict(i) for i in incidents]
    for r in records:
        r["_saved_at"] = datetime.now(timezone.utc).isoformat()
    n = _save_mongo(db, "incidents", records) if is_mongo else _save_fallback("incidents", records)
    return {"backend": "mongodb" if is_mongo else "csv_fallback", "saved": n}


def load_incidents() -> list[dict]:
    db, is_mongo = _get_db()
    return _load_mongo(db, "incidents") if is_mongo else _load_fallback("incidents")


def update_incident(incident_id: str, status: str, notes: str) -> bool:
    """Update status and analyst notes for one incident."""
    db, is_mongo = _get_db()
    if is_mongo:
        result = db["incidents"].update_one(
            {"incident_id": incident_id},
            {"$set": {"status": status, "analyst_notes": notes,
                      "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        return result.modified_count > 0
    else:
        # Fallback: rewrite JSON
        path = FALLBACK_DIR / "incidents.json"
        records = _load_fallback("incidents")
        updated = False
        for r in records:
            if r.get("incident_id") == incident_id:
                r["status"] = status
                r["analyst_notes"] = notes
                r["updated_at"] = datetime.now(timezone.utc).isoformat()
                updated = True
        if updated:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(records, f, default=str, indent=2)
        return updated


def clear_all() -> None:
    """Wipe all stored data (useful for re-running the pipeline)."""
    db, is_mongo = _get_db()
    if is_mongo:
        for col in ["raw_logs", "normalized_events", "incidents"]:
            db[col].drop()
    else:
        for col in ["raw_logs", "normalized_events", "incidents"]:
            p = FALLBACK_DIR / f"{col}.json"
            if p.exists():
                p.unlink()


def get_backend_status() -> dict:
    db, is_mongo = _get_db()
    return {
        "backend":   "MongoDB" if is_mongo else "CSV Fallback",
        "connected": is_mongo,
        "uri":       MONGODB_URI if is_mongo else str(FALLBACK_DIR),
    }


# ── internal ──────────────────────────────────────────────────────────────────

def _df_to_records(df: pd.DataFrame) -> list[dict]:
    records = df.to_dict("records")
    for r in records:
        for k, v in r.items():
            if isinstance(v, pd.Timestamp):
                r[k] = v.isoformat()
    return records
