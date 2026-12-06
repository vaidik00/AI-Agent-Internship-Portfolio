"""End-to-end RAG pipeline with relevance thresholding and refusal behaviour."""

from dataclasses import dataclass
from typing import Dict, List

from shared.gemini_client import GeminiClient
from embeddings import generate_embeddings
from prompts import build_grounded_prompt
from vector_store import CampusVectorStore

REFUSAL_MESSAGE = "I don't know based on the available documents."


@dataclass
class RAGResponse:
    """Structured RAG output with answer, citations, and refusal flag."""

    answer: str
    sources: List[Dict]
    refused: bool


def answer_question(
    question: str,
    store: CampusVectorStore,
    top_k: int = 4,
    max_cosine_distance: float = 0.55,
) -> RAGResponse:
    """Retrieve relevant chunks, enforce relevance threshold, and generate grounded answer."""
    if not question or not question.strip():
        return RAGResponse(answer="Please enter a valid question.", sources=[], refused=True)

    q_emb = generate_embeddings([question.strip()])[0]
    hits = store.search(q_emb, top_k=top_k)

    # Filter by cosine distance threshold (lower = more similar)
    relevant_hits = [h for h in hits if h["distance"] <= max_cosine_distance]

    if not relevant_hits:
        return RAGResponse(answer=REFUSAL_MESSAGE, sources=[], refused=True)

    prompt = build_grounded_prompt(question.strip(), relevant_hits)
    client = GeminiClient()
    answer = client.generate_text(prompt, temperature=0.1)

    refused = REFUSAL_MESSAGE.lower() in answer.lower()
    return RAGResponse(answer=answer, sources=relevant_hits, refused=refused)
