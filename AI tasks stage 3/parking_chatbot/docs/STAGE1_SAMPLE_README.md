# SmartPark Chatbot - Stage 1 Submission README

## 1. Project Summary
SmartPark Chatbot is a Retrieval-Augmented Generation (RAG) assistant for parking support. It answers parking-related user questions, handles reservation workflows, applies data-protection guardrails, and provides evaluation metrics (Precision@K, Recall@K, and latency).

## 2. Stage 1 Scope Coverage
1. Basic RAG architecture implemented.
2. Vector database integration implemented.
3. Interactive features implemented:
   - Parking Q&A
   - Reservation create/modify/cancel
4. Guard rails implemented:
   - Input validation
   - Blocked-topic filtering
   - Harmful-content checks
   - PII detection/redaction
5. Evaluation implemented:
   - Precision@K
   - Recall@K
   - Retrieval latency

## 3. Technology Stack
- Python
- Streamlit
- LangChain
- Ollama (chat + embeddings)
- ChromaDB
- Pytest

## 4. Repository Structure
- app.py: Streamlit UI and admin panel
- src/chatbot.py: RAG chatbot orchestration
- src/rag.py: document loading, chunking, embeddings, vector retrieval
- src/guardrails.py: safety and privacy filters
- src/storage.py: reservation persistence and integrity checks
- src/evaluation.py: retrieval quality and latency evaluation
- tests/: automated test suite

## 5. Setup
1. Create virtual environment.
2. Install dependencies using requirements.txt.
3. Ensure Ollama is running with configured models.
4. Run vectorstore build script once.

## 6. Run
- Start app: streamlit run app.py
- Run tests: pytest
- Run evaluation: python scripts/run_evaluation.py

## 7. Quality and Security Notes
- Duplicate slot and duplicate vehicle identity protections are enforced.
- Reservation statuses are color coded in admin view.
- Sensitive data patterns are redacted before output.

## 8. Expected Deliverables for Review
- Source repository link (GitHub/EPAM GitLab)
- Working application screenshots
- Stage 1 evaluation report
- This README and sample presentation
