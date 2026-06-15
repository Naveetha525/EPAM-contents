"""Tests for Stage 3 MCP-style reservation processing server."""

from fastapi.testclient import TestClient

import src.mcp_server as mcp_server


client = TestClient(mcp_server.app)


def test_mcp_endpoint_rejects_missing_token(monkeypatch):
    monkeypatch.setenv("MCP_API_TOKEN", "secret-token")

    resp = client.post(
        "/mcp/confirmed-reservations",
        json={
            "reservation": {
                "id": "RES-0012",
                "name": "John",
                "surname": "Doe",
                "car_number": "TN09AB1234",
                "start_date": "2026-06-03",
                "start_time": "09:00",
                "end_date": "2026-06-03",
                "end_time": "10:00",
            },
            "approval_time": "2026-06-03T10:30:00",
        },
    )

    assert resp.status_code == 401


def test_mcp_endpoint_processes_with_valid_token(monkeypatch):
    monkeypatch.setenv("MCP_API_TOKEN", "secret-token")
    monkeypatch.setattr(
        mcp_server,
        "append_confirmed_reservation",
        lambda reservation, approval_time=None: {
            "written": True,
            "reservation_id": reservation.get("id", ""),
        },
    )

    resp = client.post(
        "/mcp/confirmed-reservations",
        headers={"X-API-Key": "secret-token"},
        json={
            "reservation": {
                "id": "RES-0013",
                "name": "Jane",
                "surname": "Smith",
                "car_number": "TN09XY1234",
                "start_date": "2026-06-03",
                "start_time": "11:00",
                "end_date": "2026-06-03",
                "end_time": "12:00",
            },
            "approval_time": "2026-06-03T11:30:00",
        },
    )

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["status"] == "processed"
    assert payload["written"] is True
    assert payload["reservation_id"] == "RES-0013"