"""Tests for Stage 2 admin approval agent."""

from src.admin_agent import AdminApprovalAgent, decision_to_status


def test_create_review_message_contains_core_fields():
    agent = AdminApprovalAgent()
    msg = agent.create_review_message(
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
        }
    )

    assert "RES-0001" in msg
    assert "John" in msg
    assert "Doe" in msg
    assert "APPROVE" in msg


def test_parse_admin_response_supports_decisions():
    agent = AdminApprovalAgent()

    approve = agent.parse_admin_response("RES-0001", "approve this reservation")
    reject = agent.parse_admin_response("RES-0001", "reject due to unavailable slot")
    cancel = agent.parse_admin_response("RES-0002", "accept cancellation")

    assert approve.decision == "approve"
    assert reject.decision == "reject"
    assert cancel.decision == "accept_cancellation"


def test_decision_to_status_mapping_rules():
    assert decision_to_status("pending_admin_approval", "approve") == "confirmed"
    assert decision_to_status("pending_admin_approval", "reject") == "rejected"
    assert decision_to_status("cancelled", "accept_cancellation") == "cancellation_accepted_by_admin"
