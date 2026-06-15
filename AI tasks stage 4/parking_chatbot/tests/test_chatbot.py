"""Tests for chatbot helper logic and intent routing."""

from src.chatbot import detect_reservation_action, is_parking_related, format_docs
from langchain_core.documents import Document


def test_detect_reservation_action_variants():
    assert detect_reservation_action("I want to reserve a parking spot") == "reserve"
    assert detect_reservation_action("Please modify my reservation") == "modify"
    assert detect_reservation_action("Cancel my booking") == "cancel"


def test_is_parking_related_filters_queries():
    assert is_parking_related("What are parking prices in zone A?") is True
    assert is_parking_related("Write me a poem about oceans") is False


def test_format_docs_joins_document_content():
    docs = [Document(page_content="Line one"), Document(page_content="Line two")]
    out = format_docs(docs)
    assert "Line one" in out
    assert "Line two" in out
