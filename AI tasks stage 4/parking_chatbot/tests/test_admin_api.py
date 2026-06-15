"""Tests for Stage 2 admin REST API."""

from fastapi.testclient import TestClient

import src.admin_api as admin_api


client = TestClient(admin_api.app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["status"] == "ok"


def test_submit_admin_approve_decision(monkeypatch):
    monkeypatch.setattr(
        admin_api,
        "get_reservation_by_id",
        lambda rid: {
            "id": rid,
            "status": "pending_admin_approval",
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
        },
    )

    called = {"status": None}

    def _fake_update(res_id, status):
        called["status"] = status
        return True

    monkeypatch.setattr(admin_api, "update_reservation_status", _fake_update)
    monkeypatch.setattr(admin_api, "mark_admin_request_processed", lambda *args, **kwargs: None)
    monkeypatch.setattr(admin_api, "append_admin_decision_log", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        admin_api,
        "_record_confirmed_reservation_stage3",
        lambda reservation, reviewed_at: {"mode": "local_fallback", "recorded": True},
    )

    resp = client.post(
        "/admin/requests/RES-0009/decision",
        json={"decision": "approve", "reason": "Slot available"},
    )

    assert resp.status_code == 200
    assert resp.json()["updated_status"] == "confirmed"
    assert called["status"] == "confirmed"
    assert resp.json()["stage3"]["recorded"] is True


def test_submit_invalid_cancellation_decision(monkeypatch):
    monkeypatch.setattr(
        admin_api,
        "get_reservation_by_id",
        lambda rid: {"id": rid, "status": "cancelled"},
    )

    resp = client.post(
        "/admin/requests/RES-0010/decision",
        json={"decision": "reject", "reason": "N/A"},
    )

    assert resp.status_code == 400
    assert "accept_cancellation" in resp.json()["detail"]


def test_submit_reject_decision_skips_stage3(monkeypatch):
    monkeypatch.setattr(
        admin_api,
        "get_reservation_by_id",
        lambda rid: {
            "id": rid,
            "status": "pending_admin_approval",
            "name": "Jane",
            "surname": "Smith",
            "car_number": "TN09XY1234",
            "start_date": "2026-06-10",
            "start_time": "10:00",
            "end_date": "2026-06-10",
            "end_time": "12:00",
        },
    )
    monkeypatch.setattr(admin_api, "update_reservation_status", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(admin_api, "mark_admin_request_processed", lambda *args, **kwargs: None)
    monkeypatch.setattr(admin_api, "append_admin_decision_log", lambda *args, **kwargs: None)

    called = {"stage3": False}

    def _track_stage3(*_args, **_kwargs):
        called["stage3"] = True
        return {"mode": "local_fallback", "recorded": True}

    monkeypatch.setattr(admin_api, "_record_confirmed_reservation_stage3", _track_stage3)

    resp = client.post(
        "/admin/requests/RES-0011/decision",
        json={"decision": "reject", "reason": "No slots left"},
    )

    assert resp.status_code == 200
    assert resp.json()["updated_status"] == "rejected"
    assert resp.json()["stage3"]["mode"] == "skipped"
    assert called["stage3"] is False
