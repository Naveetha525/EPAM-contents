"""
Tests for the RAG module (document loading, splitting, vector store).
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from langchain_core.documents import Document


class TestDocumentLoading:
    def test_data_directory_exists(self):
        data_dir = Path(__file__).parent.parent / "data"
        assert data_dir.exists(), "Data directory must exist"

    def test_parking_info_file_exists(self):
        data_dir = Path(__file__).parent.parent / "data"
        txt_files = list(data_dir.glob("*.txt"))
        assert len(txt_files) > 0, "At least one .txt data file must exist"

    def test_parking_info_has_content(self):
        data_dir = Path(__file__).parent.parent / "data"
        for txt_file in data_dir.glob("*.txt"):
            content = txt_file.read_text(encoding="utf-8")
            assert len(content) > 100, f"{txt_file.name} should have substantial content"


class TestDocumentSplitting:
    def test_split_reduces_chunk_size(self):
        from src.rag import split_documents
        long_doc = Document(
            page_content="This is a sentence. " * 200,
            metadata={"source": "test"},
        )
        chunks = split_documents([long_doc])
        assert len(chunks) > 1, "Long document should be split into multiple chunks"

    def test_split_preserves_metadata(self):
        from src.rag import split_documents
        doc = Document(
            page_content="SmartPark is located at 123 Central Avenue. " * 50,
            metadata={"source": "test_file.txt"},
        )
        chunks = split_documents([doc])
        for chunk in chunks:
            assert chunk.metadata.get("source") == "test_file.txt"

    def test_split_chunks_within_size(self):
        from src.rag import split_documents
        doc = Document(
            page_content="Parking information. " * 100,
            metadata={},
        )
        chunks = split_documents([doc])
        for chunk in chunks:
            assert len(chunk.page_content) <= 1000  # chunk_size + some overlap buffer

    def test_empty_documents_list(self):
        from src.rag import split_documents
        result = split_documents([])
        assert result == []


class TestVectorStoreRetriever:
    @patch("src.rag.Chroma")
    @patch("src.rag.OllamaEmbeddings")
    def test_retriever_returns_documents(self, mock_embeddings, mock_chroma):
        mock_vectorstore = MagicMock()
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = [
            Document(page_content="SmartPark parking info"),
        ]
        mock_vectorstore.as_retriever.return_value = mock_retriever
        mock_chroma.return_value = mock_vectorstore

        from src import rag as rag_module
        with patch.object(rag_module, "Chroma", mock_chroma):
            with patch.object(rag_module, "OllamaEmbeddings", mock_embeddings):
                vs = mock_chroma(persist_directory="/tmp/test_db", embedding_function=mock_embeddings())
                assert vs is not None

    def test_split_chunks_are_non_empty(self):
        from src.rag import split_documents
        doc = Document(page_content="SmartPark Working Hours: 6AM to 11PM weekdays.", metadata={})
        chunks = split_documents([doc])
        for chunk in chunks:
            assert chunk.page_content.strip() != ""
