"""Compatibility tests for SQLite dynamic storage backend."""

from pathlib import Path

import src.storage as storage


def _configure_sqlite_backend(monkeypatch, tmp_path: Path):
    db_path = tmp_path / "reservations.db"
    monkeypatch.setenv("STORAGE_BACKEND", "sqlite")
    monkeypatch.setenv("STORAGE_SQLITE_PATH", str(db_path))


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


def test_sqlite_save_and_get_reservation(monkeypatch, tmp_path):
    _configure_sqlite_backend(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())
    assert res_id.startswith("RES-")

    saved = storage.get_reservation_by_id(res_id)
    assert saved is not None
    assert saved["car_number"] == "ABC123"


def test_sqlite_duplicate_slot_rejected(monkeypatch, tmp_path):
    _configure_sqlite_backend(monkeypatch, tmp_path)

    storage.save_reservation(_sample_reservation())

    try:
        storage.save_reservation(_sample_reservation(car_number="ZZZ999"))
    except ValueError as exc:
        assert "already booked" in str(exc)
    else:
        raise AssertionError("Expected duplicate slot booking to be rejected")


def test_sqlite_cancel_reservation_updates_status(monkeypatch, tmp_path):
    _configure_sqlite_backend(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())
    ok, message = storage.cancel_reservation(res_id, "ABC123")
    assert ok is True
    assert "cancelled" in message.lower()

    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["status"] == "cancelled"
    assert record["cancelled_by"] == "user"
