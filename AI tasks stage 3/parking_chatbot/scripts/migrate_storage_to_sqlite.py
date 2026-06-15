"""
Migrate dynamic reservation/admin data from JSON/CSV files to SQLite.

Idempotent behavior: existing rows with the same natural keys are ignored.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).parent.parent))

from src import admin_channel_sqlite, storage_sqlite

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "reservations"
JSON_FILE = DATA_DIR / "reservations.json"
CSV_FILE = DATA_DIR / "reservations.csv"
ADMIN_QUEUE_FILE = DATA_DIR / "admin_queue.json"
ADMIN_DECISIONS_FILE = DATA_DIR / "admin_decisions.json"


def _load_json_list(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, list) else []
    except json.JSONDecodeError:
        return []


def _load_csv_rows(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, "r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return [dict(row) for row in reader]


def migrate_reservations() -> int:
    json_rows = _load_json_list(JSON_FILE)
    csv_rows = _load_csv_rows(CSV_FILE)

    by_id: Dict[str, Dict[str, Any]] = {}
    for row in csv_rows:
        row_id = str(row.get("id", "")).strip()
        if row_id:
            by_id[row_id] = row

    for row in json_rows:
        row_id = str(row.get("id", "")).strip()
        if not row_id:
            continue
        merged = by_id.get(row_id, {}).copy()
        merged.update(row)
        by_id[row_id] = merged

    migrated = 0
    for row_id in sorted(by_id.keys()):
        payload = by_id[row_id]
        payload.setdefault("id", row_id)
        payload.setdefault("surname", "")
        payload.setdefault("price", 0.0)
        storage_sqlite.insert_reservation(payload, ignore_existing=True)
        migrated += 1
    return migrated


def migrate_admin_queue() -> int:
    items = _load_json_list(ADMIN_QUEUE_FILE)
    migrated = 0
    for item in items:
        admin_channel_sqlite.append_queue_item(item, ignore_existing=True)
        migrated += 1
    return migrated


def migrate_admin_decisions() -> int:
    items = _load_json_list(ADMIN_DECISIONS_FILE)
    migrated = 0
    for item in items:
        admin_channel_sqlite.append_decision_event(item, ignore_existing=True)
        migrated += 1
    return migrated


def main() -> None:
    sqlite_path = storage_sqlite.get_sqlite_path()
    storage_sqlite.ensure_schema(sqlite_path)
    admin_channel_sqlite.ensure_schema(sqlite_path)

    migrated_reservations = migrate_reservations()
    migrated_queue = migrate_admin_queue()
    migrated_decisions = migrate_admin_decisions()

    print(f"SQLite path: {sqlite_path}")
    print(f"Reservations migrated (processed): {migrated_reservations}")
    print(f"Admin queue migrated (processed): {migrated_queue}")
    print(f"Admin decisions migrated (processed): {migrated_decisions}")
    print("Migration completed. Re-running this script is safe (idempotent).")


if __name__ == "__main__":
    # Allow one-shot path override from shell if callers prefer explicit configuration.
    os.environ.setdefault("STORAGE_BACKEND", "sqlite")
    main()
