"""SQLite backend compatibility and migration tests."""

from __future__ import annotations

from pathlib import Path

import src.admin_channel as admin_channel
import src.storage as storage
import src.storage_sqlite as storage_sqlite
from scripts import migrate_storage_to_sqlite as migrator


def _use_sqlite(monkeypatch, tmp_path: Path) -> Path:
    sqlite_path = tmp_path / "reservations.db"
    monkeypatch.setenv("STORAGE_BACKEND", "sqlite")
    monkeypatch.setenv("STORAGE_SQLITE_PATH", str(sqlite_path))
    return sqlite_path


def _sample_reservation(**overrides):
    base = {
        "name": "John",
        "surname": "Doe",
        "car_number": "ABC123",
        "vehicle_type": "Standard Vehicle",
        "zone": "Zone A - Ground Floor (Standard)",
        "parking_slot": "A-01",
        "start_date": "2026-06-01",
        "start_time": "09:00",
        "end_date": "2026-06-01",
        "end_time": "18:00",
        "status": "pending_admin_approval",
    }
    base.update(overrides)
    return base


def test_sqlite_backend_rejects_duplicate_slot_and_persists(monkeypatch, tmp_path):
    _use_sqlite(monkeypatch, tmp_path)

    first_id = storage.save_reservation(_sample_reservation())
    assert first_id == "RES-0001"

    try:
        storage.save_reservation(_sample_reservation(car_number="XYZ987"))
    except ValueError as exc:
        assert "already booked" in str(exc)
    else:
        raise AssertionError("Expected duplicate slot booking to be rejected")

    rows = storage.load_reservations()
    assert len(rows) == 1
    assert rows[0]["id"] == "RES-0001"


def test_sqlite_backend_preserves_cancellation_status_rules(monkeypatch, tmp_path):
    _use_sqlite(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())
    ok, _ = storage.cancel_reservation(res_id, "ABC123")
    assert ok is True

    updated = storage.update_reservation_status(res_id, "confirmed")
    assert updated is False

    accepted = storage.update_reservation_status(res_id, "cancellation_accepted_by_admin")
    assert accepted is True

    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["status"] == "cancellation_accepted_by_admin"


def test_sqlite_admin_queue_and_decision_log(monkeypatch, tmp_path):
    _use_sqlite(monkeypatch, tmp_path)

    admin_channel.enqueue_admin_request(
        {
            "id": "RES-0010",
            "name": "Jane",
            "surname": "Smith",
            "car_number": "TN09XY1234",
            "vehicle_type": "SUV / Large Vehicle",
            "zone": "Zone B",
            "parking_slot": "B-01",
            "start_date": "2026-06-01",
            "start_time": "10:00",
            "end_date": "2026-06-01",
            "end_time": "19:00",
            "status": "pending_admin_approval",
        },
        request_type="approval",
    )

    pending = admin_channel.load_admin_queue(status="pending")
    assert len(pending) == 1

    admin_channel.mark_admin_request_processed("RES-0010", "approve", "Looks good")
    all_rows = admin_channel.load_admin_queue()
    assert all_rows[0]["status"] == "processed"
    assert all_rows[0]["decision"] == "approve"

    admin_channel.append_admin_decision_log({"reservation_id": "RES-0010", "decision": "approve"})
    logs = admin_channel._read_json(admin_channel.ADMIN_DECISIONS_FILE)
    assert len(logs) == 1
    assert logs[0]["reservation_id"] == "RES-0010"


def test_sqlite_migration_script_is_idempotent(monkeypatch, tmp_path):
    sqlite_path = _use_sqlite(monkeypatch, tmp_path)

    data_dir = tmp_path / "data" / "reservations"
    data_dir.mkdir(parents=True, exist_ok=True)

    reservations_json = data_dir / "reservations.json"
    reservations_csv = data_dir / "reservations.csv"
    admin_queue = data_dir / "admin_queue.json"
    admin_decisions = data_dir / "admin_decisions.json"

    reservations_json.write_text(
        """
[
  {
    "id": "RES-0001",
    "name": "John",
    "surname": "Doe",
    "car_number": "ABC123",
    "vehicle_type": "Standard Vehicle",
    "zone": "Zone A",
    "parking_slot": "A-01",
    "start_date": "2026-06-01",
    "start_time": "09:00",
    "end_date": "2026-06-01",
    "end_time": "18:00",
    "status": "pending_admin_approval"
  }
]
        """.strip(),
        encoding="utf-8",
    )
    reservations_csv.write_text(
        "id,name,surname,car_number,vehicle_type,zone,parking_slot,price,start_date,start_time,end_date,end_time,submitted_at,status\n"
        "RES-0001,John,Doe,ABC123,Standard Vehicle,Zone A,A-01,0.0,2026-06-01,09:00,2026-06-01,18:00,2026-06-01T08:00:00,pending_admin_approval\n",
        encoding="utf-8",
    )
    admin_queue.write_text(
        """
[
  {
    "reservation_id": "RES-0001",
    "request_type": "approval",
    "status": "pending",
    "queued_at": "2026-06-01T08:00:00",
    "reservation_snapshot": {"id": "RES-0001"},
    "admin_message": "Review"
  }
]
        """.strip(),
        encoding="utf-8",
    )
    admin_decisions.write_text(
        """
[
  {
    "reservation_id": "RES-0001",
    "decision": "approve",
    "target_status": "confirmed",
    "reason": "ok",
    "reviewed_at": "2026-06-01T09:00:00"
  }
]
        """.strip(),
        encoding="utf-8",
    )

    monkeypatch.setattr(migrator, "DATA_DIR", data_dir)
    monkeypatch.setattr(migrator, "JSON_FILE", reservations_json)
    monkeypatch.setattr(migrator, "CSV_FILE", reservations_csv)
    monkeypatch.setattr(migrator, "ADMIN_QUEUE_FILE", admin_queue)
    monkeypatch.setattr(migrator, "ADMIN_DECISIONS_FILE", admin_decisions)

    migrator.main()
    migrator.main()

    reservations = storage_sqlite.load_reservations(sqlite_path)
    assert len(reservations) == 1
    assert reservations[0]["id"] == "RES-0001"

    queue_rows = admin_channel.load_admin_queue()
    assert len(queue_rows) == 1

    decision_rows = admin_channel._read_json(admin_channel.ADMIN_DECISIONS_FILE)
    assert len(decision_rows) == 1
