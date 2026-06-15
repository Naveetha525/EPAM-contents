"""
Admin approval agent for human-in-the-loop reservation workflow.
Uses LangChain prompt templates to format review messages and normalize decisions.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re
from typing import Dict, Any

from langchain_core.prompts import ChatPromptTemplate


ADMIN_REVIEW_PROMPT = ChatPromptTemplate.from_template(
    """
You are the SmartPark Admin Assistant.
Prepare a concise reservation review summary for a human administrator.

Reservation details:
- Reservation ID: {id}
- Name: {name}
- Surname: {surname}
- Car Number: {car_number}
- Vehicle Type: {vehicle_type}
- Zone: {zone}
- Parking Slot: {parking_slot}
- Start: {start_date} {start_time}
- End: {end_date} {end_time}
- Current Status: {status}

Instructions for admin:
- Reply with one of the following decisions:
  1) APPROVE
  2) REJECT
  3) ACCEPT_CANCELLATION (only for cancellation requests)
- Optionally add a short reason.
""".strip()
)


@dataclass
class AdminDecision:
    reservation_id: str
    decision: str
    reason: str
    reviewed_at: str


class AdminApprovalAgent:
    """Second agent that prepares admin review content and parses admin responses."""

    def create_review_message(self, reservation: Dict[str, Any]) -> str:
        """Create a human-readable review message for an admin using a LangChain prompt."""
        rendered = ADMIN_REVIEW_PROMPT.format(
            id=reservation.get("id", "N/A"),
            name=reservation.get("name", "N/A"),
            surname=reservation.get("surname", "N/A"),
            car_number=reservation.get("car_number", "N/A"),
            vehicle_type=reservation.get("vehicle_type", "N/A"),
            zone=reservation.get("zone", "N/A"),
            parking_slot=reservation.get("parking_slot", "N/A"),
            start_date=reservation.get("start_date", "N/A"),
            start_time=reservation.get("start_time", "N/A"),
            end_date=reservation.get("end_date", "N/A"),
            end_time=reservation.get("end_time", "N/A"),
            status=reservation.get("status", "N/A"),
        )
        return rendered

    def parse_admin_response(self, reservation_id: str, response_text: str) -> AdminDecision:
        """
        Parse free-form admin response into a normalized decision.
        Supported normalized decisions: approve, reject, accept_cancellation.
        """
        text = (response_text or "").strip().lower()

        if re.search(r"\b(accept[_\s-]?cancellation|approve\s+cancellation|cancel\s+approved)\b", text):
            decision = "accept_cancellation"
        elif re.search(r"\b(approve|accept|confirmed?)\b", text):
            decision = "approve"
        elif re.search(r"\b(reject|decline|deny|refuse)\b", text):
            decision = "reject"
        else:
            raise ValueError("Could not parse admin decision. Use approve, reject, or accept_cancellation.")

        return AdminDecision(
            reservation_id=reservation_id,
            decision=decision,
            reason=response_text.strip(),
            reviewed_at=datetime.now().isoformat(),
        )


def decision_to_status(current_status: str, decision: str) -> str:
    """Map normalized admin decision to reservation status."""
    status = (current_status or "").strip().lower()

    if decision == "approve":
        if status == "cancelled":
            raise ValueError("Use accept_cancellation for cancelled reservations.")
        return "confirmed"

    if decision == "reject":
        if status == "cancelled":
            raise ValueError("Cancelled reservations cannot be rejected; use accept_cancellation.")
        return "rejected"

    if decision == "accept_cancellation":
        if status != "cancelled":
            raise ValueError("accept_cancellation is only valid for cancelled reservations.")
        return "cancellation_accepted_by_admin"

    raise ValueError("Unsupported decision.")
