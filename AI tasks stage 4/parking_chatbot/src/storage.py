# -*- coding: utf-8 -*-
"""
Reservation storage module - persists confirmed reservations to JSON and CSV files.
"""

import json
import csv
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

STORAGE_DIR = Path(__file__).parent.parent / "data" / "reservations"
JSON_FILE = STORAGE_DIR / "reservations.json"
CSV_FILE = STORAGE_DIR / "reservations.csv"

CSV_FIELDS = [
    "id", "name", "surname", "car_number", "vehicle_type",
    "zone", "parking_slot", "price", "start_date", "start_time",
    "end_date", "end_time", "submitted_at", "status",
]


def _storage_backend() -> str:
    return os.getenv("STORAGE_BACKEND", "file").strip().lower() or "file"


def _use_sqlite_backend() -> bool:
    return _storage_backend() == "sqlite"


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


def find_duplicate_slot_booking(
    reservation_dict: Dict[str, Any],
    exclude_id: str | None = None,
) -> Dict[str, Any] | None:
    """
    Return an existing conflicting reservation if same zone, slot, and duration are found.
    Cancelled reservations are ignored.
    """
    if _use_sqlite_backend():
        from . import storage_sqlite

        return storage_sqlite.find_duplicate_slot_booking(reservation_dict, exclude_id=exclude_id)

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
    """
    Return an existing conflicting reservation if same vehicle type and registration are found.
    Cancelled reservations are ignored.
    """
    if _use_sqlite_backend():
        from . import storage_sqlite

        return storage_sqlite.find_duplicate_vehicle_identity(reservation_dict, exclude_id=exclude_id)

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


def _ensure_storage():
    """Create storage directory and files if they don't exist."""
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    if not JSON_FILE.exists():
        JSON_FILE.write_text("[]", encoding="utf-8")
    if not CSV_FILE.exists():
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
        return

    # Migrate older CSV headers to keep schema consistent.
    with open(CSV_FILE, "r", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, [])

    if header != CSV_FIELDS:
        try:
            records = json.loads(JSON_FILE.read_text(encoding="utf-8"))
            if not isinstance(records, list):
                records = []
        except (json.JSONDecodeError, FileNotFoundError):
            records = []

        for record in records:
            record.setdefault("surname", "")
            record.setdefault("parking_slot", "")
            record.setdefault("price", 0.0)

        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)


def _next_id(records: List[Dict]) -> str:
    """Generate a sequential reservation ID."""
    if not records:
        return "RES-0001"
    last = records[-1].get("id", "RES-0000")
    try:
        num = int(last.split("-")[1]) + 1
    except (IndexError, ValueError):
        num = len(records) + 1
    return f"RES-{num:04d}"


def save_reservation(reservation_dict: Dict[str, Any]) -> str:
    """
    Save a confirmed reservation to both JSON and CSV.
    Returns the assigned reservation ID.
    """
    if _use_sqlite_backend():
        from . import storage_sqlite

        return storage_sqlite.save_reservation(reservation_dict)

    _ensure_storage()

    # Load existing records
    try:
        records = json.loads(JSON_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, FileNotFoundError):
        records = []

    # Validate exact duplicate slot booking before assigning ID.
    vehicle_conflict = find_duplicate_vehicle_identity(reservation_dict)
    if vehicle_conflict:
        raise ValueError(
            "A reservation with the same vehicle registration and vehicle type already exists "
            f"(Reservation ID: {vehicle_conflict.get('id', 'N/A')})."
        )

    # Validate exact duplicate slot booking before assigning ID.
    conflict = find_duplicate_slot_booking(reservation_dict)
    if conflict:
        raise ValueError(
            "This parking slot is already booked for the requested duration "
            f"(Reservation ID: {conflict.get('id', 'N/A')})."
        )

    # Assign ID and timestamp
    res_id = _next_id(records)
    reservation_dict["id"] = res_id
    reservation_dict.setdefault("surname", "")
    reservation_dict.setdefault("submitted_at", datetime.now().isoformat())
    reservation_dict.setdefault("status", "pending_admin_approval")

    # Save to JSON
    records.append(reservation_dict)
    JSON_FILE.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # Append to CSV
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writerow(reservation_dict)

    # Escalate newly submitted reservation to admin channel.
    try:
        from .admin_channel import enqueue_admin_request
        enqueue_admin_request(reservation_dict, request_type="approval")
    except Exception:
        # Do not block customer flow if admin channel is temporarily unavailable.
        pass

    return res_id


