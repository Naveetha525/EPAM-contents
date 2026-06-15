# Load Testing Guide (Stage 4)

This project includes a lightweight load test runner for the Stage 4 pipeline components.

## Components covered

- chatbot_light: chatbot intent/topic preprocessing under concurrent calls
- admin_api_health: admin API availability and response latency
- mcp_recording: MCP confirmed-reservation endpoint under concurrent write requests

## Prerequisites

1. Start Admin API:

```powershell
python scripts/run_admin_api.py
```

2. Start MCP server:

```powershell
$env:MCP_API_TOKEN="change-this-token"
python scripts/run_mcp_server.py
```

## Run load tests

```powershell
python scripts/run_load_tests.py --requests 50 --concurrency 10 --mcp-token "change-this-token"
```

## Output

- Markdown report: docs/reports/load_test_report.md
- Console summary with success rate and latency (avg, p95, max)

## Notes

- For meaningful API numbers, ensure services are warm before running.
- mcp_recording uses idempotent writer behavior, so duplicate IDs are expected to be safely handled.
