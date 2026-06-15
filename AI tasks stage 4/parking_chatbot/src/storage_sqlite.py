"""
SQLite-backed reservation storage.

This module preserves the same logical behavior as file storage while persisting
records in a single SQLite database.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


STORAGE_DIR = Path(__file__).parent.parent / "data" / "reservations"
DEFAULT_SQLITE_PATH = STORAGE_DIR / "reservations.db"

DB_COLUMNS = [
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


def _normalize_value(value: Any) -> str:
    return str(value or "").strip().upper()


def _is_cancelled(record: Dict[str, Any]) -> bool:
    return _normalize_value(record.get("status")) in {
        "CANCELLED",
        "CANCELLATION_ACCEPTED_BY_ADMIN",
    }


def _has_same_duration(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    return (
        str(a.get("start_date", "")) == str(b.get("start_date", ""))
        and str(a.get("start_time", "")) == str(b.get("start_time", ""))
        and str(a.get("end_date", "")) == str(b.get("end_date", ""))
        and str(a.get("end_time", "")) == str(b.get("end_time", ""))
    )


def _sqlite_path() -> Path:
    raw = os.getenv("STORAGE_SQLITE_PATH", "").strip()
    if raw:
        return Path(raw)
    return DEFAULT_SQLITE_PATH


def _connect() -> sqlite3.Connection:
    db_path = _sqlite_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def ensure_schema() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reservations (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL DEFAULT '',
                surname TEXT NOT NULL DEFAULT '',
                car_number TEXT NOT NULL DEFAULT '',
                vehicle_type TEXT NOT NULL DEFAULT '',
                zone TEXT NOT NULL DEFAULT '',
                parking_slot TEXT NOT NULL DEFAULT '',
                price REAL NOT NULL DEFAULT 0,
                start_date TEXT NOT NULL DEFAULT '',
                start_time TEXT NOT NULL DEFAULT '',
                end_date TEXT NOT NULL DEFAULT '',
                end_time TEXT NOT NULL DEFAULT '',
                submitted_at TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT '',
                updated_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_res_slot_duration
            ON reservations(zone, parking_slot, start_date, start_time, end_date, end_time)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_res_vehicle
            ON reservations(car_number, vehicle_type)
            """
        )


def _row_to_record(row: sqlite3.Row) -> Dict[str, Any]:
    record = {key: row[key] for key in DB_COLUMNS}
    record["price"] = float(record.get("price") or 0)
    if record.get("updated_at") is None:
        record.pop("updated_at", None)
    return record


def load_reservations() -> List[Dict[str, Any]]:
    ensure_schema()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, name, surname, car_number, vehicle_type, zone, parking_slot, price, "
            "start_date, start_time, end_date, end_time, submitted_at, status, updated_at "
            "FROM reservations ORDER BY rowid ASC"
        ).fetchall()
    return [_row_to_record(row) for row in rows]


def get_reservation_by_id(res_id: str) -> Dict[str, Any] | None:
    ensure_schema()
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, name, surname, car_number, vehicle_type, zone, parking_slot, price, "
            "start_date, start_time, end_date, end_time, submitted_at, status, updated_at "
            "FROM reservations WHERE id = ?",
            (res_id,),
        ).fetchone()
    return _row_to_record(row) if row else None


def _next_id(records: List[Dict[str, Any]]) -> str:
    if not records:
        return "RES-0001"
    max_num = 0
    for rec in records:
        value = str(rec.get("id", ""))
        try:
            max_num = max(max_num, int(value.split("-")[1]))
        except (IndexError, ValueError):
            continue
    next_num = max_num + 1 if max_num > 0 else len(records) + 1
    return f"RES-{next_num:04d}"


def find_duplicate_slot_booking(
    reservation_dict: Dict[str, Any],
    exclude_id: str | None = None,
) -> Dict[str, Any] | None:
    zone = _normalize_value(reservation_dict.get("zone"))
    slot = _normalize_value(reservation_dict.get("parking_slot"))

    if not zone or not slot or slot in {"AUTO", "AUTO-ASSIGN", "AUTO ASSIGN"}:
        return None

    for record in load_reservations():
        if exclude_id and _normalize_value(record.get("id")) == _normalize_value(exclude_id):
            continue
        if _is_cancelled(record):
            continue

        same_zone = _normalize_value(record.get("zone")) == zone
        same_slot = _normalize_value(record.get("parking_slot")) == slot
        if same_zone and same_slot and _has_same_duration(record, reservation_dict):
            return record
    return None


def find_duplicate_vehicle_identity(
    reservation_dict: Dict[str, Any],
    exclude_id: str | None = None,
) -> Dict[str, Any] | None:
    car_number = _normalize_value(reservation_dict.get("car_number"))
    vehicle_type = _normalize_value(reservation_dict.get("vehicle_type"))

    if not car_number or not vehicle_type:
        return None

    for record in load_reservations():
        if exclude_id and _normalize_value(record.get("id")) == _normalize_value(exclude_id):
            continue
        if _is_cancelled(record):
            continue

        same_car = _normalize_value(record.get("car_number")) == car_number
        same_type = _normalize_value(record.get("vehicle_type")) == vehicle_type
        if same_car and same_type:
            return record
    return None


