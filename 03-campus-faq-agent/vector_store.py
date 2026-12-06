"""ChromaDB vector store wrapper for document chunks."""

from typing import Any, Dict, List
import chromadb

from document_processor import DocumentChunk


class CampusVectorStore:
    """Manages ChromaDB collection for campus FAQ documents."""

    def __init__(self, collection_name: str = "campus_faq", persist_dir: str | None = None):
        if persist_dir:
            self._client = chromadb.PersistentClient(path=persist_dir)
        else:
            self._client = chromadb.EphemeralClient()
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: List[DocumentChunk], embeddings: List[List[float]]) -> None:
        """Upsert document chunks and their embeddings."""
        if not chunks:
            return
        self._collection.upsert(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[
                {"document_name": c.document_name, "page_number": c.page_number}
                for c in chunks
            ],
        )

    def search(self, query_embedding: List[float], top_k: int = 4) -> List[Dict[str, Any]]:
        """Return top_k matching chunks with cosine distance."""
        count = self._collection.count()
        if count == 0:
            return []
        res = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, count),
            include=["documents", "metadatas", "distances"],
        )
        hits: List[Dict[str, Any]] = []
        for doc, meta, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0]
        ):
            hits.append(
                {
                    "text": doc,
                    "document_name": meta.get("document_name", "Unknown"),
                    "page_number": meta.get("page_number", 0),
                    "distance": float(dist),
                }
            )
        return hits

    def delete_document(self, document_name: str) -> None:
        """Remove all chunks belonging to a specific document."""
        self._collection.delete(where={"document_name": document_name})

    def list_documents(self) -> List[str]:
        """Return sorted list of unique indexed document names."""
        if self._collection.count() == 0:
            return []
        data = self._collection.get(include=["metadatas"])
        names = {m.get("document_name", "") for m in data["metadatas"] if m}
        return sorted(n for n in names if n)
