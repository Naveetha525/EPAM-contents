"""
SQLite backend for reservation dynamic storage.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_SQLITE_PATH = Path(__file__).parent.parent / "data" / "reservations" / "reservations.db"

RESERVATION_COLUMNS = [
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
    "updated_at",
]


def get_sqlite_path(path_override: str | Path | None = None) -> Path:
    if path_override:
        return Path(path_override)
    raw = os.getenv("STORAGE_SQLITE_PATH", "").strip()
    if raw:
        return Path(raw)
    return DEFAULT_SQLITE_PATH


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
                updated_at TEXT
            )
            """
        )
        conn.commit()


def load_reservations(path_override: str | Path | None = None) -> List[Dict[str, Any]]:
    ensure_schema(path_override)
    with _connect(path_override) as conn:
        rows = conn.execute(
            "SELECT * FROM reservations ORDER BY id ASC"
        ).fetchall()

    items: List[Dict[str, Any]] = []
    for row in rows:
        payload = {col: row[col] for col in RESERVATION_COLUMNS}
        if payload.get("price") is None:
            payload["price"] = 0.0
        items.append(payload)
    return items


def next_reservation_id(path_override: str | Path | None = None) -> str:
    ensure_schema(path_override)
    with _connect(path_override) as conn:
        rows = conn.execute("SELECT id FROM reservations").fetchall()

    max_num = 0
    for row in rows:
        raw_id = str(row["id"] or "")
        parts = raw_id.split("-")
        if len(parts) != 2:
            continue
        try:
            max_num = max(max_num, int(parts[1]))
        except ValueError:
            continue
    return f"RES-{max_num + 1:04d}"


def _normalize_record(record: Dict[str, Any]) -> Dict[str, Any]:
    payload = {col: record.get(col) for col in RESERVATION_COLUMNS}
    payload.setdefault("surname", "")
    if payload.get("price") in (None, ""):
        payload["price"] = 0.0
    return payload


def insert_reservation(
    record: Dict[str, Any],
    path_override: str | Path | None = None,
    ignore_existing: bool = False,
) -> None:
    ensure_schema(path_override)
    payload = _normalize_record(record)
    columns = ", ".join(RESERVATION_COLUMNS)
    placeholders = ", ".join(["?"] * len(RESERVATION_COLUMNS))
    insert_keyword = "INSERT OR IGNORE" if ignore_existing else "INSERT"
    with _connect(path_override) as conn:
        conn.execute(
            f"{insert_keyword} INTO reservations ({columns}) VALUES ({placeholders})",
            [payload[col] for col in RESERVATION_COLUMNS],
        )
        conn.commit()


def replace_reservations(
    records: List[Dict[str, Any]],
    path_override: str | Path | None = None,
) -> None:
    ensure_schema(path_override)
    columns = ", ".join(RESERVATION_COLUMNS)
    placeholders = ", ".join(["?"] * len(RESERVATION_COLUMNS))
    with _connect(path_override) as conn:
        conn.execute("DELETE FROM reservations")
        for record in records:
            payload = _normalize_record(record)
            conn.execute(
                f"INSERT INTO reservations ({columns}) VALUES ({placeholders})",
                [payload[col] for col in RESERVATION_COLUMNS],
            )
        conn.commit()
