"""Embedding generation using Google GenAI embedding models."""

from typing import List
from shared.config import Config
from shared.gemini_client import GeminiClientError


def generate_embeddings(texts: List[str]) -> List[List[float]]:
    """Generate vector embeddings for a list of texts."""
    if not Config.has_valid_api_key():
        raise GeminiClientError(
            "GEMINI_API_KEY is not configured. Set it in .env to generate embeddings."
        )
    try:
        from google import genai
        client = genai.Client(api_key=Config.GEMINI_API_KEY)
        embeddings: List[List[float]] = []
        for text in texts:
            resp = client.models.embed_content(
                model=Config.GEMINI_EMBEDDING_MODEL,
                contents=text,
            )
            embeddings.append(list(resp.embeddings[0].values))
        return embeddings
    except Exception as exc:
        raise GeminiClientError(f"Embedding generation failed: {exc}") from exc
