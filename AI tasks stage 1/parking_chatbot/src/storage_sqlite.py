"""SQLite-backed reservation storage for dynamic data persistence."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

CANCELLATION_WINDOW_HOURS = 2
LATE_CANCELLATION_FEE_RATE = 0.5


SCHEMA_SQL = """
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
);
CREATE INDEX IF NOT EXISTS idx_reservations_status ON reservations(status);
CREATE INDEX IF NOT EXISTS idx_reservations_zone_slot ON reservations(zone, parking_slot);
"""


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


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_start_datetime(record: Dict[str, Any]) -> datetime | None:
    start_date = str(record.get("start_date", "")).strip()
    start_time = str(record.get("start_time", "")).strip()
    if not start_date or not start_time:
        return None

    time_parts = start_time.split(":")
    if len(time_parts) != 2:
        return None

    try:
        hour = int(time_parts[0])
        minute = int(time_parts[1])
        normalized_time = f"{hour:02d}:{minute:02d}"
        return datetime.strptime(f"{start_date} {normalized_time}", "%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return None


def calculate_user_cancellation_fee(record: Dict[str, Any], cancelled_at: datetime | None = None) -> tuple[float, str]:
    total_price = max(0.0, _safe_float(record.get("price"), 0.0))
    if total_price <= 0:
        return 0.0, "No fee applied (price unavailable)."

    start_dt = _parse_start_datetime(record)
    if start_dt is None:
        return 0.0, "No fee applied (start time unavailable)."

    now = cancelled_at or datetime.now()
    delta_hours = (start_dt - now).total_seconds() / 3600

    if delta_hours > CANCELLATION_WINDOW_HOURS:
        return 0.0, "No cancellation fee (cancelled more than 2 hours before start)."

    if delta_hours > 0:
        fee = round(total_price * LATE_CANCELLATION_FEE_RATE, 2)
        return fee, "50% cancellation fee (cancelled within 2 hours of start)."

    return round(total_price, 2), "100% cancellation fee (reservation start time already passed)."


def _connect(db_path: str):
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file))
    conn.row_factory = sqlite3.Row
    return conn


def ensure_schema(db_path: str) -> None:
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()


def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {k: v for k, v in dict(row).items() if v is not None}


def load_reservations(db_path: str) -> List[Dict[str, Any]]:
    ensure_schema(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM reservations ORDER BY CAST(SUBSTR(id, 5) AS INTEGER) ASC"
        ).fetchall()
    return [_row_to_dict(row) for row in rows]


def get_reservation_by_id(res_id: str, db_path: str) -> Dict[str, Any] | None:
    ensure_schema(db_path)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM reservations WHERE id = ?", (res_id,)).fetchone()
    return _row_to_dict(row) if row else None


def _next_id(db_path: str) -> str:
    ensure_schema(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT id FROM reservations ORDER BY CAST(SUBSTR(id, 5) AS INTEGER) DESC LIMIT 1"
        ).fetchone()
    if not row:
        return "RES-0001"
    try:
        num = int(str(row["id"]).split("-")[1]) + 1
    except (IndexError, ValueError, TypeError):
        num = 1
    return f"RES-{num:04d}"


def find_duplicate_slot_booking(
    reservation_dict: Dict[str, Any],
    db_path: str,
    exclude_id: str | None = None,
) -> Dict[str, Any] | None:
    zone = _normalize_value(reservation_dict.get("zone"))
    slot = _normalize_value(reservation_dict.get("parking_slot"))

    if not zone or not slot or slot in {"AUTO", "AUTO-ASSIGN", "AUTO ASSIGN"}:
        return None

    for record in load_reservations(db_path):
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
    db_path: str,
    exclude_id: str | None = None,
) -> Dict[str, Any] | None:
    car_number = _normalize_value(reservation_dict.get("car_number"))
    vehicle_type = _normalize_value(reservation_dict.get("vehicle_type"))

    if not car_number or not vehicle_type:
        return None

    for record in load_reservations(db_path):
        if exclude_id and _normalize_value(record.get("id")) == _normalize_value(exclude_id):
            continue
        if _is_cancelled(record):
            continue

        same_car = _normalize_value(record.get("car_number")) == car_number
        same_type = _normalize_value(record.get("vehicle_type")) == vehicle_type
        if same_car and same_type:
            return record
    return None


def save_reservation(reservation_dict: Dict[str, Any], db_path: str) -> str:
    ensure_schema(db_path)

    vehicle_conflict = find_duplicate_vehicle_identity(reservation_dict, db_path)
    if vehicle_conflict:
        raise ValueError(
            "A reservation with the same vehicle registration and vehicle type already exists "
            f"(Reservation ID: {vehicle_conflict.get('id', 'N/A')})."
        )

    conflict = find_duplicate_slot_booking(reservation_dict, db_path)
    if conflict:
        raise ValueError(
            "This parking slot is already booked for the requested duration "
            f"(Reservation ID: {conflict.get('id', 'N/A')})."
        )

    record = dict(reservation_dict)
    record["id"] = _next_id(db_path)
    record.setdefault("surname", "")
    record.setdefault("submitted_at", datetime.now().isoformat())
    record.setdefault("status", "pending_admin_approval")

    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO reservations (
                id, name, surname, car_number, vehicle_type, zone, parking_slot, price,
                start_date, start_time, end_date, end_time, submitted_at, status,
                cancelled_by, cancellation_fee, cancellation_fee_reason, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.get("id"),
                record.get("name"),
                record.get("surname"),
                record.get("car_number"),
                record.get("vehicle_type"),
                record.get("zone"),
                record.get("parking_slot"),
                _safe_float(record.get("price"), 0.0),
                record.get("start_date"),
                record.get("start_time"),
                record.get("end_date"),
                record.get("end_time"),
                record.get("submitted_at"),
                record.get("status"),
                record.get("cancelled_by"),
                _safe_float(record.get("cancellation_fee"), 0.0) if record.get("cancellation_fee") is not None else None,
                record.get("cancellation_fee_reason"),
                record.get("updated_at"),
            ),
        )
        conn.commit()

    try:
        from .admin_channel import enqueue_admin_request

        enqueue_admin_request(record, request_type="approval")
    except Exception:
        pass

    return str(record["id"])


def update_reservation(res_id: str, updated_fields: Dict[str, Any], db_path: str) -> bool:
    ensure_schema(db_path)
    current = get_reservation_by_id(res_id, db_path)
    if current is None:
        return False

    candidate = {**current}
    for key, value in updated_fields.items():
        if key not in ("id", "submitted_at"):
            candidate[key] = value

    vehicle_conflict = find_duplicate_vehicle_identity(candidate, db_path, exclude_id=res_id)
    if vehicle_conflict:
        return False

    conflict = find_duplicate_slot_booking(candidate, db_path, exclude_id=res_id)
    if conflict:
        return False

    if _normalize_value(current.get("status")) not in {"CANCELLED", "REJECTED"}:
        candidate["status"] = "pending_admin_approval"

    candidate["updated_at"] = datetime.now().isoformat()

    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE reservations
            SET name = ?, surname = ?, car_number = ?, vehicle_type = ?, zone = ?, parking_slot = ?,
                price = ?, start_date = ?, start_time = ?, end_date = ?, end_time = ?, submitted_at = ?,
                status = ?, cancelled_by = ?, cancellation_fee = ?, cancellation_fee_reason = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                candidate.get("name"),
                candidate.get("surname"),
                candidate.get("car_number"),
                candidate.get("vehicle_type"),
                candidate.get("zone"),
                candidate.get("parking_slot"),
                _safe_float(candidate.get("price"), 0.0),
                candidate.get("start_date"),
                candidate.get("start_time"),
                candidate.get("end_date"),
                candidate.get("end_time"),
                candidate.get("submitted_at"),
                candidate.get("status"),
                candidate.get("cancelled_by"),
                _safe_float(candidate.get("cancellation_fee"), 0.0) if candidate.get("cancellation_fee") is not None else None,
                candidate.get("cancellation_fee_reason"),
                candidate.get("updated_at"),
                res_id,
            ),
        )
        conn.commit()

    if _normalize_value(candidate.get("status")) == "PENDING_ADMIN_APPROVAL":
        try:
            from .admin_channel import enqueue_admin_request

            enqueue_admin_request(candidate, request_type="modification_approval")
        except Exception:
            pass

    return True


def update_reservation_status(res_id: str, status: str, db_path: str) -> bool:
    ensure_schema(db_path)
    current = get_reservation_by_id(res_id, db_path)
    if current is None:
        return False

    current_status = _normalize_value(current.get("status"))
    target_status = _normalize_value(status)

    if current_status == "CANCELLATION_ACCEPTED_BY_ADMIN" and target_status != current_status:
        return False

    if current_status == "CANCELLED" and target_status not in {
        "CANCELLED",
        "CANCELLATION_ACCEPTED_BY_ADMIN",
    }:
        return False

    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE reservations SET status = ?, updated_at = ? WHERE id = ?",
            (status, datetime.now().isoformat(), res_id),
        )
        conn.commit()
    return True


def delete_reservation(res_id: str, db_path: str) -> tuple[bool, str]:
    ensure_schema(db_path)
    current = get_reservation_by_id(res_id, db_path)
    if current is None:
        return False, "No reservation found for the provided ID."

    with _connect(db_path) as conn:
        conn.execute("DELETE FROM reservations WHERE id = ?", (res_id,))
        conn.commit()

    return True, "Reservation deleted permanently."


def cancel_reservation(res_id: str, db_path: str, car_number: str | None = None) -> tuple[bool, str]:
    ensure_schema(db_path)
    record = get_reservation_by_id(res_id, db_path)
    if record is None:
        return False, "No reservation found for the provided ID."

    if car_number and _normalize_value(record.get("car_number")) != _normalize_value(car_number):
        return False, "Vehicle registration does not match this reservation ID."

    if _is_cancelled(record):
        return False, "This reservation is already cancelled."

    cancellation_fee, fee_reason = calculate_user_cancellation_fee(record)

    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE reservations
            SET status = ?, cancelled_by = ?, cancellation_fee = ?, cancellation_fee_reason = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                "cancelled",
                "user",
                cancellation_fee,
                fee_reason,
                datetime.now().isoformat(),
                res_id,
            ),
        )
        conn.commit()

    updated = get_reservation_by_id(res_id, db_path) or {"id": res_id}
    try:
        from .admin_channel import enqueue_admin_request

        enqueue_admin_request(updated, request_type="cancellation")
    except Exception:
        pass

    fee_message = (
        f"Cancellation fee applied: Rs.{int(cancellation_fee):,}."
        if cancellation_fee > 0
        else "No cancellation fee applied."
    )
    return True, f"Reservation cancelled successfully. {fee_message}"


def upsert_reservations(records: List[Dict[str, Any]], db_path: str) -> int:
    ensure_schema(db_path)
    imported = 0
    with _connect(db_path) as conn:
        for record in records:
            if not isinstance(record, dict):
                continue
            res_id = str(record.get("id") or "").strip()
            if not res_id:
                continue

            conn.execute(
                """
                INSERT INTO reservations (
                    id, name, surname, car_number, vehicle_type, zone, parking_slot, price,
                    start_date, start_time, end_date, end_time, submitted_at, status,
                    cancelled_by, cancellation_fee, cancellation_fee_reason, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    surname = excluded.surname,
                    car_number = excluded.car_number,
                    vehicle_type = excluded.vehicle_type,
                    zone = excluded.zone,
                    parking_slot = excluded.parking_slot,
                    price = excluded.price,
                    start_date = excluded.start_date,
                    start_time = excluded.start_time,
                    end_date = excluded.end_date,
                    end_time = excluded.end_time,
                    submitted_at = excluded.submitted_at,
                    status = excluded.status,
                    cancelled_by = excluded.cancelled_by,
                    cancellation_fee = excluded.cancellation_fee,
                    cancellation_fee_reason = excluded.cancellation_fee_reason,
                    updated_at = excluded.updated_at
                """,
                (
                    res_id,
                    record.get("name"),
                    record.get("surname"),
                    record.get("car_number"),
                    record.get("vehicle_type"),
                    record.get("zone"),
                    record.get("parking_slot"),
                    _safe_float(record.get("price"), 0.0),
                    record.get("start_date"),
                    record.get("start_time"),
                    record.get("end_date"),
                    record.get("end_time"),
                    record.get("submitted_at"),
                    record.get("status"),
                    record.get("cancelled_by"),
                    _safe_float(record.get("cancellation_fee"), 0.0) if record.get("cancellation_fee") is not None else None,
                    record.get("cancellation_fee_reason"),
                    record.get("updated_at"),
                ),
            )
            imported += 1
        conn.commit()
    return imported
