"""PDF text extraction and metadata-preserving chunking using PyMuPDF."""

from dataclasses import dataclass
from typing import List
import fitz  # PyMuPDF


class PDFExtractionError(Exception):
    """Raised when a PDF cannot be read or requires OCR."""


@dataclass
class DocumentChunk:
    """A text chunk with source metadata."""

    chunk_id: str
    document_name: str
    page_number: int
    text: str


def extract_and_chunk_pdf(
    pdf_bytes: bytes,
    document_name: str,
    chunk_size: int = 600,
    overlap: int = 100,
) -> List[DocumentChunk]:
    """Extract text per page from a PDF and split into overlapping chunks."""
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFExtractionError(f"Failed to open PDF '{document_name}': {exc}") from exc

    if len(doc) == 0:
        raise PDFExtractionError(f"PDF '{document_name}' has 0 pages.")

    chunks: List[DocumentChunk] = []
    total_chars = 0

    for page_idx in range(len(doc)):
        page = doc[page_idx]
        text = page.get_text("text").strip()
        total_chars += len(text)
        if not text:
            continue

        start = 0
        part = 0
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{document_name}::p{page_idx + 1}::c{part}",
                        document_name=document_name,
                        page_number=page_idx + 1,
                        text=chunk_text,
                    )
                )
            part += 1
            if end >= len(text):
                break
            start = max(0, end - overlap)

    if total_chars < 20:
        raise PDFExtractionError(
            f"'{document_name}' appears to be a scanned or image-only PDF. "
            "OCR preprocessing is required before indexing."
        )

    return chunks
