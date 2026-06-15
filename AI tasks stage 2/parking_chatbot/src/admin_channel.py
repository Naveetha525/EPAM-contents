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
from . import storage_sqlite

DATA_DIR = Path(__file__).parent.parent / "data" / "reservations"
ADMIN_QUEUE_FILE = DATA_DIR / "admin_queue.json"
ADMIN_DECISIONS_FILE = DATA_DIR / "admin_decisions.json"


def _storage_backend() -> str:
    backend = os.getenv("STORAGE_BACKEND", "file").strip().lower()
    return "sqlite" if backend == "sqlite" else "file"


def _sqlite_db_path() -> Path:
    configured = os.getenv("STORAGE_SQLITE_PATH", "").strip()
    if configured:
        return Path(configured)
    return DATA_DIR / "reservations.db"


def _ensure_files() -> None:
    if _storage_backend() == "sqlite":
        storage_sqlite.ensure_schema(_sqlite_db_path())
        return

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ADMIN_QUEUE_FILE.exists():
        ADMIN_QUEUE_FILE.write_text("[]", encoding="utf-8")
    if not ADMIN_DECISIONS_FILE.exists():
        ADMIN_DECISIONS_FILE.write_text("[]", encoding="utf-8")


def _read_json(path: Path) -> List[Dict[str, Any]]:
    _ensure_files()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def _write_json(path: Path, payload: List[Dict[str, Any]]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def enqueue_admin_request(reservation: Dict[str, Any], request_type: str = "approval") -> None:
    """
    Add reservation request to admin queue with formatted message from second agent.
    request_type: approval | modification_approval | cancellation
    """
    if _storage_backend() == "sqlite":
        queue = storage_sqlite.load_admin_queue(_sqlite_db_path())
    else:
        queue = _read_json(ADMIN_QUEUE_FILE)
    agent = AdminApprovalAgent()

    queue_item = {
        "reservation_id": reservation.get("id", "N/A"),
        "request_type": request_type,
        "status": "pending",
        "queued_at": datetime.now().isoformat(),
        "reservation_snapshot": reservation,
        "admin_message": agent.create_review_message(reservation),
    }
    queue.append(queue_item)
    if _storage_backend() == "sqlite":
        storage_sqlite.replace_admin_queue(_sqlite_db_path(), queue)
    else:
        _write_json(ADMIN_QUEUE_FILE, queue)


def load_admin_queue(status: str | None = None) -> List[Dict[str, Any]]:
    if _storage_backend() == "sqlite":
        queue = storage_sqlite.load_admin_queue(_sqlite_db_path())
    else:
        queue = _read_json(ADMIN_QUEUE_FILE)
    if not status:
        return queue
    return [item for item in queue if str(item.get("status", "")).lower() == status.lower()]


def mark_admin_request_processed(reservation_id: str, decision: str, reason: str) -> None:
    if _storage_backend() == "sqlite":
        queue = storage_sqlite.load_admin_queue(_sqlite_db_path())
    else:
        queue = _read_json(ADMIN_QUEUE_FILE)
    for item in reversed(queue):
        if str(item.get("reservation_id", "")).upper() == reservation_id.upper() and item.get("status") == "pending":
            item["status"] = "processed"
            item["decision"] = decision
            item["reason"] = reason
            item["processed_at"] = datetime.now().isoformat()
            break
    if _storage_backend() == "sqlite":
        storage_sqlite.replace_admin_queue(_sqlite_db_path(), queue)
    else:
        _write_json(ADMIN_QUEUE_FILE, queue)


def append_admin_decision_log(event: Dict[str, Any]) -> None:
    if _storage_backend() == "sqlite":
        storage_sqlite.append_admin_decision(_sqlite_db_path(), event)
        return

    decisions = _read_json(ADMIN_DECISIONS_FILE)
    decisions.append(event)
    _write_json(ADMIN_DECISIONS_FILE, decisions)
