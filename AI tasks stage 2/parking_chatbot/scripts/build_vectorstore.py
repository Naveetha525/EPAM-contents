"""
Script to build the vector store from parking data.
Run once before starting the app: python scripts/build_vectorstore.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

from src.rag import build_vectorstore

if __name__ == "__main__":
    print("Building SmartPark vector store...")
    vs = build_vectorstore()
    print("Vector store built successfully!")
    print(f"Stored in: {Path('./chroma_db').resolve()}")
