"""
Stage 4 orchestration using LangGraph.

This module composes Stage 1-3 components into a unified workflow:
1) User interaction context load
2) Admin approval decision processing
3) Confirmed reservation data recording verification
"""

from __future__ import annotations

from typing import Any, Dict
from typing_extensions import Literal, TypedDict

from fastapi import HTTPException
from langgraph.graph import END, StateGraph

from .admin_api import AdminDecisionRequest, submit_admin_decision
from .confirmed_writer import append_confirmed_reservation
from .storage import get_reservation_by_id


class OrchestrationState(TypedDict, total=False):
    reservation_id: str
    decision: str
    reason: str
    reservation: Dict[str, Any]
    admin_result: Dict[str, Any]
    updated_status: str
    stage3: Dict[str, Any]
    errors: list[str]
    final_response: str


def user_interaction_node(state: OrchestrationState) -> OrchestrationState:
    """Load reservation context that originated from user interaction."""
    reservation_id = str(state.get("reservation_id", "")).strip()
    if not reservation_id:
        return {"errors": ["reservation_id is required."]}

    reservation = get_reservation_by_id(reservation_id)
    if reservation is None:
        return {"errors": [f"Reservation not found: {reservation_id}"]}

    return {"reservation": reservation, "errors": []}


def admin_approval_node(state: OrchestrationState) -> OrchestrationState:
    """Route admin decision through Stage 2 API logic (which triggers Stage 3 when approved)."""
    if state.get("errors"):
        return {}

    reservation_id = str(state.get("reservation_id", "")).strip()
    decision = str(state.get("decision", "approve")).strip().lower()
    reason = str(state.get("reason", "")).strip()

    try:
        result = submit_admin_decision(
            reservation_id=reservation_id,
            payload=AdminDecisionRequest(decision=decision, reason=reason),
        )
    except HTTPException as exc:
        return {"errors": [f"Admin decision failed ({exc.status_code}): {exc.detail}"]}
    except Exception as exc:
        return {"errors": [f"Admin decision failed: {exc}"]}

    return {
        "admin_result": result,
        "updated_status": str(result.get("updated_status", "")),
        "stage3": result.get("stage3", {}) if isinstance(result, dict) else {},
    }


def data_recording_node(state: OrchestrationState) -> OrchestrationState:
    """
    Verify data recording for confirmed reservations.
    If Stage 3 returns confirmed but not recorded, use a final idempotent local writer fallback.
    """
    if state.get("errors"):
        return {}

    updated_status = str(state.get("updated_status", "")).strip().lower()
    if updated_status != "confirmed":
        return {
            "final_response": (
                "Workflow completed. Reservation decision processed with "
                f"status '{updated_status or 'unknown'}'."
            )
        }

    stage3 = state.get("stage3", {}) if isinstance(state.get("stage3"), dict) else {}
    recorded = bool(stage3.get("recorded", False))

    if not recorded:
        reservation = state.get("reservation")
        if not reservation:
            reservation = get_reservation_by_id(str(state.get("reservation_id", "")))

        if reservation is None:
            return {
                "errors": [
                    "Reservation confirmed but no reservation payload available for Stage 3 fallback write."
                ]
            }

        try:
            fallback_result = append_confirmed_reservation(reservation)
            stage3 = {
                "mode": "stage4_fallback_writer",
                "recorded": bool(fallback_result.get("written", False)),
            }
        except Exception as exc:
            return {"errors": [f"Stage 3 fallback recording failed: {exc}"]}

    return {
        "stage3": stage3,
        "final_response": (
            "Workflow completed. Reservation confirmed and processed for Stage 3 recording "
            f"(mode={stage3.get('mode', 'unknown')}, recorded={bool(stage3.get('recorded', False))})."
        ),
    }


def error_node(state: OrchestrationState) -> OrchestrationState:
    errs = state.get("errors") or ["Unknown workflow error."]
    return {"final_response": "Workflow failed: " + "; ".join(errs)}


def _route_after_user_context(state: OrchestrationState) -> Literal["admin_approval", "error"]:
    return "error" if state.get("errors") else "admin_approval"


def _route_after_admin(state: OrchestrationState) -> Literal["data_recording", "error"]:
    return "error" if state.get("errors") else "data_recording"


def build_stage4_graph():
    """Build and compile the Stage 4 orchestration graph."""
    graph = StateGraph(OrchestrationState)

    graph.add_node("user_interaction", user_interaction_node)
    graph.add_node("admin_approval", admin_approval_node)
    graph.add_node("data_recording", data_recording_node)
    graph.add_node("error", error_node)

    graph.set_entry_point("user_interaction")
    graph.add_conditional_edges(
        "user_interaction",
        _route_after_user_context,
        {
            "admin_approval": "admin_approval",
            "error": "error",
        },
    )
    graph.add_conditional_edges(
        "admin_approval",
        _route_after_admin,
        {
            "data_recording": "data_recording",
            "error": "error",
        },
    )
    graph.add_edge("data_recording", END)
    graph.add_edge("error", END)

    return graph.compile()


def run_stage4_workflow(
    reservation_id: str,
    decision: str,
    reason: str = "",
) -> OrchestrationState:
    """Execute full Stage 4 orchestration for a reservation decision."""
    app = build_stage4_graph()
    initial_state: OrchestrationState = {
        "reservation_id": reservation_id,
        "decision": decision,
        "reason": reason,
    }
    result = app.invoke(initial_state)
    return result
