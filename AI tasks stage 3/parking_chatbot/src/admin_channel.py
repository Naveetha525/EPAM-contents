"""
Admin channel utilities for reservation escalation and decision logging.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

from .admin_agent import AdminApprovalAgent
from . import admin_channel_sqlite

DATA_DIR = Path(__file__).parent.parent / "data" / "reservations"
ADMIN_QUEUE_FILE = DATA_DIR / "admin_queue.json"
ADMIN_DECISIONS_FILE = DATA_DIR / "admin_decisions.json"


def _storage_backend() -> str:
    backend = os.getenv("STORAGE_BACKEND", "file").strip().lower()
    return backend if backend in {"file", "sqlite"} else "file"


def _use_sqlite() -> bool:
    return _storage_backend() == "sqlite"


def _ensure_files() -> None:
    if _use_sqlite():
        admin_channel_sqlite.ensure_schema()
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ADMIN_QUEUE_FILE.exists():
        ADMIN_QUEUE_FILE.write_text("[]", encoding="utf-8")
    if not ADMIN_DECISIONS_FILE.exists():
        ADMIN_DECISIONS_FILE.write_text("[]", encoding="utf-8")


def _read_json(path: Path) -> List[Dict[str, Any]]:
    if _use_sqlite():
        if path == ADMIN_QUEUE_FILE:
            return admin_channel_sqlite.load_queue()
        if path == ADMIN_DECISIONS_FILE:
            return admin_channel_sqlite.load_decisions()
        return []

    _ensure_files()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def _write_json(path: Path, payload: List[Dict[str, Any]]) -> None:
    if _use_sqlite():
        admin_channel_sqlite.ensure_schema()
        if path == ADMIN_QUEUE_FILE:
            # Replace semantics are only used by tests/callers in file mode; keep append-only semantics for sqlite.
            return
        if path == ADMIN_DECISIONS_FILE:
            return
        return

    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def enqueue_admin_request(reservation: Dict[str, Any], request_type: str = "approval") -> None:
    """
    Add reservation request to admin queue with formatted message from second agent.
    request_type: approval | modification_approval | cancellation
    """
    agent = AdminApprovalAgent()

    queue_item = {
        "reservation_id": reservation.get("id", "N/A"),
        "request_type": request_type,
        "status": "pending",
        "queued_at": datetime.now().isoformat(),
        "reservation_snapshot": reservation,
        "admin_message": agent.create_review_message(reservation),
    }

    if _use_sqlite():
        admin_channel_sqlite.append_queue_item(queue_item)
    else:
        queue = _read_json(ADMIN_QUEUE_FILE)
        queue.append(queue_item)
        _write_json(ADMIN_QUEUE_FILE, queue)


def load_admin_queue(status: str | None = None) -> List[Dict[str, Any]]:
    if _use_sqlite():
        return admin_channel_sqlite.load_queue(status=status)

    queue = _read_json(ADMIN_QUEUE_FILE)
    if not status:
        return queue
    return [item for item in queue if str(item.get("status", "")).lower() == status.lower()]


def mark_admin_request_processed(reservation_id: str, decision: str, reason: str) -> None:
    if _use_sqlite():
        admin_channel_sqlite.mark_latest_pending_processed(
            reservation_id=reservation_id,
            decision=decision,
            reason=reason,
            processed_at=datetime.now().isoformat(),
        )
        return

    queue = _read_json(ADMIN_QUEUE_FILE)
    for item in reversed(queue):
        if str(item.get("reservation_id", "")).upper() == reservation_id.upper() and item.get("status") == "pending":
            item["status"] = "processed"
            item["decision"] = decision
            item["reason"] = reason
            item["processed_at"] = datetime.now().isoformat()
            break
    _write_json(ADMIN_QUEUE_FILE, queue)


def append_admin_decision_log(event: Dict[str, Any]) -> None:
    if _use_sqlite():
        admin_channel_sqlite.append_decision_event(event)
    else:
        decisions = _read_json(ADMIN_DECISIONS_FILE)
        decisions.append(event)
        _write_json(ADMIN_DECISIONS_FILE, decisions)
