"""Migrate dynamic reservation data from JSON/CSV file storage to SQLite."""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src import storage_sqlite
from src.storage import JSON_FILE, SQLITE_DB_FILE


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate reservation records from JSON to SQLite")
    parser.add_argument(
        "--json-path",
        default=str(JSON_FILE),
        help="Path to reservations JSON file",
    )
    parser.add_argument(
        "--db-path",
        default=str(SQLITE_DB_FILE),
        help="Path to SQLite database file",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Delete destination DB file before migration",
    )
    args = parser.parse_args()

    json_path = Path(args.json_path)
    db_path = Path(args.db_path)

    if not json_path.exists():
        print(f"Source file not found: {json_path}")
        return 1

    if args.overwrite and db_path.exists():
        db_path.unlink()

    try:
        payload = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON input: {exc}")
        return 1

    if not isinstance(payload, list):
        print("Expected source JSON to contain a list of reservations.")
        return 1

    imported = storage_sqlite.upsert_reservations(payload, str(db_path))
    print(f"Migration completed. Imported or updated {imported} records.")
    print(f"SQLite DB path: {db_path.resolve()}")
    print("To enable SQLite backend:")
    print("  setx STORAGE_BACKEND sqlite")
    print(f"  setx STORAGE_SQLITE_PATH \"{db_path.resolve()}\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
