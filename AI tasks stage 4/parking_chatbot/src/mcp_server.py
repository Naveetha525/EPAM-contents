"""
Stage 3 MCP-style server for confirmed reservation processing.

This server exposes a secure endpoint that writes approved reservations to file.
"""

from __future__ import annotations

import hmac
import os
from typing import Any, Dict

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .confirmed_writer import append_confirmed_reservation


app = FastAPI(title="SmartPark MCP Server", version="1.0.0")


class ConfirmedReservationRequest(BaseModel):
    reservation: Dict[str, Any] = Field(..., description="Reservation payload")
    approval_time: str | None = Field(default=None)


def _validate_api_key(x_api_key: str | None) -> None:
    expected = os.getenv("MCP_API_TOKEN", "").strip()
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="MCP_API_TOKEN is not configured on the server.",
        )

    received = (x_api_key or "").strip()
    if not hmac.compare_digest(received, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "smartpark-mcp-server"}


@app.post("/mcp/confirmed-reservations")
def process_confirmed_reservation(
    payload: ConfirmedReservationRequest,
    x_api_key: str | None = Header(default=None),
) -> dict:
    _validate_api_key(x_api_key)
    try:
        result = append_confirmed_reservation(
            reservation=payload.reservation,
            approval_time=payload.approval_time,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "status": "processed",
        "written": bool(result.get("written", False)),
        "reservation_id": result.get("reservation_id", ""),
    }