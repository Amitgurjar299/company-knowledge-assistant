import pytest
import os
import tempfile
from app.document_processor import (
    split_text_into_chunks,
    process_document_to_chunks,
    _extract_from_txt
)


def test_split_text_into_chunks_basic():
    text = "This is a test document. " * 100
    chunks = split_text_into_chunks(text, page_number=1)
    assert len(chunks) > 0
    for chunk in chunks:
        assert "content" in chunk
        assert "page_number" in chunk
        assert "token_count" in chunk
        assert chunk["page_number"] == 1
        assert chunk["token_count"] <= 550  # CHUNK_SIZE + small buffer


def test_split_text_into_chunks_small_text():
    text = "Short text."
    chunks = split_text_into_chunks(text, page_number=2)
    assert len(chunks) == 1
    assert chunks[0]["content"] == "Short text."
    assert chunks[0]["page_number"] == 2


def test_split_text_empty():
    chunks = split_text_into_chunks("", page_number=1)
    assert len(chunks) == 0


def test_extract_from_txt():
    with tempfile.NamedTemporaryFile(
        mode='w', suffix='.txt', delete=False, encoding='utf-8'
    ) as f:
        f.write("Hello World\nThis is test content.\n" * 100)
        tmp_path = f.name

    try:
        pages = _extract_from_txt(tmp_path)
        assert len(pages) > 0
        for text, page_num in pages:
            assert isinstance(text, str)
            assert isinstance(page_num, int)
            assert page_num >= 1
    finally:
        os.unlink(tmp_path)


def test_process_document_to_chunks_txt():
    with tempfile.NamedTemporaryFile(
        mode='w', suffix='.txt', delete=False, encoding='utf-8'
    ) as f:
        f.write(
            "ACME Corp Leave Policy\n\n"
            "Section 1: Casual Leave\n"
            "Employees are entitled to 12 casual leaves per year.\n"
            "Casual leave can be taken in half-day increments.\n\n"
            "Section 2: Sick Leave\n"
            "Employees are entitled to 15 sick leaves per year.\n" * 20
        )
        tmp_path = f.name

    try:
        chunks = process
