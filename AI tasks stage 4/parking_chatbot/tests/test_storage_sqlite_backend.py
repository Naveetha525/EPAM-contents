"""SQLite backend compatibility tests for reservation storage API."""

from pathlib import Path

import src.storage as storage


def _configure_sqlite_backend(monkeypatch, tmp_path: Path):
    db_path = tmp_path / "reservations" / "reservations.db"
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


def test_sqlite_save_and_get(monkeypatch, tmp_path):
    _configure_sqlite_backend(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())
    record = storage.get_reservation_by_id(res_id)

    assert record is not None
    assert record["id"] == res_id
    assert record["car_number"] == "ABC123"


def test_sqlite_duplicate_slot_rejected(monkeypatch, tmp_path):
    _configure_sqlite_backend(monkeypatch, tmp_path)

    storage.save_reservation(_sample_reservation(parking_slot="A-03", car_number="CAR001"))

    try:
        storage.save_reservation(_sample_reservation(parking_slot="A-03", car_number="CAR002"))
    except ValueError as exc:
        assert "already booked" in str(exc)
    else:
        raise AssertionError("Expected duplicate slot booking to be rejected")


def test_sqlite_cancel_and_status_transition_rules(monkeypatch, tmp_path):
    _configure_sqlite_backend(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())

    ok, _ = storage.cancel_reservation(res_id, "ABC123")
    assert ok is True

    assert storage.update_reservation_status(res_id, "confirmed") is False
    assert storage.update_reservation_status(res_id, "cancellation_accepted_by_admin") is True


def test_sqlite_update_sets_pending_admin_approval(monkeypatch, tmp_path):
    _configure_sqlite_backend(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation(status="confirmed", parking_slot="A-04"))
    updated = storage.update_reservation(res_id, {"zone": "Zone B - First Floor (Standard)"})

    assert updated is True

    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["status"] == "pending_admin_approval"
