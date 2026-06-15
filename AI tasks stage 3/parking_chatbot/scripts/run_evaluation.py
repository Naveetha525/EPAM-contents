"""
Script to run the RAG evaluation report.
Run: python scripts/run_evaluation.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

from src.rag import get_retriever
from src.evaluation import run_evaluation, print_evaluation_report

if __name__ == "__main__":
    print("Initializing retriever...")
    retriever = get_retriever(k=4)

    print("Running evaluation...")
    results = run_evaluation(retriever)

    report = print_evaluation_report(results)
    print(report)

    # Save to file
    report_path = Path("evaluation_report.txt")
    report_path.write_text(report)
    print(f"\nReport saved to: {report_path.resolve()}")
