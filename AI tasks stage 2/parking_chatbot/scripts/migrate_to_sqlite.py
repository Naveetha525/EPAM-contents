"""Migrate dynamic reservation/admin JSON and CSV data into SQLite."""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import storage_sqlite


DATA_DIR = PROJECT_ROOT / "data" / "reservations"
JSON_FILE = DATA_DIR / "reservations.json"
CSV_FILE = DATA_DIR / "reservations.csv"
ADMIN_QUEUE_FILE = DATA_DIR / "admin_queue.json"
ADMIN_DECISIONS_FILE = DATA_DIR / "admin_decisions.json"


def _sqlite_path() -> Path:
    configured = os.getenv("STORAGE_SQLITE_PATH", "").strip()
    if configured:
        return Path(configured)
    return DATA_DIR / "reservations.db"


def _load_json_list(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return payload if isinstance(payload, list) else []


def _load_reservations() -> List[Dict[str, Any]]:
    records = _load_json_list(JSON_FILE)
    if records:
        return records

    if not CSV_FILE.exists():
        return []

    with open(CSV_FILE, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [dict(row) for row in reader]


def _normalize_reservations(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    for record in records:
        item = dict(record)
        item.setdefault("surname", "")
        item.setdefault("parking_slot", "")
        item.setdefault("status", "pending_admin_approval")

        for numeric_key in ("price", "cancellation_fee"):
            if item.get(numeric_key) in (None, ""):
                continue
            try:
                item[numeric_key] = float(item[numeric_key])
            except (TypeError, ValueError):
                item[numeric_key] = 0.0

        normalized.append(item)
    return normalized


def main() -> int:
    db_path = _sqlite_path()
    storage_sqlite.ensure_schema(db_path)

    reservations = _normalize_reservations(_load_reservations())
    admin_queue = _load_json_list(ADMIN_QUEUE_FILE)
    admin_decisions = _load_json_list(ADMIN_DECISIONS_FILE)

    # Full-table replacement keeps migration idempotent for repeated runs.
    storage_sqlite.replace_reservations(db_path, reservations)
    storage_sqlite.replace_admin_queue(db_path, admin_queue)
    storage_sqlite.replace_admin_decisions(db_path, admin_decisions)

    print(f"SQLite migration complete: {db_path}")
    print(f"Reservations migrated: {len(reservations)}")
    print(f"Admin queue migrated: {len(admin_queue)}")
    print(f"Admin decisions migrated: {len(admin_decisions)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
