# SmartPark Chatbot 


## Table of Contents

- Project Summary
- Core Features
- Architecture
- Stage-by-Stage Implementation
- Project Structure
- Prerequisites
- Setup
- Dynamic Storage Backend
- Run Guide
- Stage 4 Workflow Execution
- Testing and Quality
- Load Testing
- CI/CD


## Project Summary

This project implements the full parking chatbot pipeline required by the assignment:

- Stage 1: RAG chatbot with vector database and guardrails
- Stage 2: Human-in-the-loop admin approval agent and API
- Stage 3: MCP-style secure processing and confirmed reservation recording
- Stage 4: LangGraph orchestration for unified workflow

## Core Features

- RAG chatbot built with LangChain + ChromaDB
- Reservation creation, update, and cancellation flow
- Admin queue and decision handling via REST API
- Secure MCP server with API token validation
- Idempotent confirmed reservation writer
- LangGraph workflow across user context, admin decision, and recording verification
- Automated test suite with pytest
- Load test runner for Stage 4 evidence
- CI pipeline with test and lint jobs

## Architecture

```text
User (Streamlit UI)
  -> Guardrails + RAG Chatbot
  -> Reservation storage (JSON/CSV or SQLite)
  -> Admin queue

Admin API (Stage 2)
  -> Decision endpoint
  -> Updates reservation status
  -> Triggers Stage 3 recording path

MCP Server (Stage 3)
  -> Secure endpoint: /mcp/confirmed-reservations
  -> Writes confirmed reservation records

LangGraph Orchestrator (Stage 4)
  -> user_interaction node
  -> admin_approval node
  -> data_recording node
  -> error node

Dynamic storage backend:
  -> File backend: data/reservations/reservations.json + reservations.csv
  -> SQLite backend: data/reservations/reservations.db
  -> Selected via STORAGE_BACKEND env var
```

## Stage-by-Stage Implementation

### Stage 1 (RAG + Guardrails + Evaluation)

Implemented:

- RAG retrieval using ChromaDB
- Parking domain Q&A
- Guardrails for blocked topics, harmful content, and PII sanitization
- Evaluation metrics: Precision@K, Recall@K, latency

Key files:

- src/rag.py
- src/chatbot.py
- src/guardrails.py
- src/evaluation.py

### Stage 2 (Human-in-the-Loop)

Implemented:

- Admin approval agent with LangChain prompt logic
- Reservation escalation queue
- Admin decision API endpoints

Key files:

- src/admin_agent.py
- src/admin_channel.py
- src/admin_api.py

### Stage 3 (MCP Processing)

Implemented:

- Secure MCP-style FastAPI server
- Token validation with constant-time comparison
- Confirmed reservation write format:
  Name | Car Number | Reservation Period | Approval Time
- Dedup/index mechanism for idempotent writes

Key files:

- src/mcp_server.py
- src/confirmed_writer.py
- src/admin_api.py

### Stage 4 (LangGraph Orchestration)

Implemented:

- Unified workflow graph using LangGraph
- Graph nodes:
  - user_interaction
  - admin_approval
  - data_recording
  - error
- Conditional routing for success and failure branches
- Integration-style orchestration tests

End-to-End Stage 4 flow (brief):

1. User reservation context is loaded from storage in `user_interaction`.
2. Admin decision is processed in `admin_approval` using Stage 2 API logic.
3. If approved, Stage 3 recording is verified in `data_recording`.
4. If remote recording is not confirmed, a local idempotent fallback writer is used.
5. Workflow returns a final success/failure response through LangGraph routing.

Key files:

- src/orchestration.py
- scripts/run_stage4_workflow.py
- tests/test_orchestration.py

## Project Structure

