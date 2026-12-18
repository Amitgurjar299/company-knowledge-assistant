import os
import logging
from pathlib import Path
from typing import List, Tuple
import tiktoken

logger = logging.getLogger(__name__)

CHUNK_SIZE = 500        # tokens per chunk
CHUNK_OVERLAP = 50      # token overlap between chunks


def extract_text_from_file(file_path: str) -> List[Tuple[str, int]]:
    """
    Extract text from a file.
    Returns: List of (text, page_number) tuples.
    """
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        return _extract_from_pdf(file_path)
    elif extension in [".txt", ".md"]:
        return _extract_from_txt(file_path)
    elif extension in [".docx", ".doc"]:
        return _extract_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: {extension}")


def _extract_from_pdf(file_path: str) -> List[Tuple[str, int]]:
    """Extract text from PDF with page numbers."""
    from pypdf import PdfReader

    pages = []
    try:
        reader = PdfReader(file_path)
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text()
            if text and text.strip():
                pages.append((text.strip(), page_num))
    except Exception as e:
        logger.error(f"PDF extraction error for {file_path}: {e}")
        raise
    return pages


def _extract_from_txt(file_path: str) -> List[Tuple[str, int]]:
    """Extract text from plain text file."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        # Split into pseudo-pages of ~3000 chars
        pages = []
        page_size = 3000
        for i, start in enumerate(range(0, len(content), page_size), start=1):
            chunk = content[start:start + page_size].strip()
            if chunk:
                pages.append((chunk, i))
        return pages
    except Exception as e:
        logger.error(f"Text extraction error for {file_path}: {e}")
        raise


def _extract_from_docx(file_path: str) -> List[Tuple[str, int]]:
    """Extract text from DOCX file."""
    from docx import Document

    try:
        doc = Document(file_path)
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)

        content = "\n".join(full_text)
        pages = []
        page_size = 3000
        for i, start in enumerate(range(0, len(content), page_size), start=1):
            chunk = content[start:start + page_size].strip()
            if chunk:
                pages.append((chunk, i))
        return pages
    except Exception as e:
        logger.error(f"DOCX extraction error for {file_path}: {e}")
        raise


def split_text_into_chunks(text: str, page_number: int) -> List[dict]:
    """
    Split text into overlapping token-based chunks.
    Returns list of dicts with content, page_number, token_count.
    """
    enc = tiktoken.get_encoding("cl100k_base")
    tokens = enc.encode(text)

    chunks = []
    start = 0

    while start < len(tokens):
        end = min(start + CHUNK_SIZE, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_text = enc.decode(chunk_tokens)

        if chunk_text.strip():
            chunks.append({
                "content": chunk_text.strip(),
                "page_number": page_number,
                "token_count": len(chunk_tokens)
            })

        if end >= len(tokens):
            break
        start += CHUNK_SIZE - CHUNK_OVERLAP

    return chunks


def process_document_to_chunks(file_path: str) -> List[dict]:
    """
    Full pipeline: extract text -> split into chunks.
    Returns list of chunk dicts ready for embedding.
    """
    pages = extract_text_from_file(file_path)
    all_chunks = []
    chunk_index = 0

    for text, page_number in pages:
        page_chunks = split_text_into_chunks(text, page_number)
        for chunk in page_chunks:
            chunk["chunk_index"] = chunk_index
            all_chunks.append(chunk)
            chunk_index += 1

    logger.info(f"Processed {file_path}: {len(pages)} pages, {len(all_chunks)} chunks")
    return all_chunks
