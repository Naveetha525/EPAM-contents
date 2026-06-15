"""
FastAPI service for admin human-in-the-loop decisions.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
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
from .confirmed_writer import append_confirmed_reservation


app = FastAPI(title="SmartPark Admin API", version="1.0.0")
agent = AdminApprovalAgent()


def _record_confirmed_reservation_stage3(reservation: dict, reviewed_at: str) -> dict:
    """
    Stage 3 processing: persist approved reservations to text storage.
    If MCP_SERVER_URL is configured, try remote write first and fallback locally.
    """
    mcp_url = os.getenv("MCP_SERVER_URL", "").strip()
    api_token = os.getenv("MCP_API_TOKEN", "").strip()

    if mcp_url:
        payload = {
            "reservation": reservation,
            "approval_time": reviewed_at,
        }
        req = urllib.request.Request(
            url=f"{mcp_url.rstrip('/')}/mcp/confirmed-reservations",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "X-API-Key": api_token,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                body = resp.read().decode("utf-8")
                parsed = json.loads(body) if body else {}
                return {
                    "mode": "mcp_server",
                    "recorded": bool(parsed.get("written", True)),
                }
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
            # Fallback keeps reservation flow reliable even if remote server is unavailable.
            pass

    local_result = append_confirmed_reservation(reservation, approval_time=reviewed_at)
    return {
        "mode": "local_fallback",
        "recorded": bool(local_result.get("written", False)),
    }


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

    stage3_result = {"mode": "skipped", "recorded": False}
    if parsed.decision == "approve" and target_status == "confirmed":
        stage3_result = _record_confirmed_reservation_stage3(
            reservation=reservation,
            reviewed_at=parsed.reviewed_at,
        )

    return {
        "reservation_id": reservation_id,
        "decision": parsed.decision,
        "updated_status": target_status,
        "stage3": stage3_result,
    }
