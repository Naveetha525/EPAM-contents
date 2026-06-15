# Stage 4 Load Test Report

Generated at (UTC): 2026-06-05T08:47:05.378316+00:00

## Configuration

- Requests per component: 30
- Concurrency: 10
- Admin API URL: http://127.0.0.1:8000
- MCP URL: http://127.0.0.1:8100

## Results

### chatbot_light

- Total requests: 30
- Success count: 30
- Failure count: 0
- Success rate: 100.0%
- Avg latency: 0.01 ms
- P95 latency: 0.02 ms
- Max latency: 0.05 ms

### admin_api_health

- Total requests: 30
- Success count: 30
- Failure count: 0
- Success rate: 100.0%
- Avg latency: 9.07 ms
- P95 latency: 17.53 ms
- Max latency: 23.12 ms

### mcp_recording

- Total requests: 30
- Success count: 0
- Failure count: 30
- Success rate: 0.0%
- Avg latency: 9.06 ms
- P95 latency: 16.9 ms
- Max latency: 27.04 ms

## Notes

- chatbot_light exercises intent and parking-topic routing helpers under concurrent calls.
- admin_api and mcp tests require the services to be running before execution.