# SmartPark Chatbot 

## Stage Summary

### Stage 1 

- Built a parking chatbot with Retrieval-Augmented Generation (RAG) using LangChain + ChromaDB.
- Added Streamlit-based interactive reservation flow.
- Added guardrails for validation, PII protection, and blocked unsafe/off-topic prompts.
- Added evaluation utilities (precision/recall/latency) for retrieval quality.

### Stage 2 

- Added a second admin-focused agent for reservation review messaging and decision parsing.
- Added admin queue and decision logging plus REST API for approve/reject/cancellation acceptance.
- Integrated reservation lifecycle with admin escalation for creation/modification/cancellation flows.

### Stage 3 

Stage 3 ensures that once admin approval is completed, the reservation is securely recorded in the required confirmed output format with reliability fallbacks.

## Stage 3 End-to-End Architecture

```
User (Browser)
  -> Streamlit App (app.py)
     -> Reservation Manager (src/reservation.py)
        -> Dynamic Storage API (src/storage.py)
           -> Backend selector via env:
              - file backend (JSON/CSV)
              - sqlite backend (SQLite DB)
        -> Admin queue event (src/admin_channel.py)

Admin reviewer
  -> Admin API (src/admin_api.py)
     -> read pending queue
     -> parse decision via AdminApprovalAgent (src/admin_agent.py)
     -> update reservation status (src/storage.py)
     -> Stage 3 processing trigger:
        1) Try MCP server call (src/mcp_server.py)
        2) If unavailable, fallback to local writer (src/confirmed_writer.py)

Confirmed output
  -> data/reservations/confirmed_reservations.txt
  -> data/reservations/confirmed_reservations_index.json (dedup index)
```

## Stage 3 Data and Persistence Model

Static knowledge data:
- Stored in vector DB (ChromaDB) for semantic retrieval.

Dynamic operational data:
- Reservations, admin queue, admin decisions.
- Storage backend controlled by environment variables:
  - STORAGE_BACKEND=file|sqlite
  - STORAGE_SQLITE_PATH=path/to/db

When sqlite mode is enabled:
- Existing JSON/CSV data can be migrated into SQLite.
- New live app actions (new reservations, updates, cancellations, admin decisions) are written to SQLite.
- File backend remains available as fallback and default mode.

## Stage 3 Request Flow (Step-by-Step)

1. User submits reservation in Streamlit.
2. Reservation is validated and saved through src/storage.py.
3. Reservation is queued for admin review via src/admin_channel.py.
4. Admin decides using Admin API endpoint:
   - POST /admin/requests/{reservation_id}/decision
5. API applies decision/status transition rules.
6. If approved and confirmed:
   - Admin API attempts secure MCP write first.
   - On MCP failure, local fallback writer records the reservation.
7. Confirmed writer enforces write-once behavior using reservation index.

## Stage 3 Security and Reliability Controls

- MCP endpoint protected by API token (X-API-Key).
- Input/output sanitization for confirmed writer payload formatting safety.
- Status-transition rules enforced in storage layer.
- Duplicate confirmed writes prevented by index tracking.
- Reliable fallback path ensures business completion even if MCP service is down.

## Setup and Run

From project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Optional first-time vector build:

```powershell
python scripts/build_vectorstore.py
```

## SQLite Migration (Dynamic Data)

```powershell
$env:STORAGE_BACKEND="sqlite"
$env:STORAGE_SQLITE_PATH="data/reservations/reservations.db"
python scripts/migrate_storage_to_sqlite.py
```

Migration notes:
- Imports existing reservations from JSON/CSV and admin queue/decisions JSON.
- Idempotent: safe to re-run.

## Runtime Commands (Stage 3)

Terminal 1 (MCP server):

```powershell
$env:MCP_API_TOKEN="change-this-token"
$env:STORAGE_BACKEND="sqlite"
$env:STORAGE_SQLITE_PATH="data/reservations/reservations.db"
python scripts/run_mcp_server.py
```

Terminal 2 (Admin API):

```powershell
$env:MCP_API_TOKEN="change-this-token"
$env:MCP_SERVER_URL="http://127.0.0.1:8100"
$env:STORAGE_BACKEND="sqlite"
$env:STORAGE_SQLITE_PATH="data/reservations/reservations.db"
python scripts/run_admin_api.py
```

Terminal 3 (Chatbot UI):

```powershell
$env:STORAGE_BACKEND="sqlite"
$env:STORAGE_SQLITE_PATH="data/reservations/reservations.db"
streamlit run app.py
```

## Key Files

- app.py
- src/chatbot.py
- src/rag.py
- src/guardrails.py
- src/reservation.py
- src/storage.py
- src/storage_sqlite.py
- src/admin_agent.py
- src/admin_channel.py
- src/admin_channel_sqlite.py
- src/admin_api.py
- src/mcp_server.py
- src/confirmed_writer.py
- scripts/migrate_storage_to_sqlite.py

## Tests

Run all tests:

```powershell
pytest -v
```

Core stage coverage includes:
- Stage 1: guardrails, reservation basics, RAG, evaluation
- Stage 2: admin agent, admin channel, admin API decision flow
- Stage 3: MCP security path, confirmed-writer behavior, sqlite backend compatibility and migration idempotency