```text
parking_chatbot/
  app.py
  requirements.txt
  pytest.ini
  README.md
  README_STAGE3.md

  data/
    parking_info.txt
    reservations/

  src/
    chatbot.py
    rag.py
    guardrails.py
    reservation.py
    storage.py
    storage_sqlite.py
    pricing.py
    admin_agent.py
    admin_channel.py
    admin_api.py
    confirmed_writer.py
    mcp_server.py
    orchestration.py
    evaluation.py

  scripts/
    build_vectorstore.py
    run_admin_api.py
    run_mcp_server.py
    run_stage4_workflow.py
    run_evaluation.py
    run_load_tests.py
    migrate_reservations_to_sqlite.py

  tests/
    test_chatbot.py
    test_rag.py
    test_guardrails.py
    test_pricing.py
    test_reservation.py
    test_storage.py
    test_admin_agent.py
    test_admin_channel.py
    test_admin_api.py
    test_confirmed_writer.py
    test_mcp_server.py
    test_orchestration.py

  docs/
    DATA_CLASSIFICATION_ARCHITECTURE.md
    reports/
      LOAD_TESTING.md
      load_test_report.md
```

## Prerequisites

- Python 3.10+
- Virtual environment
- Ollama running locally for RAG chatbot model

## Setup

### Windows PowerShell

```powershell
cd "C:\Users\Naveethasr\Desktop\AI tasks stage 4\parking_chatbot"

# If needed, create venv from project root one level above
# python -m venv ..\.venv

& "..\.venv\Scripts\Activate.ps1"
pip install -r requirements.txt
```

### Optional first-time vector DB build

```powershell
python scripts/build_vectorstore.py
```

## Dynamic Storage Backend

Dynamic reservation storage supports two backends:

- `file` (default): JSON/CSV in `data/reservations/`
- `sqlite`: SQLite database in `data/reservations/reservations.db`

Environment variables:

- `STORAGE_BACKEND=file|sqlite`
- `STORAGE_SQLITE_PATH=path to db file` (optional, defaults to `data/reservations/reservations.db`)

### Migration Command (JSON/CSV -> SQLite)

```powershell
python scripts/migrate_reservations_to_sqlite.py --storage-dir "data/reservations" --sqlite-path "data/reservations/reservations.db"
```

This migration is idempotent and can be re-run safely.

### Runtime Command (Enable SQLite)

```powershell
$env:STORAGE_BACKEND="sqlite"
$env:STORAGE_SQLITE_PATH="data/reservations/reservations.db"
```

After setting these variables, run services normally (`run_admin_api.py`, `streamlit run app.py`, etc.).

## Run Guide

Use separate terminals for each service.

### 1) Start MCP server (Stage 3)

```powershell
$env:MCP_API_TOKEN="change-this-token"
python scripts/run_mcp_server.py
```

### 2) Start Admin API (Stage 2 + Stage 3 bridge)

```powershell
$env:MCP_API_TOKEN="change-this-token"
$env:MCP_SERVER_URL="http://127.0.0.1:8100"
python scripts/run_admin_api.py
```

### 3) Start Streamlit app

```powershell
$env:ADMIN_API_URL="http://127.0.0.1:8000"
streamlit run app.py
```

Endpoints:

- Chat UI: http://localhost:8501
- Admin API docs: http://127.0.0.1:8000/docs
- MCP health: http://127.0.0.1:8100/health

## Stage 4 Workflow Execution

Run one orchestration flow from CLI:

```powershell
python scripts/run_stage4_workflow.py RES-0001 approve --reason "Slot available"
```

Allowed decisions:

- approve
- reject
- accept_cancellation

## Testing and Quality

### Run full suite

```powershell
pytest -v
```

### Run focused Stage 3 + Stage 4 tests

```powershell
pytest tests/test_admin_api.py tests/test_confirmed_writer.py tests/test_mcp_server.py tests/test_orchestration.py -v
```

### Coverage run

```powershell
pytest --cov=src --cov-report=term-missing --cov-report=xml
```

## Load Testing

Load testing runner and guide are included.

Run:

```powershell
python scripts/run_load_tests.py --requests 30 --concurrency 10 --admin-api-url "http://127.0.0.1:8000" --mcp-url "http://127.0.0.1:8100" --mcp-token "change-this-token" --report-path "docs/reports/load_test_report.md"
```

Artifacts:

- Guide: docs/reports/LOAD_TESTING.md
- Report: docs/reports/load_test_report.md

## CI/CD

GitHub Actions workflow included:

- .github/workflows/ci.yml

Pipeline includes:

- Multi-version Python test job
- Lint job
- Stage 1-4 test modules in CI command

## Security Notes

- Input validation and blocked topic filtering
- PII detection and response sanitization
- MCP API token validation
- Idempotent confirmed reservation write handling

