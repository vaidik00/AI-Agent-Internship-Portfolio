"""Unit tests for Project 3: Campus FAQ Agent."""

import sys
from pathlib import Path
import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from document_processor import DocumentChunk, PDFExtractionError, extract_and_chunk_pdf
from vector_store import CampusVectorStore


def test_extract_and_chunk_sample_pdf():
    pdf_path = PROJECT_DIR / "documents" / "campus_handbook.pdf"
    chunks = extract_and_chunk_pdf(pdf_path.read_bytes(), pdf_path.name)
    assert len(chunks) >= 3
    pages = {c.page_number for c in chunks}
    assert pages == {1, 2, 3}
    assert all(c.document_name == "campus_handbook.pdf" for c in chunks)


def test_corrupt_pdf_raises():
    with pytest.raises(PDFExtractionError):
        extract_and_chunk_pdf(b"not a pdf", "corrupt.pdf")


def test_vector_store_add_search_delete():
    store = CampusVectorStore(collection_name="test_campus_faq")
    chunks = [
        DocumentChunk("c1", "doc1.pdf", 1, "Minimum attendance is 75%."),
        DocumentChunk("c2", "doc1.pdf", 2, "Passing grade is 40%."),
    ]
    # Deterministic dummy 4-dim embeddings
    embs = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]]
    store.add_chunks(chunks, embs)
    assert store.list_documents() == ["doc1.pdf"]

    hits = store.search([1.0, 0.0, 0.0, 0.0], top_k=1)
    assert len(hits) == 1
    assert hits[0]["page_number"] == 1

    store.delete_document("doc1.pdf")
    assert store.list_documents() == []
