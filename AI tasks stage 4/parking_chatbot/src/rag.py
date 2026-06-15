"""
RAG system for parking chatbot - handles document ingestion and retrieval.
"""

import os
import shutil
from pathlib import Path
from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings
from dotenv import load_dotenv

load_dotenv()


DATA_DIR = Path(__file__).parent.parent / "data"
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


def load_documents() -> List[Document]:
    """Load parking information documents from the data directory."""
    documents = []
    for txt_file in DATA_DIR.glob("*.txt"):
        loader = TextLoader(str(txt_file), encoding="utf-8")
        docs = loader.load()
        documents.extend(docs)
    return documents


def split_documents(documents: List[Document]) -> List[Document]:
    """Split documents into chunks for better retrieval."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(documents)


def build_vectorstore(persist_dir: str = CHROMA_PERSIST_DIR) -> Chroma:
    """Build and persist the Chroma vector store from documents."""
    documents = load_documents()
    chunks = split_documents(documents)

    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL, base_url=OLLAMA_BASE_URL)
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_dir,
    )
    return vectorstore


def _reset_persist_dir(persist_dir: str) -> None:
    persist_path = Path(persist_dir)
    if persist_path.exists():
        shutil.rmtree(persist_path, ignore_errors=True)


def _data_files_newer_than_store(persist_dir: str) -> bool:
    """Return True when any source .txt file is newer than the persisted vector store."""
    persist_path = Path(persist_dir)
    if not persist_path.exists() or not any(persist_path.iterdir()):
        return True

    try:
        store_mtime = max(p.stat().st_mtime for p in persist_path.rglob("*"))
    except ValueError:
        return True

    for txt_file in DATA_DIR.glob("*.txt"):
        if txt_file.stat().st_mtime > store_mtime:
            return True
    return False


def load_vectorstore(persist_dir: str = CHROMA_PERSIST_DIR) -> Chroma:
    """Load an existing Chroma vector store or build it if not present."""
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL, base_url=OLLAMA_BASE_URL)
    persist_path = Path(persist_dir)
    if persist_path.exists() and any(persist_path.iterdir()):
        try:
            if _data_files_newer_than_store(persist_dir):
                _reset_persist_dir(persist_dir)
                return build_vectorstore(persist_dir)
            vectorstore = Chroma(persist_directory=persist_dir, embedding_function=embeddings)
            if vectorstore._collection.count() > 0:
                return vectorstore
        except Exception:
            _reset_persist_dir(persist_dir)
    return build_vectorstore(persist_dir)


def get_retriever(k: int = 4):
    """Return a retriever from the vector store."""
    vectorstore = load_vectorstore()
    return vectorstore.as_retriever(search_type="similarity", search_kwargs={"k": k})
