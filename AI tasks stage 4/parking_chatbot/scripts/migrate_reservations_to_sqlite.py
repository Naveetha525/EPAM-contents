"""Migrate dynamic reservation data from JSON/CSV files to SQLite (idempotent)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.storage_sqlite import ensure_schema, upsert_reservations


def _read_json_records(json_path: Path) -> List[Dict[str, Any]]:
    if not json_path.exists():
        return []
    try:
        payload = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return payload if isinstance(payload, list) else []


def _read_csv_records(csv_path: Path) -> List[Dict[str, Any]]:
    if not csv_path.exists():
        return []
    with open(csv_path, "r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return [dict(row) for row in reader]


def _merge_records(
    json_records: List[Dict[str, Any]],
    csv_records: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    merged: Dict[str, Dict[str, Any]] = {}
    for record in csv_records:
        record_id = str(record.get("id", "")).strip()
        if not record_id:
            continue
        merged[record_id] = record

    for record in json_records:
        record_id = str(record.get("id", "")).strip()
        if not record_id:
            continue
        merged[record_id] = record

    return list(merged.values())


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Migrate reservation JSON/CSV data to SQLite")
    parser.add_argument(
        "--storage-dir",
        default="data/reservations",
        help="Path to reservations folder that contains reservations.json/reservations.csv",
    )
    parser.add_argument(
        "--sqlite-path",
        default="",
        help="Optional explicit SQLite file path. Defaults to reservations/reservations.db",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    storage_dir = Path(args.storage_dir)
    json_path = storage_dir / "reservations.json"
    csv_path = storage_dir / "reservations.csv"

    if args.sqlite_path:
        os.environ["STORAGE_SQLITE_PATH"] = str(Path(args.sqlite_path))
    else:
        os.environ.setdefault("STORAGE_SQLITE_PATH", str(storage_dir / "reservations.db"))

    ensure_schema()

    json_records = _read_json_records(json_path)
    csv_records = _read_csv_records(csv_path)
    merged_records = _merge_records(json_records=json_records, csv_records=csv_records)

    affected = upsert_reservations(merged_records)

    print(
        json.dumps(
            {
                "status": "ok",
                "source_json": str(json_path),
                "source_csv": str(csv_path),
                "target_sqlite": os.environ.get("STORAGE_SQLITE_PATH", ""),
                "records_discovered": len(merged_records),
                "rows_upserted": affected,
                "idempotent": True,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
