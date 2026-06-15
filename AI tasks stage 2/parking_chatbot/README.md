# SmartPark Chatbot - Stage 1 & Stage 2

An intelligent parking chatbot powered by **LangChain**, **Ollama**, and **ChromaDB**, featuring a **Streamlit** UI with RAG (Retrieval-Augmented Generation), interactive reservation flow, guardrails/PII protection, and performance evaluation.

---

##  Table of Contents
- [Features](#features)
- [Architecture](#architecture)
- [Stage 1 Summary](#stage-1-summary)
- [Stage 2 End-to-End Flow](#stage-2-end-to-end-flow)
- [Project Structure](#project-structure)
- [Setup](#setup)
- [Usage](#usage)
- [Running Tests](#running-tests)
- [RAG Evaluation](#rag-evaluation)
- [Guardrails](#guardrails)

---

## Features

| Feature | Description |
|---|---|
| RAG Chatbot | Retrieval-Augmented Generation using ChromaDB vector store |
| Interactive UI | Streamlit chat interface with admin reservation management |
| Reservation Flow | Guided reservation form with validation and cancellation |
| Human-in-the-Loop | Dedicated admin approval agent + REST API decision channel |
| Guardrails | PII detection, prompt injection blocking, content filtering |
| Evaluation | Precision@K, Recall@K, and latency measurement |
| Tests | pytest tests for core modules (guardrails, reservation, storage, RAG, evaluation) |

---

## Architecture

```
User (Browser)
     │
     ▼
Streamlit UI (app.py)
     │
     ├── Guardrails (validate input / sanitize output)
     │
     ├── Reservation Manager (multi-step form flow)
     │
     ├── Stage 2 Admin Escalation
     │       ├── AdminApprovalAgent (LangChain prompt-based second agent)
     │       ├── Admin Queue + Decision Log (File JSON or SQLite via backend switch)
     │       └── FastAPI Admin Channel (/admin/requests/...)
     │
     └── ParkingChatbot
              │
              ├── LCEL RAG Chain (LangChain)
              │       ├── ChatOllama (LLM)
              │       └── ChromaDB Retriever
              │               └── parking_info.txt (embedded)
              └── Chat History Window
```

---

## Stage 1 Summary

Stage 1 delivers a complete RAG-based parking assistant with safety and evaluation.

What is implemented:
1. RAG architecture:
     - Implemented through `src/chatbot.py` and `src/rag.py`.
     - User queries are answered using retrieved context from ChromaDB.
2. Vector database integration:
     - ChromaDB persistence is used for parking knowledge indexing and retrieval.
     - Source knowledge is loaded from `data/parking_info.txt`.
3. Interactive reservation support:
     - Multi-step reservation collection flow in `src/reservation.py`.
     - Streamlit UI orchestration in `app.py`.
4. Guardrails and data protection:
     - Input validation, content filtering, prompt-injection checks, and PII sanitization in `src/guardrails.py`.
5. Evaluation:
     - Retrieval quality and performance metrics (Precision@K, Recall@K, latency) in `src/evaluation.py`.
     - CLI execution via `scripts/run_evaluation.py`.

Stage 1 outcome:
- Working chatbot for parking information and reservation interaction.
- Data protection functionality enabled by guardrails.
- Evaluation pipeline and report generation support.

---

## Stage 2 End-to-End Flow

Stage 2 introduces a human-in-the-loop approval workflow with an admin-facing second agent and REST API channel.

### End-to-end lifecycle (User -> Admin -> Final Status)

1. User submits reservation in Streamlit:
     - The first agent collects all reservation details in guided steps.
     - On confirmation, reservation is persisted through `src/storage.py`.

2. Reservation is escalated for human review:
     - `src/storage.py` calls `enqueue_admin_request(...)` in `src/admin_channel.py`.
     - A queue item is created with reservation snapshot, request type, and admin-facing summary message from `src/admin_agent.py`.

3. Admin views pending requests:
     - Admin service runs from `scripts/run_admin_api.py`.
     - `GET /admin/requests` returns pending/processed requests.
     - `GET /admin/requests/{reservation_id}` returns reservation details plus review context.

4. Admin submits decision:
     - `POST /admin/requests/{reservation_id}/decision` accepts `approve`, `reject`, or `accept_cancellation`.
     - `src/admin_agent.py` normalizes/validates decision semantics.

5. System applies reservation status transition:
     - `src/admin_api.py` maps decision to target status and calls `update_reservation_status(...)` in `src/storage.py`.
     - Transition safeguards are enforced (for example, cancelled state protections).

6. Queue and audit trail are updated:
     - Request is marked processed via `mark_admin_request_processed(...)`.
     - Decision event is appended via `append_admin_decision_log(...)`.

7. Persistent backend behavior:
     - Dynamic data backend is selectable using:
       - `STORAGE_BACKEND=file|sqlite`
       - `STORAGE_SQLITE_PATH=...`
     - File backend (JSON/CSV) remains default and fallback.
     - SQLite backend is supported via `src/storage_sqlite.py` and migration script `scripts/migrate_to_sqlite.py`.

### Stage 2 capabilities delivered

- Second admin interaction agent using LangChain (`src/admin_agent.py`).
- Reservation escalation to administrator through queueing (`src/admin_channel.py`).
- Admin decision intake via REST API (`src/admin_api.py`).
- Integrated status updates, decision logging, and cancellation handling across the reservation lifecycle.

---

## Project Structure

```
parking_chatbot/
├── app.py                   # Streamlit UI entrypoint
├── requirements.txt         # Python dependencies
├── pytest.ini               # pytest configuration
├── .env.example             # Environment variable template
│
├── data/
│   └── parking_info.txt     # SmartPark knowledge base
│
├── src/
│   ├── __init__.py
│   ├── rag.py               # Vector store + document retrieval
│   ├── chatbot.py           # Core chatbot with RAG chain
│   ├── admin_agent.py       # LangChain-based second agent for admin review
│   ├── admin_channel.py     # Queue + decision log persistence
│   ├── admin_api.py         # FastAPI endpoints for admin decisions
│   ├── reservation.py       # Multi-step reservation manager
│   ├── guardrails.py        # PII detection + content filtering
│   └── evaluation.py        # Precision@K, Recall@K evaluation
│
├── scripts/
│   ├── build_vectorstore.py # One-time vector DB builder
│   ├── run_admin_api.py     # Run Stage 2 admin REST channel
│   └── run_evaluation.py    # CLI evaluation runner
│
└── tests/
    ├── conftest.py
    ├── test_guardrails.py
    ├── test_reservation.py
    ├── test_evaluation.py
    └── test_rag.py
```

---

## Setup

### Prerequisites
- Python 3.10+
- Ollama running locally with a chat model and embedding model

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd parking_chatbot
```

### 2. Create a virtual environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env and set OLLAMA_BASE_URL and model names if needed
```

### 5. Build the vector store (first time only)
```bash
python scripts/build_vectorstore.py
```

### 6. Dynamic storage backend (optional SQLite)
Default dynamic persistence uses JSON/CSV files.

To migrate existing dynamic data to SQLite:
```bash
python scripts/migrate_to_sqlite.py
```

To run with SQLite backend:
```bash
# PowerShell
$env:STORAGE_BACKEND="sqlite"
$env:STORAGE_SQLITE_PATH="./data/reservations/reservations.db"
streamlit run app.py
```

To run with file backend explicitly:
```bash
# PowerShell
$env:STORAGE_BACKEND="file"
streamlit run app.py
```

---

## Usage

### Start the Streamlit app
```bash
streamlit run app.py
```

### Start the Stage 2 Admin API channel
```bash
python scripts/run_admin_api.py
```

Default API URL: `http://127.0.0.1:8000`

Key endpoints:
- `GET /health`
- `GET /admin/requests`
- `GET /admin/requests/{reservation_id}`
- `POST /admin/requests/{reservation_id}/decision`

The app will open at `http://localhost:8501`.

### Quick start tips
- Use **Quick Actions** in the sidebar for common queries
- Type **"reserve"** or **"book a spot"** to start the reservation flow
- Use **"Check Reservation Status"** quick action (or type "check my reservation status") to open status lookup
- Click **"Run RAG Evaluation"** in the sidebar to see performance metrics
- Click **"New Conversation"** to reset the chat

---

## Running Tests

```bash
# Run all tests
pytest

# Run specific module tests
pytest tests/test_guardrails.py -v
pytest tests/test_reservation.py -v
pytest tests/test_evaluation.py -v
pytest tests/test_rag.py -v

# Run with coverage
pip install pytest-cov
pytest --cov=src --cov-report=html
```

---

## RAG Evaluation

Run from the command line:
```bash
python scripts/run_evaluation.py
```

Or click **"Run RAG Evaluation"** in the Streamlit sidebar.

**Metrics used:**
- **Precision@K**: Fraction of retrieved documents containing relevant information
- **Recall@K**: Fraction of expected keywords found across retrieved documents
- **Latency**: Time taken to retrieve documents (milliseconds)

---

## Guardrails

The system implements multiple layers of data protection:

| Layer | What it prevents |
|---|---|
| Input validation | Empty, too-long, or malformed inputs |
| Prompt injection detection | "ignore previous instructions", "jailbreak", etc. |
| PII detection | Credit cards, SSNs, emails, phone numbers in responses |
| Harmful content filter | Violent or illegal content keywords |
| Off-topic filter | Redirects non-parking queries back to parking topics |
| Response sanitization | Scrubs any accidental PII from LLM output |

---

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Chat model to use | `llama3` |
| `OLLAMA_EMBEDDING_MODEL` | Embedding model | `nomic-embed-text` |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | `./chroma_db` |
| `ENABLE_PII_DETECTION` | Toggle PII detection | `true` |
| `STORAGE_BACKEND` | Dynamic storage backend selector (`file` or `sqlite`) | `file` |
| `STORAGE_SQLITE_PATH` | SQLite DB file path for dynamic data | `./data/reservations/reservations.db` |

---

## Stage 1 Checklist Mapping

1. Basic RAG architecture for chatbot interaction: Implemented in src/chatbot.py and src/rag.py.
2. Vector database integration: Implemented with ChromaDB persistence in src/rag.py.
3. Interactive features:
     - Information responses via RAG chat.
     - Reservation collection via Streamlit reservation forms, including slot selection, modification, and cancellation.
4. Guard rails mechanism:
     - Input validation, blocked-topic filtering, harmful-content filtering, and PII sanitization in src/guardrails.py.
5. Evaluation of RAG system:
     - Performance and retrieval quality metrics (Precision@K, Recall@K, latency) implemented in src/evaluation.py and scripts/run_evaluation.py.

Deliverables included in this repository:
- Working chatbot implementation
- Data protection functionality
- Evaluation report generation capability

---

## Stage 2 Checklist Mapping

1. Create a second agent using LangChain:
     - Implemented in `src/admin_agent.py` using LangChain prompt templates for admin review packaging and decision normalization.
2. Send reservation request to admin and receive confirm/refuse:
     - Reservation escalation queue implemented in `src/admin_channel.py`.
     - Admin response channel implemented via REST API in `src/admin_api.py`.
3. Integrate first and second agents:
     - Reservation lifecycle in `src/storage.py` automatically enqueues:
       - new reservation approvals,
       - modification re-approvals,
       - cancellation acceptance requests.
4. Outcome:
     - Human-in-the-loop workflow is automated through queue + API decision handling.

Stage 2 tests:
- `tests/test_admin_agent.py`
- `tests/test_admin_channel.py`
- `tests/test_admin_api.py`
