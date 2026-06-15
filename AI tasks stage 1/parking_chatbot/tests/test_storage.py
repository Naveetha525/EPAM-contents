"""
Tests for reservation storage conflict detection and cancellation support.
"""

from pathlib import Path

import src.storage as storage


def _configure_temp_storage(monkeypatch, tmp_path: Path):
    storage_dir = tmp_path / "reservations"
    monkeypatch.setattr(storage, "STORAGE_DIR", storage_dir)
    monkeypatch.setattr(storage, "JSON_FILE", storage_dir / "reservations.json")
    monkeypatch.setattr(storage, "CSV_FILE", storage_dir / "reservations.csv")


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


def test_save_reservation_rejects_duplicate_slot_and_duration(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    storage.save_reservation(_sample_reservation())

    try:
        storage.save_reservation(_sample_reservation(car_number="XYZ987"))
    except ValueError as exc:
        assert "already booked" in str(exc)
    else:
        raise AssertionError("Expected duplicate slot booking to be rejected")


def test_cancel_reservation_updates_status(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())

    ok, message = storage.cancel_reservation(res_id, "ABC123")
    assert ok is True
    assert "cancelled" in message.lower()
    assert "fee" in message.lower()

    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["status"] == "cancelled"
    assert record["cancelled_by"] == "user"
    assert "cancellation_fee" in record
    assert "cancellation_fee_reason" in record


def test_cancel_reservation_with_wrong_car_number_fails(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())

    ok, message = storage.cancel_reservation(res_id, "WRONG123")
    assert ok is False
    assert "does not match" in message.lower()


def test_delete_reservation_removes_record(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    keep_id = storage.save_reservation(_sample_reservation(car_number="KEEP001", parking_slot="A-02"))
    delete_id = storage.save_reservation(_sample_reservation(car_number="DEL001", parking_slot="A-03"))

    ok, message = storage.delete_reservation(delete_id)
    assert ok is True
    assert "deleted" in message.lower()

    assert storage.get_reservation_by_id(delete_id) is None
    assert storage.get_reservation_by_id(keep_id) is not None


def test_delete_reservation_unknown_id_fails(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    storage.save_reservation(_sample_reservation())
    ok, message = storage.delete_reservation("RES-9999")
    assert ok is False
    assert "no reservation found" in message.lower()


def test_update_reservation_rejects_conflicting_slot_and_duration(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    first_id = storage.save_reservation(_sample_reservation(parking_slot="A-01", car_number="CAR001"))
    second_id = storage.save_reservation(_sample_reservation(parking_slot="A-02", car_number="CAR002"))

    updated = storage.update_reservation(second_id, {"parking_slot": "A-01"})
    assert updated is False

    second = storage.get_reservation_by_id(second_id)
    assert second is not None
    assert second["parking_slot"] == "A-02"
    assert first_id != second_id


def test_save_reservation_rejects_duplicate_vehicle_identity(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    storage.save_reservation(_sample_reservation(car_number="TN09AB1234", vehicle_type="Standard Vehicle"))

    try:
        storage.save_reservation(
            _sample_reservation(
                car_number="TN09AB1234",
                vehicle_type="Standard Vehicle",
                parking_slot="A-03",
            )
        )
    except ValueError as exc:
        assert "vehicle registration" in str(exc).lower()
    else:
        raise AssertionError("Expected duplicate vehicle identity to be rejected")


def test_update_reservation_rejects_duplicate_vehicle_identity(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    first_id = storage.save_reservation(
        _sample_reservation(car_number="TN09AB1234", vehicle_type="Standard Vehicle", parking_slot="A-01")
    )
    second_id = storage.save_reservation(
        _sample_reservation(car_number="TN09XY9876", vehicle_type="SUV / Large Vehicle", parking_slot="A-02")
    )

    updated = storage.update_reservation(
        second_id,
        {
            "car_number": "TN09AB1234",
            "vehicle_type": "Standard Vehicle",
        },
    )
    assert updated is False

    second = storage.get_reservation_by_id(second_id)
    assert second is not None
    assert second["car_number"] == "TN09XY9876"
    assert first_id != second_id


def test_update_reservation_resets_status_to_pending_admin_approval(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation(status="confirmed"))
    updated = storage.update_reservation(res_id, {"zone": "Zone B - First Floor (Standard)"})

    assert updated is True
    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["status"] == "pending_admin_approval"


def test_cancelled_reservation_cannot_be_confirmed(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())
    ok, _ = storage.cancel_reservation(res_id, "ABC123")
    assert ok is True

    updated = storage.update_reservation_status(res_id, "confirmed")
    assert updated is False

    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["status"] == "cancelled"


def test_cancelled_reservation_can_be_marked_cancellation_accepted(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())
    ok, _ = storage.cancel_reservation(res_id, "ABC123")
    assert ok is True

    updated = storage.update_reservation_status(res_id, "cancellation_accepted_by_admin")
    assert updated is True

    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["status"] == "cancellation_accepted_by_admin"


def test_admin_status_cancelled_does_not_apply_user_cancellation_fee(monkeypatch, tmp_path):
    _configure_temp_storage(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation(status="confirmed"))
    updated = storage.update_reservation_status(res_id, "cancelled")
    assert updated is True

    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["status"] == "cancelled"
    assert "cancelled_by" not in record
    assert "cancellation_fee" not in record
