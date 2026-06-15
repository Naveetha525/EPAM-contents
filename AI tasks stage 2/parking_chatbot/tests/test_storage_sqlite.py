"""SQLite backend compatibility tests for dynamic storage APIs."""

import src.admin_channel as admin_channel
import src.storage as storage
import src.storage_sqlite as storage_sqlite


def _enable_sqlite(monkeypatch, tmp_path):
    monkeypatch.setenv("STORAGE_BACKEND", "sqlite")
    monkeypatch.setenv("STORAGE_SQLITE_PATH", str(tmp_path / "reservations.db"))


def _sample_reservation(**overrides):
    payload = {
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
    payload.update(overrides)
    return payload


def test_sqlite_save_and_load_reservation(monkeypatch, tmp_path):
    _enable_sqlite(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation())
    assert res_id == "RES-0001"

    record = storage.get_reservation_by_id(res_id)
    assert record is not None
    assert record["car_number"] == "ABC123"


def test_sqlite_duplicate_slot_is_rejected(monkeypatch, tmp_path):
    _enable_sqlite(monkeypatch, tmp_path)

    storage.save_reservation(_sample_reservation(parking_slot="A-02", car_number="CAR001"))

    try:
        storage.save_reservation(_sample_reservation(parking_slot="A-02", car_number="CAR002"))
    except ValueError as exc:
        assert "already booked" in str(exc)
    else:
        raise AssertionError("Expected duplicate slot booking to be rejected")


def test_sqlite_cancellation_status_transition_rules(monkeypatch, tmp_path):
    _enable_sqlite(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation(car_number="CANCEL1"))

    ok, _ = storage.cancel_reservation(res_id, "CANCEL1")
    assert ok is True

    rejected = storage.update_reservation_status(res_id, "confirmed")
    assert rejected is False

    accepted = storage.update_reservation_status(res_id, "cancellation_accepted_by_admin")
    assert accepted is True


def test_sqlite_admin_queue_and_decision_log(monkeypatch, tmp_path):
    _enable_sqlite(monkeypatch, tmp_path)

    res_id = storage.save_reservation(_sample_reservation(car_number="QUEUE01", parking_slot="A-03"))
    pending = admin_channel.load_admin_queue(status="pending")
    assert any(item["reservation_id"] == res_id for item in pending)

    admin_channel.mark_admin_request_processed(res_id, "approve", "Looks good")
    queue = admin_channel.load_admin_queue()
    latest = [item for item in queue if item["reservation_id"] == res_id][-1]
    assert latest["status"] == "processed"
    assert latest["decision"] == "approve"

    admin_channel.append_admin_decision_log({"reservation_id": res_id, "decision": "approve"})
    decisions = storage_sqlite.load_admin_decisions(tmp_path / "reservations.db")
    assert any(item.get("reservation_id") == res_id for item in decisions)
