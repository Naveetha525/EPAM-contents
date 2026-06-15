"""Integration-style tests for Stage 4 LangGraph orchestration."""

import src.orchestration as orchestration


def test_stage4_approve_path_records_stage3(monkeypatch):
    monkeypatch.setattr(
        orchestration,
        "get_reservation_by_id",
        lambda rid: {
            "id": rid,
            "status": "pending_admin_approval",
            "name": "John",
            "surname": "Doe",
            "car_number": "TN09AB1234",
            "start_date": "2026-06-10",
            "start_time": "10:00",
            "end_date": "2026-06-10",
            "end_time": "12:00",
        },
    )

    monkeypatch.setattr(
        orchestration,
        "submit_admin_decision",
        lambda reservation_id, payload: {
            "reservation_id": reservation_id,
            "decision": payload.decision,
            "updated_status": "confirmed",
            "stage3": {"mode": "mcp_server", "recorded": True},
        },
    )

    result = orchestration.run_stage4_workflow("RES-2001", "approve", "Slots available")

    assert result["updated_status"] == "confirmed"
    assert result["stage3"]["recorded"] is True
    assert "Workflow completed" in result["final_response"]


def test_stage4_reject_path_skips_recording(monkeypatch):
    monkeypatch.setattr(
        orchestration,
        "get_reservation_by_id",
        lambda rid: {"id": rid, "status": "pending_admin_approval"},
    )

    monkeypatch.setattr(
        orchestration,
        "submit_admin_decision",
        lambda reservation_id, payload: {
            "reservation_id": reservation_id,
            "decision": payload.decision,
            "updated_status": "rejected",
            "stage3": {"mode": "skipped", "recorded": False},
        },
    )

    result = orchestration.run_stage4_workflow("RES-2002", "reject", "No slots")

    assert result["updated_status"] == "rejected"
    assert "status 'rejected'" in result["final_response"]


def test_stage4_missing_reservation_returns_error(monkeypatch):
    monkeypatch.setattr(orchestration, "get_reservation_by_id", lambda _rid: None)

    result = orchestration.run_stage4_workflow("RES-NOTFOUND", "approve")

    assert "errors" in result
    assert "Reservation not found" in result["errors"][0]
    assert result["final_response"].startswith("Workflow failed")


def test_stage4_fallback_writer_when_confirmed_not_recorded(monkeypatch):
    monkeypatch.setattr(
        orchestration,
        "get_reservation_by_id",
        lambda rid: {
            "id": rid,
            "status": "pending_admin_approval",
            "name": "Jane",
            "surname": "Smith",
            "car_number": "TN09XY1234",
            "start_date": "2026-06-10",
            "start_time": "13:00",
            "end_date": "2026-06-10",
            "end_time": "14:00",
        },
    )

    monkeypatch.setattr(
        orchestration,
        "submit_admin_decision",
        lambda reservation_id, payload: {
            "reservation_id": reservation_id,
            "decision": payload.decision,
            "updated_status": "confirmed",
            "stage3": {"mode": "mcp_server", "recorded": False},
        },
    )

    monkeypatch.setattr(
        orchestration,
        "append_confirmed_reservation",
        lambda reservation: {
            "written": True,
            "reservation_id": reservation.get("id", ""),
        },
    )

    result = orchestration.run_stage4_workflow("RES-2003", "approve")

    assert result["updated_status"] == "confirmed"
    assert result["stage3"]["mode"] == "stage4_fallback_writer"
    assert result["stage3"]["recorded"] is True
