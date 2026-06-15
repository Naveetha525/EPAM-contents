"""Tests for admin escalation channel persistence."""

from pathlib import Path

import src.admin_channel as channel


def _configure_temp_files(monkeypatch, tmp_path: Path):
    data_dir = tmp_path / "reservations"
    monkeypatch.setattr(channel, "DATA_DIR", data_dir)
    monkeypatch.setattr(channel, "ADMIN_QUEUE_FILE", data_dir / "admin_queue.json")
    monkeypatch.setattr(channel, "ADMIN_DECISIONS_FILE", data_dir / "admin_decisions.json")


def test_enqueue_and_load_admin_queue(monkeypatch, tmp_path):
    _configure_temp_files(monkeypatch, tmp_path)

    channel.enqueue_admin_request(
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
            "status": "pending_admin_approval",
        },
        request_type="approval",
    )

    queue = channel.load_admin_queue(status="pending")
    assert len(queue) == 1
    assert queue[0]["reservation_id"] == "RES-0001"
    assert queue[0]["request_type"] == "approval"


def test_mark_processed_and_append_decision_log(monkeypatch, tmp_path):
    _configure_temp_files(monkeypatch, tmp_path)

    channel.enqueue_admin_request(
        {
            "id": "RES-0002",
            "name": "Jane",
            "surname": "Smith",
            "car_number": "XYZ789",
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

    channel.mark_admin_request_processed("RES-0002", "approve", "Looks good")
    queue = channel.load_admin_queue()
    assert queue[0]["status"] == "processed"
    assert queue[0]["decision"] == "approve"

    channel.append_admin_decision_log({"reservation_id": "RES-0002", "decision": "approve"})
    logs = channel._read_json(channel.ADMIN_DECISIONS_FILE)
    assert len(logs) == 1
    assert logs[0]["reservation_id"] == "RES-0002"
