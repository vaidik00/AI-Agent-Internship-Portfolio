"""Grounded RAG prompt templates with strict refusal instructions."""


def build_grounded_prompt(question: str, context_blocks: list[dict]) -> str:
    """Construct a strictly document-grounded prompt."""
    formatted_context = "\n\n".join(
        f"[Source: {b['document_name']}, Page {b['page_number']}]\n{b['text']}"
        for b in context_blocks
    )
    return f"""
You are a strict Campus FAQ Assistant.
Answer the user's question ONLY using the provided context excerpts below.

RULES:
1. Never invent policies, numbers, dates, or citations.
2. Cite your sources inline as [Document Name, Page X].
3. If the provided context does not contain enough evidence to answer the question, respond with:
   "I don't know based on the available documents."
4. If the question is ambiguous, state what is ambiguous and what the documents say.

Context:
{formatted_context}

Question: {question}

Answer:
"""
