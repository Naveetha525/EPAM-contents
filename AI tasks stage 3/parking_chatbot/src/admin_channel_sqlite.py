"""
SQLite backend for admin queue and admin decision log persistence.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

from .storage_sqlite import get_sqlite_path


def _connect(path_override: str | Path | None = None) -> sqlite3.Connection:
    sqlite_path = get_sqlite_path(path_override)
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_schema(path_override: str | Path | None = None) -> None:
    with _connect(path_override) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id TEXT,
                request_type TEXT,
                status TEXT,
                queued_at TEXT,
                reservation_snapshot TEXT,
                admin_message TEXT,
                decision TEXT,
                reason TEXT,
                processed_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS uq_admin_queue_event
            ON admin_queue (reservation_id, request_type, queued_at)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id TEXT,
                decision TEXT,
                target_status TEXT,
                reason TEXT,
                reviewed_at TEXT,
                event_json TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS uq_admin_decision_event
            ON admin_decisions (reservation_id, decision, reviewed_at)
            """
        )
        conn.commit()


def append_queue_item(
    queue_item: Dict[str, Any],
    path_override: str | Path | None = None,
    ignore_existing: bool = False,
) -> None:
    ensure_schema(path_override)
    statement = (
        "INSERT OR IGNORE INTO admin_queue "
        if ignore_existing
        else "INSERT INTO admin_queue "
    )
    statement += (
        "(reservation_id, request_type, status, queued_at, reservation_snapshot, admin_message, decision, reason, processed_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    with _connect(path_override) as conn:
        conn.execute(
            statement,
            (
                queue_item.get("reservation_id", "N/A"),
                queue_item.get("request_type", "approval"),
                queue_item.get("status", "pending"),
                queue_item.get("queued_at"),
                json.dumps(queue_item.get("reservation_snapshot", {}), ensure_ascii=False),
                queue_item.get("admin_message", ""),
                queue_item.get("decision"),
                queue_item.get("reason"),
                queue_item.get("processed_at"),
            ),
        )
        conn.commit()


def load_queue(status: str | None = None, path_override: str | Path | None = None) -> List[Dict[str, Any]]:
    ensure_schema(path_override)
    query = "SELECT * FROM admin_queue"
    params: tuple[Any, ...] = ()
    if status:
        query += " WHERE LOWER(status) = ?"
        params = (status.lower(),)
    query += " ORDER BY id ASC"

    with _connect(path_override) as conn:
        rows = conn.execute(query, params).fetchall()

    items: List[Dict[str, Any]] = []
    for row in rows:
        snapshot = row["reservation_snapshot"]
        try:
            parsed_snapshot = json.loads(snapshot) if snapshot else {}
            if not isinstance(parsed_snapshot, dict):
                parsed_snapshot = {}
        except json.JSONDecodeError:
            parsed_snapshot = {}

        items.append(
            {
                "reservation_id": row["reservation_id"],
                "request_type": row["request_type"],
                "status": row["status"],
                "queued_at": row["queued_at"],
                "reservation_snapshot": parsed_snapshot,
                "admin_message": row["admin_message"],
                "decision": row["decision"],
                "reason": row["reason"],
                "processed_at": row["processed_at"],
            }
        )
    return items


def mark_latest_pending_processed(
    reservation_id: str,
    decision: str,
    reason: str,
    processed_at: str,
    path_override: str | Path | None = None,
) -> None:
    ensure_schema(path_override)
    with _connect(path_override) as conn:
        row = conn.execute(
            """
            SELECT id FROM admin_queue
            WHERE UPPER(reservation_id) = UPPER(?)
              AND status = 'pending'
            ORDER BY id DESC
            LIMIT 1
            """,
            (reservation_id,),
        ).fetchone()

        if row is not None:
            conn.execute(
                """
                UPDATE admin_queue
                SET status = 'processed',
                    decision = ?,
                    reason = ?,
                    processed_at = ?
                WHERE id = ?
                """,
                (decision, reason, processed_at, row["id"]),
            )
        conn.commit()


def append_decision_event(
    event: Dict[str, Any],
    path_override: str | Path | None = None,
    ignore_existing: bool = False,
) -> None:
    ensure_schema(path_override)
    statement = (
        "INSERT OR IGNORE INTO admin_decisions "
        if ignore_existing
        else "INSERT INTO admin_decisions "
    )
    statement += (
        "(reservation_id, decision, target_status, reason, reviewed_at, event_json) "
        "VALUES (?, ?, ?, ?, ?, ?)"
    )
    with _connect(path_override) as conn:
        conn.execute(
            statement,
            (
                event.get("reservation_id"),
                event.get("decision"),
                event.get("target_status"),
                event.get("reason"),
                event.get("reviewed_at"),
                json.dumps(event, ensure_ascii=False),
            ),
        )
        conn.commit()


def load_decisions(path_override: str | Path | None = None) -> List[Dict[str, Any]]:
    ensure_schema(path_override)
    with _connect(path_override) as conn:
        rows = conn.execute("SELECT event_json FROM admin_decisions ORDER BY id ASC").fetchall()

    items: List[Dict[str, Any]] = []
    for row in rows:
        payload = row["event_json"]
        try:
            event = json.loads(payload) if payload else {}
            if isinstance(event, dict):
                items.append(event)
        except json.JSONDecodeError:
            continue
    return items
