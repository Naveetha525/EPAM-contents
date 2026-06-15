"""
RAG evaluation module - measures retrieval quality using Precision@K and Recall@K.
"""

import time
from typing import List, Dict, Any
from dataclasses import dataclass

from langchain_core.documents import Document


@dataclass
class EvalResult:
    query: str
    retrieved_docs: List[str]
    expected_keywords: List[str]
    precision_at_k: float
    recall_at_k: float
    latency_ms: float
    relevant_count: int
    retrieved_count: int


# Ground-truth evaluation set: (query, expected_keywords_in_answers)
EVAL_DATASET = [
    {
        "query": "What are the working hours of SmartPark?",
        "keywords": ["monday", "friday", "6:00", "11:00 pm", "saturday", "sunday"],
    },
    {
        "query": "What is the hourly parking rate for standard vehicles?",
        "keywords": ["2.50", "standard", "hour"],
    },
    {
        "query": "Where is SmartPark located?",
        "keywords": ["central avenue", "downtown", "city center"],
    },
    {
        "query": "How many parking spaces are available in Zone A?",
        "keywords": ["100", "zone a", "ground floor"],
    },
    {
        "query": "Do you offer EV charging stations?",
        "keywords": ["ev", "electric", "charging", "30"],
    },
    {
        "query": "What is the monthly rate for premium covered parking?",
        "keywords": ["400", "premium", "month"],
    },
    {
        "query": "How can I make a reservation?",
        "keywords": ["name", "vehicle", "reservation", "confirm"],
    },
    {
        "query": "What is the cancellation policy?",
        "keywords": ["cancel", "refund", "2 hours"],
    },
]


def compute_precision_recall(retrieved_docs: List[Document], keywords: List[str]) -> Dict[str, float]:
    """Compute Precision@K and Recall@K based on keyword presence in retrieved docs."""
    combined_text = " ".join(doc.page_content.lower() for doc in retrieved_docs)
    
    relevant_retrieved = sum(1 for kw in keywords if kw.lower() in combined_text)
    total_keywords = len(keywords)
    total_docs = len(retrieved_docs)

    # Precision: fraction of retrieved docs that contain at least one keyword
    doc_relevance = [
        any(kw.lower() in doc.page_content.lower() for kw in keywords)
        for doc in retrieved_docs
    ]
    precision = sum(doc_relevance) / total_docs if total_docs > 0 else 0.0

    # Recall: fraction of keywords found in retrieved docs
    recall = relevant_retrieved / total_keywords if total_keywords > 0 else 0.0

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "relevant_count": relevant_retrieved,
        "retrieved_count": total_docs,
    }


def run_evaluation(retriever) -> List[EvalResult]:
    """Run the full evaluation suite and return results."""
    results = []

    for item in EVAL_DATASET:
        query = item["query"]
        keywords = item["keywords"]

        start = time.time()
        try:
            retrieved_docs = retriever.invoke(query)
        except Exception as exc:
            err = str(exc).lower()
            if "hnsw" in err or "nothing found on disk" in err:
                # Recover from corrupted/incomplete persisted Chroma index.
                from .rag import build_vectorstore, get_retriever

                build_vectorstore()
                retriever = get_retriever(k=4)
                retrieved_docs = retriever.invoke(query)
            else:
                raise
        latency_ms = round((time.time() - start) * 1000, 2)

        metrics = compute_precision_recall(retrieved_docs, keywords)
        doc_texts = [doc.page_content[:200] for doc in retrieved_docs]

        result = EvalResult(
            query=query,
            retrieved_docs=doc_texts,
            expected_keywords=keywords,
            precision_at_k=metrics["precision"],
            recall_at_k=metrics["recall"],
            latency_ms=latency_ms,
            relevant_count=metrics["relevant_count"],
            retrieved_count=metrics["retrieved_count"],
        )
        results.append(result)

    return results


def print_evaluation_report(results: List[EvalResult]) -> str:
    """Format evaluation results as a readable report."""
    lines = ["=" * 60, "RAG EVALUATION REPORT", "=" * 60, ""]

    avg_precision = sum(r.precision_at_k for r in results) / len(results)
    avg_recall = sum(r.recall_at_k for r in results) / len(results)
    avg_latency = sum(r.latency_ms for r in results) / len(results)

    for i, r in enumerate(results, 1):
        lines.append(f"Query {i}: {r.query}")
        lines.append(f"  Precision@K : {r.precision_at_k:.2%}")
        lines.append(f"  Recall@K    : {r.recall_at_k:.2%}")
        lines.append(f"  Latency     : {r.latency_ms:.1f}ms")
        lines.append(f"  Keywords matched: {r.relevant_count}/{len(r.expected_keywords)}")
        lines.append("")

    lines += [
        "-" * 60,
        "SUMMARY",
        "-" * 60,
        f"Average Precision@K : {avg_precision:.2%}",
        f"Average Recall@K    : {avg_recall:.2%}",
        f"Average Latency     : {avg_latency:.1f}ms",
        f"Total Queries       : {len(results)}",
        "=" * 60,
    ]
    return "\n".join(lines)
