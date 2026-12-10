"""Local SQLite history for ScamShield AI.

Only a short preview and analysis metadata are stored. The full message is
not needed for the dashboard, so it is not kept by default.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).with_name("scamshield_history.db")


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            message_hash TEXT NOT NULL,
            message_preview TEXT NOT NULL,
            language TEXT,
            verdict TEXT NOT NULL,
            score INTEGER NOT NULL,
            confidence INTEGER,
            scam_type TEXT,
            tactics TEXT,
            method TEXT
        )
        """
    )
    return connection


def save_check(message: str, result: dict) -> int:
    preview = " ".join(message.strip().split())[:120]
    digest = hashlib.sha256(message.encode("utf-8")).hexdigest()
    with _connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO checks (
                created_at, message_hash, message_preview, language, verdict,
                score, confidence, scam_type, tactics, method
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                digest, preview, result.get("language"), result["verdict"],
                int(result["score"]), int(result.get("confidence", 0)),
                result.get("scam_type"), json.dumps(result.get("tactics", [])),
                result.get("method"),
            ),
        )
        return int(cursor.lastrowid)


def list_checks(limit: int = 100) -> list[dict]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT * FROM checks ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def history_stats() -> dict:
    rows = list_checks(limit=10000)
    total = len(rows)
    scam = sum(row["verdict"] == "SCAM" for row in rows)
    suspicious = sum("SUSPICIOUS" in row["verdict"] for row in rows)
    safe = sum(row["verdict"] == "LIKELY SAFE" for row in rows)
    average = round(sum(row["score"] for row in rows) / total, 1) if total else 0
    return {
        "total": total, "scam": scam, "suspicious": suspicious,
        "safe": safe, "average_score": average,
    }
