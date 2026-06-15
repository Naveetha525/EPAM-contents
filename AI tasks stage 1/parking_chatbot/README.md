# SmartPark Chatbot - Stage 1 (RAG System)

## 1. Introduction

This project implements Stage 1 of the technical assignment "Development of a Chatbot for Parking Space Reservation".

The long-term assignment vision is a multi-stage intelligent assistant that can:
- provide parking information to users
- collect reservation details in an interactive chat flow
- protect sensitive data
- support human-in-the-loop confirmation in later stages

This repository focuses on Stage 1 only: a working RAG-based chatbot foundation with guardrails, reservation input flow, and evaluation.

Stage 1 outcomes delivered in this repository:
- functional chatbot for parking Q and A
- vector-search knowledge retrieval
- reservation data collection workflow
- sensitive data protection mechanisms
- evaluation report with retrieval quality and latency metrics

## 2. Stage 1 Scope

This README documents Stage 1 only.

Implemented in Stage 1:
- core chatbot architecture with RAG
- vector database integration for parking knowledge retrieval
- interactive reservation data collection
- guardrails and sensitive-data filtering
- evaluation with Precision@K, Recall@K, and latency

## 3. Project Architecture

### 3.1 Architecture Overview

The solution follows a Retrieval-Augmented Generation architecture:
- a retrieval layer fetches relevant parking knowledge from a vector database
- an LLM layer generates user-facing responses using retrieved context
- guardrails filter and sanitize unsafe or sensitive content
- a reservation workflow collects booking details through guided interaction

### 3.2 Component View

```text
User
  -> Streamlit UI (app.py)
     -> Request router
        -> Input guardrails (src/guardrails.py)
        -> Intent handling
           -> Information Q and A path
              -> RAG chatbot chain (src/chatbot.py)
                 -> Retriever (src/rag.py)
                    -> Chroma vector store (chroma_db/)
                    -> Source docs (data/parking_info.txt)
           -> Reservation path
              -> Reservation flow manager (src/reservation.py)
              -> Reservation persistence (src/storage.py)
              -> Pricing helpers (src/pricing.py)
     -> Output guardrails and sanitization (src/guardrails.py)

Evaluation path:
  scripts/run_evaluation.py
    -> src/evaluation.py
    -> src/rag.py retriever
    -> evaluation_report.txt
```

### 3.3 Data Strategy (Stage 1)

Current Stage 1 implementation stores parking knowledge in the vector store for semantic retrieval.

The task specification also suggests a possible enhancement:
- static data in the vector database (parking info, location, process)
- dynamic data in SQL (availability, prices, working hours)

This repository implements the required Stage 1 baseline and can be extended to that hybrid model in next stages.

## 4. Tech Stack

- Python
- LangChain
- LangGraph (dependency included)
- ChromaDB (vector database)
- Ollama embeddings + chat model
- Streamlit UI
- pytest for automated tests

Main dependencies are listed in requirements.txt.

## 5. Project Structure (Stage 1 Relevant)

```text
parking_chatbot/
  app.py
  requirements.txt
  pytest.ini
  evaluation_report.txt
  data/
    parking_info.txt
  scripts/
    build_vectorstore.py
    run_evaluation.py
  src/
    chatbot.py
    rag.py
    guardrails.py
    reservation.py
    evaluation.py
    pricing.py
    storage.py
  tests/
    test_guardrails.py
    test_reservation.py
    test_rag.py
    test_evaluation.py
    test_storage.py
```

## 6. Setup

### 6.1 Prerequisites

- Python 3.10+
- Ollama running locally
- An Ollama chat model and embedding model available

### 6.2 Create environment and install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 6.3 Environment variables

Create a .env file in parking_chatbot/ with values like:

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
CHROMA_PERSIST_DIR=./chroma_db
STORAGE_BACKEND=file
STORAGE_SQLITE_PATH=./data/reservations/reservations.db
```

Dynamic storage options:
- `STORAGE_BACKEND=file` (default): reservation data in JSON/CSV
- `STORAGE_BACKEND=sqlite`: reservation data in SQLite DB

### 6.4 Build vector store

```powershell
python scripts/build_vectorstore.py
```

### 6.5 Migrate dynamic reservation data to SQLite (optional)

Run migration from existing JSON file into SQLite:

```powershell
python scripts/migrate_reservations_to_sqlite.py --overwrite
```

Then enable SQLite backend for runtime:

```powershell
setx STORAGE_BACKEND sqlite
setx STORAGE_SQLITE_PATH "C:\path\to\parking_chatbot\data\reservations\reservations.db"
```

Restart your terminal (or VS Code terminal) after `setx` commands.

## 7. Run the Chatbot

```powershell
streamlit run app.py
```

After launch, open the local Streamlit URL shown in terminal.

## 8. Stage 1 Functional Coverage

### 8.1 Information Assistant

The chatbot answers parking questions such as:
- working hours
- prices
- location
- availability details in knowledge base
- parking policies

### 8.2 Reservation Data Collection

The chatbot supports interactive reservation collection:
- first name
- surname
- car number
- vehicle type
- reservation start and end date/time
- zone and slot selection
- submission confirmation

### 8.3 Guardrails and Data Protection

Implemented guardrails include:
- input validation
- blocked topic detection (prompt-injection and restricted requests)
- harmful-content keyword filtering
- PII detection and redaction (email, phone, card-like patterns, etc.)
- response sanitization before returning LLM output

## 9. Evaluation (Stage 1)

Run:

```powershell
python scripts/run_evaluation.py
```

This produces:
- per-query Precision@K
- per-query Recall@K
- retrieval latency (ms)
- summary averages
- output report in evaluation_report.txt

## 10. Testing

Run all tests:

```powershell
pytest -v
```

Run SQLite backend compatibility tests:

```powershell
pytest tests/test_storage_sqlite_backend.py -v
```

Run Stage 1 module tests individually:

```powershell
pytest tests/test_guardrails.py -v
pytest tests/test_reservation.py -v
pytest tests/test_rag.py -v
pytest tests/test_evaluation.py -v
pytest tests/test_storage.py -v
```

## 11. Stage 1 Requirement Mapping

1. Basic chatbot architecture using RAG:
   - implemented in src/chatbot.py and src/rag.py
2. Vector database integration:
   - implemented with Chroma persistence in src/rag.py
3. Interactive features:
   - information responses via RAG chain
   - reservation flow via src/reservation.py and app.py
4. Guardrails mechanism:
   - implemented in src/guardrails.py
5. Evaluation of RAG system:
   - implemented in src/evaluation.py and scripts/run_evaluation.py


