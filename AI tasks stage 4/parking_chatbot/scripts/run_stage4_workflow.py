"""Run Stage 4 LangGraph orchestration for a single reservation decision."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.orchestration import run_stage4_workflow


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run SmartPark Stage 4 orchestration workflow")
    parser.add_argument("reservation_id", help="Reservation ID, e.g. RES-0001")
    parser.add_argument("decision", choices=["approve", "reject", "accept_cancellation"], help="Admin decision")
    parser.add_argument("--reason", default="", help="Optional admin reason")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_stage4_workflow(
        reservation_id=args.reservation_id,
        decision=args.decision,
        reason=args.reason,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
