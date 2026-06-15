"""SQLite persistence helpers for dynamic reservation and admin workflow data."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List


def ensure_schema(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reservations (
                id TEXT PRIMARY KEY,
                name TEXT,
                surname TEXT,
                car_number TEXT,
                vehicle_type TEXT,
                zone TEXT,
                parking_slot TEXT,
                price REAL,
                start_date TEXT,
                start_time TEXT,
                end_date TEXT,
                end_time TEXT,
                submitted_at TEXT,
                status TEXT,
                cancelled_by TEXT,
                cancellation_fee REAL,
                cancellation_fee_reason TEXT,
                updated_at TEXT
            )
            """
        )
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
            CREATE TABLE IF NOT EXISTS admin_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id TEXT,
                event_json TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def _reservation_columns() -> List[str]:
    return [
        "id",
        "name",
        "surname",
        "car_number",
        "vehicle_type",
        "zone",
        "parking_slot",
        "price",
        "start_date",
        "start_time",
        "end_date",
        "end_time",
        "submitted_at",
        "status",
        "cancelled_by",
        "cancellation_fee",
        "cancellation_fee_reason",
        "updated_at",
    ]


def load_reservations(db_path: Path) -> List[Dict[str, Any]]:
    ensure_schema(db_path)
    columns = _reservation_columns()
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM reservations ORDER BY rowid ASC"
        ).fetchall()
    results: List[Dict[str, Any]] = []
    for row in rows:
        item: Dict[str, Any] = {col: row[col] for col in columns if row[col] is not None}
        results.append(item)
    return results


def replace_reservations(db_path: Path, records: List[Dict[str, Any]]) -> None:
    ensure_schema(db_path)
    columns = _reservation_columns()
    placeholders = ", ".join(["?"] * len(columns))
    col_list = ", ".join(columns)
    insert_sql = f"INSERT INTO reservations ({col_list}) VALUES ({placeholders})"

    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM reservations")
        for record in records:
            values = [record.get(col) for col in columns]
            conn.execute(insert_sql, values)
        conn.commit()


def load_admin_queue(db_path: Path) -> List[Dict[str, Any]]:
    ensure_schema(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM admin_queue ORDER BY id ASC").fetchall()

    queue: List[Dict[str, Any]] = []
    for row in rows:
        snapshot_raw = row["reservation_snapshot"]
        snapshot: Dict[str, Any] = {}
        if snapshot_raw:
            try:
                parsed = json.loads(snapshot_raw)
                if isinstance(parsed, dict):
                    snapshot = parsed
            except json.JSONDecodeError:
                snapshot = {}

        item: Dict[str, Any] = {
            "reservation_id": row["reservation_id"],
            "request_type": row["request_type"],
            "status": row["status"],
            "queued_at": row["queued_at"],
            "reservation_snapshot": snapshot,
            "admin_message": row["admin_message"],
        }
        if row["decision"] is not None:
            item["decision"] = row["decision"]
        if row["reason"] is not None:
            item["reason"] = row["reason"]
        if row["processed_at"] is not None:
            item["processed_at"] = row["processed_at"]
        queue.append(item)

    return queue


def replace_admin_queue(db_path: Path, queue: List[Dict[str, Any]]) -> None:
    ensure_schema(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM admin_queue")
        for item in queue:
            conn.execute(
                """
                INSERT INTO admin_queue (
                    reservation_id,
                    request_type,
                    status,
                    queued_at,
                    reservation_snapshot,
                    admin_message,
                    decision,
                    reason,
                    processed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.get("reservation_id"),
                    item.get("request_type"),
                    item.get("status"),
                    item.get("queued_at"),
                    json.dumps(item.get("reservation_snapshot", {}), ensure_ascii=False),
                    item.get("admin_message"),
                    item.get("decision"),
                    item.get("reason"),
                    item.get("processed_at"),
                ),
            )
        conn.commit()


def append_admin_decision(db_path: Path, event: Dict[str, Any]) -> None:
    ensure_schema(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO admin_decisions (reservation_id, event_json) VALUES (?, ?)",
            (
                event.get("reservation_id"),
                json.dumps(event, ensure_ascii=False),
            ),
        )
        conn.commit()


def load_admin_decisions(db_path: Path) -> List[Dict[str, Any]]:
    ensure_schema(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT event_json FROM admin_decisions ORDER BY id ASC").fetchall()

    events: List[Dict[str, Any]] = []
    for row in rows:
        raw = row["event_json"]
        if not raw:
            continue
        try:
            event = json.loads(raw)
            if isinstance(event, dict):
                events.append(event)
        except json.JSONDecodeError:
            continue
    return events


def replace_admin_decisions(db_path: Path, events: List[Dict[str, Any]]) -> None:
    ensure_schema(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM admin_decisions")
        for event in events:
            conn.execute(
                "INSERT INTO admin_decisions (reservation_id, event_json) VALUES (?, ?)",
                (
                    event.get("reservation_id"),
                    json.dumps(event, ensure_ascii=False),
                ),
            )
        conn.commit()


def delete_admin_artifacts_for_reservation(db_path: Path, reservation_id: str) -> None:
    ensure_schema(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "DELETE FROM admin_queue WHERE UPPER(COALESCE(reservation_id, '')) = UPPER(?)",
            (reservation_id,),
        )
        conn.execute(
            "DELETE FROM admin_decisions WHERE UPPER(COALESCE(reservation_id, '')) = UPPER(?)",
            (reservation_id,),
        )
        conn.commit()
