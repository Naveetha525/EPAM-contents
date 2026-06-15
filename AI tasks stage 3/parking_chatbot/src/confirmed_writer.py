"""
Stage 3 reservation recording module.

Writes admin-approved reservations to a text file using the required format:
Name | Car Number | Reservation Period | Approval Time
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any, Dict


STORAGE_DIR = Path(__file__).parent.parent / "data" / "reservations"
CONFIRMED_FILE = STORAGE_DIR / "confirmed_reservations.txt"
CONFIRMED_INDEX_FILE = STORAGE_DIR / "confirmed_reservations_index.json"

_WRITE_LOCK = Lock()


def _ensure_files() -> None:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIRMED_FILE.exists():
        CONFIRMED_FILE.write_text("", encoding="utf-8")
    if not CONFIRMED_INDEX_FILE.exists():
        CONFIRMED_INDEX_FILE.write_text("{}", encoding="utf-8")


def _sanitize_text(value: Any) -> str:
    text = str(value or "").strip()
    # Prevent delimiter/newline injection in log records.
    text = re.sub(r"[\r\n|]+", " ", text)
    return re.sub(r"\s+", " ", text)


def _reservation_period(reservation: Dict[str, Any]) -> str:
    start_date = _sanitize_text(reservation.get("start_date"))
    start_time = _sanitize_text(reservation.get("start_time"))
    end_date = _sanitize_text(reservation.get("end_date"))
    end_time = _sanitize_text(reservation.get("end_time"))
    return f"{start_date} {start_time} to {end_date} {end_time}".strip()


def _display_name(reservation: Dict[str, Any]) -> str:
    first = _sanitize_text(reservation.get("name"))
    surname = _sanitize_text(reservation.get("surname"))
    full = f"{first} {surname}".strip()
    return full or "N/A"


def build_confirmed_entry(reservation: Dict[str, Any], approval_time: str | None = None) -> str:
    """Build a Stage 3 text-file record line."""
    approved_at = _sanitize_text(approval_time or datetime.now().isoformat())
    return (
        f"{_display_name(reservation)} | "
        f"{_sanitize_text(reservation.get('car_number', 'N/A'))} | "
        f"{_reservation_period(reservation)} | "
        f"{approved_at}"
    )


def _read_index() -> Dict[str, str]:
    _ensure_files()
    try:
        payload = json.loads(CONFIRMED_INDEX_FILE.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def append_confirmed_reservation(reservation: Dict[str, Any], approval_time: str | None = None) -> Dict[str, Any]:
    """
    Append a confirmed reservation to text storage exactly once per reservation ID.
    Returns metadata about whether a new line was written.
    """
    reservation_id = _sanitize_text(reservation.get("id"))
    if not reservation_id:
        raise ValueError("Reservation ID is required for confirmed reservation recording.")

    entry = build_confirmed_entry(reservation, approval_time=approval_time)

    with _WRITE_LOCK:
        index = _read_index()
        if reservation_id in index:
            return {"written": False, "reservation_id": reservation_id, "entry": entry}

        with open(CONFIRMED_FILE, "a", encoding="utf-8") as f:
            f.write(entry + "\n")

        index[reservation_id] = _sanitize_text(approval_time or datetime.now().isoformat())
        CONFIRMED_INDEX_FILE.write_text(
            json.dumps(index, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    return {"written": True, "reservation_id": reservation_id, "entry": entry}