def load_reservations() -> List[Dict[str, Any]]:
    """Load all saved reservations from JSON file."""
    if _use_sqlite_backend():
        from . import storage_sqlite

        return storage_sqlite.load_reservations()

    _ensure_storage()
    try:
        records = json.loads(JSON_FILE.read_text(encoding="utf-8"))
        return records if isinstance(records, list) else []
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def get_reservation_by_id(res_id: str) -> Dict[str, Any] | None:
    """Find a single reservation by its ID."""
    if _use_sqlite_backend():
        from . import storage_sqlite

        return storage_sqlite.get_reservation_by_id(res_id)

    for r in load_reservations():
        if r.get("id") == res_id:
            return r
    return None


def update_reservation(res_id: str, updated_fields: Dict[str, Any]) -> bool:
    """Update modifiable fields of an existing reservation."""
    if _use_sqlite_backend():
        from . import storage_sqlite

        return storage_sqlite.update_reservation(res_id, updated_fields)

    _ensure_storage()
    try:
        records = json.loads(JSON_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, FileNotFoundError):
        return False

    updated = False
    candidate = None
    for r in records:
        if r.get("id") == res_id:
            candidate = {**r}
            for key, value in updated_fields.items():
                if key not in ("id", "submitted_at"):  # protect immutable fields
                    candidate[key] = value

            vehicle_conflict = find_duplicate_vehicle_identity(candidate, exclude_id=res_id)
            if vehicle_conflict:
                return False

            conflict = find_duplicate_slot_booking(candidate, exclude_id=res_id)
            if conflict:
                return False

            # Any modification should go through admin review again,
            # except records already finalized as cancelled/rejected.
            if _normalize_value(r.get("status")) not in {"CANCELLED", "REJECTED"}:
                candidate["status"] = "pending_admin_approval"

            r.update(candidate)
            r["updated_at"] = datetime.now().isoformat()
            updated = True
            break

    if updated:
        JSON_FILE.write_text(
            json.dumps(records, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        # Rewrite CSV
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)

        if candidate and _normalize_value(candidate.get("status")) == "PENDING_ADMIN_APPROVAL":
            try:
                from .admin_channel import enqueue_admin_request
                enqueue_admin_request(candidate, request_type="modification_approval")
            except Exception:
                pass

    return updated


def update_reservation_status(res_id: str, status: str) -> bool:
    """Update the status of a reservation (e.g., confirmed / rejected)."""
    if _use_sqlite_backend():
        from . import storage_sqlite

        return storage_sqlite.update_reservation_status(res_id, status)

    _ensure_storage()
    try:
        records = json.loads(JSON_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, FileNotFoundError):
        return False

    updated = False
    for r in records:
        if r.get("id") == res_id:
            current_status = _normalize_value(r.get("status"))
            target_status = _normalize_value(status)

            if current_status == "CANCELLATION_ACCEPTED_BY_ADMIN" and target_status != current_status:
                return False

            if current_status == "CANCELLED" and target_status not in {
                "CANCELLED",
                "CANCELLATION_ACCEPTED_BY_ADMIN",
            }:
                return False

            r["status"] = status
            r["updated_at"] = datetime.now().isoformat()
            updated = True
            break

    if updated:
        JSON_FILE.write_text(
            json.dumps(records, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        # Rewrite CSV
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)

    return updated


def cancel_reservation(res_id: str, car_number: str | None = None) -> tuple[bool, str]:
    """
    Cancel a reservation by ID.
    Optionally validate against vehicle registration to prevent accidental cancellation.
    """
    if _use_sqlite_backend():
        from . import storage_sqlite

        return storage_sqlite.cancel_reservation(res_id, car_number=car_number)

    _ensure_storage()
    try:
        records = json.loads(JSON_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, FileNotFoundError):
        return False, "Reservation storage is not available right now."

    for r in records:
        if _normalize_value(r.get("id")) != _normalize_value(res_id):
            continue

        if car_number and _normalize_value(r.get("car_number")) != _normalize_value(car_number):
            return False, "Vehicle registration does not match this reservation ID."

        if _is_cancelled(r):
            return False, "This reservation is already cancelled."

        r["status"] = "cancelled"
        r["updated_at"] = datetime.now().isoformat()

        JSON_FILE.write_text(
            json.dumps(records, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)

        try:
            from .admin_channel import enqueue_admin_request
            enqueue_admin_request(r, request_type="cancellation")
        except Exception:
            pass

        return True, "Reservation cancelled successfully."

    return False, "No reservation found for the provided ID."