def _sanitize_for_insert(record: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": str(record.get("id", "")).strip(),
        "name": str(record.get("name", "")),
        "surname": str(record.get("surname", "")),
        "car_number": str(record.get("car_number", "")),
        "vehicle_type": str(record.get("vehicle_type", "")),
        "zone": str(record.get("zone", "")),
        "parking_slot": str(record.get("parking_slot", "")),
        "price": float(record.get("price", 0) or 0),
        "start_date": str(record.get("start_date", "")),
        "start_time": str(record.get("start_time", "")),
        "end_date": str(record.get("end_date", "")),
        "end_time": str(record.get("end_time", "")),
        "submitted_at": str(record.get("submitted_at", "")),
        "status": str(record.get("status", "")),
        "updated_at": str(record.get("updated_at", "")) or None,
    }


def upsert_reservations(records: List[Dict[str, Any]]) -> int:
    """Insert or update reservations by ID. Returns affected row count."""
    ensure_schema()
    affected = 0
    with _connect() as conn:
        for item in records:
            record = _sanitize_for_insert(item)
            if not record["id"]:
                continue
            conn.execute(
                """
                INSERT INTO reservations (
                    id, name, surname, car_number, vehicle_type, zone, parking_slot, price,
                    start_date, start_time, end_date, end_time, submitted_at, status, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    surname=excluded.surname,
                    car_number=excluded.car_number,
                    vehicle_type=excluded.vehicle_type,
                    zone=excluded.zone,
                    parking_slot=excluded.parking_slot,
                    price=excluded.price,
                    start_date=excluded.start_date,
                    start_time=excluded.start_time,
                    end_date=excluded.end_date,
                    end_time=excluded.end_time,
                    submitted_at=excluded.submitted_at,
                    status=excluded.status,
                    updated_at=excluded.updated_at
                """,
                (
                    record["id"],
                    record["name"],
                    record["surname"],
                    record["car_number"],
                    record["vehicle_type"],
                    record["zone"],
                    record["parking_slot"],
                    record["price"],
                    record["start_date"],
                    record["start_time"],
                    record["end_date"],
                    record["end_time"],
                    record["submitted_at"],
                    record["status"],
                    record["updated_at"],
                ),
            )
            affected += 1
    return affected


def save_reservation(reservation_dict: Dict[str, Any]) -> str:
    records = load_reservations()

    vehicle_conflict = find_duplicate_vehicle_identity(reservation_dict)
    if vehicle_conflict:
        raise ValueError(
            "A reservation with the same vehicle registration and vehicle type already exists "
            f"(Reservation ID: {vehicle_conflict.get('id', 'N/A')})."
        )

    conflict = find_duplicate_slot_booking(reservation_dict)
    if conflict:
        raise ValueError(
            "This parking slot is already booked for the requested duration "
            f"(Reservation ID: {conflict.get('id', 'N/A')})."
        )

    res_id = _next_id(records)
    candidate = dict(reservation_dict)
    candidate["id"] = res_id
    candidate.setdefault("surname", "")
    candidate.setdefault("submitted_at", datetime.now().isoformat())
    candidate.setdefault("status", "pending_admin_approval")

    upsert_reservations([candidate])

    try:
        from .admin_channel import enqueue_admin_request

        enqueue_admin_request(candidate, request_type="approval")
    except Exception:
        pass

    return res_id


def update_reservation(res_id: str, updated_fields: Dict[str, Any]) -> bool:
    records = load_reservations()

    updated = False
    candidate = None
    for r in records:
        if r.get("id") == res_id:
            candidate = {**r}
            for key, value in updated_fields.items():
                if key not in ("id", "submitted_at"):
                    candidate[key] = value

            vehicle_conflict = find_duplicate_vehicle_identity(candidate, exclude_id=res_id)
            if vehicle_conflict:
                return False

            conflict = find_duplicate_slot_booking(candidate, exclude_id=res_id)
            if conflict:
                return False

            if _normalize_value(r.get("status")) not in {"CANCELLED", "REJECTED"}:
                candidate["status"] = "pending_admin_approval"

            candidate["updated_at"] = datetime.now().isoformat()
            updated = True
            break

    if not updated or candidate is None:
        return False

    upsert_reservations([candidate])

    if _normalize_value(candidate.get("status")) == "PENDING_ADMIN_APPROVAL":
        try:
            from .admin_channel import enqueue_admin_request

            enqueue_admin_request(candidate, request_type="modification_approval")
        except Exception:
            pass

    return True


def update_reservation_status(res_id: str, status: str) -> bool:
    record = get_reservation_by_id(res_id)
    if record is None:
        return False

    current_status = _normalize_value(record.get("status"))
    target_status = _normalize_value(status)

    if current_status == "CANCELLATION_ACCEPTED_BY_ADMIN" and target_status != current_status:
        return False

    if current_status == "CANCELLED" and target_status not in {
        "CANCELLED",
        "CANCELLATION_ACCEPTED_BY_ADMIN",
    }:
        return False

    record["status"] = status
    record["updated_at"] = datetime.now().isoformat()
    upsert_reservations([record])
    return True


def cancel_reservation(res_id: str, car_number: str | None = None) -> tuple[bool, str]:
    record = get_reservation_by_id(res_id)
    if record is None:
        return False, "No reservation found for the provided ID."

    if car_number and _normalize_value(record.get("car_number")) != _normalize_value(car_number):
        return False, "Vehicle registration does not match this reservation ID."

    if _is_cancelled(record):
        return False, "This reservation is already cancelled."

    record["status"] = "cancelled"
    record["updated_at"] = datetime.now().isoformat()
    upsert_reservations([record])

    try:
        from .admin_channel import enqueue_admin_request

        enqueue_admin_request(record, request_type="cancellation")
    except Exception:
        pass

    return True, "Reservation cancelled successfully."
