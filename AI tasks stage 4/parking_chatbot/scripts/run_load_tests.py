"""Run lightweight load tests for Stage 4 components and save a markdown report."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, List

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.chatbot import detect_reservation_action, is_parking_related


@dataclass
class RequestResult:
    ok: bool
    latency_ms: float
    status_code: int
    error: str = ""


def _percentile(values: List[float], p: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    rank = (len(values) - 1) * p
    lower = int(rank)
    upper = min(lower + 1, len(values) - 1)
    frac = rank - lower
    return values[lower] * (1 - frac) + values[upper] * frac


def _run_concurrent(task: Callable[[], RequestResult], requests: int, concurrency: int) -> List[RequestResult]:
    results: List[RequestResult] = []
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(task) for _ in range(requests)]
        for fut in as_completed(futures):
            results.append(fut.result())
    return results


def _summarize(results: List[RequestResult]) -> dict:
    latencies = sorted(r.latency_ms for r in results)
    ok_count = sum(1 for r in results if r.ok)
    fail_count = len(results) - ok_count
    return {
        "total_requests": len(results),
        "success_count": ok_count,
        "failure_count": fail_count,
        "success_rate": round((ok_count / len(results)) * 100, 2) if results else 0.0,
        "avg_latency_ms": round(statistics.mean(latencies), 2) if latencies else 0.0,
        "p95_latency_ms": round(_percentile(latencies, 0.95), 2) if latencies else 0.0,
        "max_latency_ms": round(max(latencies), 2) if latencies else 0.0,
    }


def _chatbot_light_task() -> RequestResult:
    start = time.perf_counter()
    text = "I want to reserve a parking slot in Zone A tomorrow"
    try:
        _ = detect_reservation_action(text)
        _ = is_parking_related(text)
        latency = (time.perf_counter() - start) * 1000
        return RequestResult(ok=True, latency_ms=latency, status_code=200)
    except Exception as exc:
        latency = (time.perf_counter() - start) * 1000
        return RequestResult(ok=False, latency_ms=latency, status_code=500, error=str(exc))


def _admin_api_task(admin_api_url: str) -> RequestResult:
    start = time.perf_counter()
    req = urllib.request.Request(
        url=f"{admin_api_url.rstrip('/')}/health",
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            _ = resp.read()
            latency = (time.perf_counter() - start) * 1000
            return RequestResult(ok=resp.status == 200, latency_ms=latency, status_code=resp.status)
    except urllib.error.HTTPError as exc:
        latency = (time.perf_counter() - start) * 1000
        return RequestResult(ok=False, latency_ms=latency, status_code=exc.code, error=str(exc))
    except Exception as exc:
        latency = (time.perf_counter() - start) * 1000
        return RequestResult(ok=False, latency_ms=latency, status_code=0, error=str(exc))


def _mcp_task(mcp_url: str, mcp_token: str) -> RequestResult:
    start = time.perf_counter()
    payload = {
        "reservation": {
            "id": "LOAD-TEST-RES-0001",
            "name": "Load",
            "surname": "Tester",
            "car_number": "LT1234",
            "start_date": "2026-06-10",
            "start_time": "10:00",
            "end_date": "2026-06-10",
            "end_time": "11:00",
        },
        "approval_time": datetime.now(timezone.utc).isoformat(),
    }
    req = urllib.request.Request(
        url=f"{mcp_url.rstrip('/')}/mcp/confirmed-reservations",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-API-Key": mcp_token,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            _ = resp.read()
            latency = (time.perf_counter() - start) * 1000
            return RequestResult(ok=resp.status == 200, latency_ms=latency, status_code=resp.status)
    except urllib.error.HTTPError as exc:
        latency = (time.perf_counter() - start) * 1000
        return RequestResult(ok=False, latency_ms=latency, status_code=exc.code, error=str(exc))
    except Exception as exc:
        latency = (time.perf_counter() - start) * 1000
        return RequestResult(ok=False, latency_ms=latency, status_code=0, error=str(exc))


def _build_report(summary: dict, args: argparse.Namespace) -> str:
    ts = datetime.now(timezone.utc).isoformat()
    lines = [
        "# Stage 4 Load Test Report",
        "",
        f"Generated at (UTC): {ts}",
        "",
        "## Configuration",
        "",
        f"- Requests per component: {args.requests}",
        f"- Concurrency: {args.concurrency}",
        f"- Admin API URL: {args.admin_api_url}",
        f"- MCP URL: {args.mcp_url}",
        "",
        "## Results",
        "",
    ]

    for component, metrics in summary.items():
        lines.extend([
            f"### {component}",
            "",
            f"- Total requests: {metrics['total_requests']}",
            f"- Success count: {metrics['success_count']}",
            f"- Failure count: {metrics['failure_count']}",
            f"- Success rate: {metrics['success_rate']}%",
            f"- Avg latency: {metrics['avg_latency_ms']} ms",
            f"- P95 latency: {metrics['p95_latency_ms']} ms",
            f"- Max latency: {metrics['max_latency_ms']} ms",
            "",
        ])

    lines.extend([
        "## Notes",
        "",
        "- chatbot_light exercises intent and parking-topic routing helpers under concurrent calls.",
        "- admin_api and mcp tests require the services to be running before execution.",
    ])

    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run load tests for chatbot/admin/mcp components")
    parser.add_argument("--requests", type=int, default=50, help="Requests per component")
    parser.add_argument("--concurrency", type=int, default=10, help="Concurrent workers")
    parser.add_argument("--admin-api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--mcp-url", default="http://127.0.0.1:8100")
    parser.add_argument("--mcp-token", default="change-this-token")
    parser.add_argument(
        "--report-path",
        default="docs/reports/load_test_report.md",
        help="Markdown report output path",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    summary = {}
    summary["chatbot_light"] = _summarize(
        _run_concurrent(_chatbot_light_task, requests=args.requests, concurrency=args.concurrency)
    )
    summary["admin_api_health"] = _summarize(
        _run_concurrent(
            lambda: _admin_api_task(args.admin_api_url),
            requests=args.requests,
            concurrency=args.concurrency,
        )
    )
    summary["mcp_recording"] = _summarize(
        _run_concurrent(
            lambda: _mcp_task(args.mcp_url, args.mcp_token),
            requests=args.requests,
            concurrency=args.concurrency,
        )
    )

    report = _build_report(summary, args)
    out_path = Path(args.report_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")

    print(report)
    print(f"\nReport saved to: {out_path.resolve()}")


if __name__ == "__main__":
    main()
