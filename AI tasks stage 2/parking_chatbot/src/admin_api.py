"""
FastAPI service for admin human-in-the-loop decisions.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .admin_agent import AdminApprovalAgent, decision_to_status
from .admin_channel import (
    load_admin_queue,
    mark_admin_request_processed,
    append_admin_decision_log,
)
from .storage import get_reservation_by_id, update_reservation_status


app = FastAPI(title="SmartPark Admin API", version="1.0.0")
agent = AdminApprovalAgent()


class AdminDecisionRequest(BaseModel):
    decision: str = Field(..., description="approve | reject | accept_cancellation")
    reason: Optional[str] = Field(default="", description="Optional admin reason")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "smartpark-admin-api"}


@app.get("/admin/requests")
def get_admin_requests(status: Optional[str] = None) -> dict:
    items = load_admin_queue(status=status)
    return {"count": len(items), "items": items}


@app.get("/admin/requests/{reservation_id}")
def get_admin_request(reservation_id: str) -> dict:
    reservation = get_reservation_by_id(reservation_id)
    if reservation is None:
        raise HTTPException(status_code=404, detail="Reservation not found")

    return {
        "reservation": reservation,
        "admin_message": agent.create_review_message(reservation),
    }


@app.post("/admin/requests/{reservation_id}/decision")
def submit_admin_decision(reservation_id: str, payload: AdminDecisionRequest) -> dict:
    reservation = get_reservation_by_id(reservation_id)
    if reservation is None:
        raise HTTPException(status_code=404, detail="Reservation not found")

    parsed = agent.parse_admin_response(
        reservation_id=reservation_id,
        response_text=f"{payload.decision} {payload.reason or ''}",
    )

    try:
        target_status = decision_to_status(
            current_status=reservation.get("status", ""),
            decision=parsed.decision,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    updated = update_reservation_status(reservation_id, target_status)
    if not updated:
        raise HTTPException(status_code=409, detail="Status transition rejected")

    mark_admin_request_processed(
        reservation_id=reservation_id,
        decision=parsed.decision,
        reason=parsed.reason,
    )

    append_admin_decision_log(
        {
            "reservation_id": reservation_id,
            "decision": parsed.decision,
            "target_status": target_status,
            "reason": parsed.reason,
            "reviewed_at": datetime.now().isoformat(),
        }
    )

    return {
        "reservation_id": reservation_id,
        "decision": parsed.decision,
        "updated_status": target_status,
    }
