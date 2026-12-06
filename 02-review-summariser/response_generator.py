"""Polite, factual response drafting for Human-in-the-Loop approval."""

from pydantic import BaseModel, Field
from shared.gemini_client import GeminiClient


class DraftResponse(BaseModel):
    """Structured response draft for a single customer review."""

    response_text: str = Field(
        description="Polite, professional response grounded strictly in the review."
    )


def generate_review_response(
    review_id: str, review_text: str, sentiment: str
) -> str:
    """Draft a polite, factual response tailored to the review sentiment."""
    client = GeminiClient()
    prompt = f"""
You are a Guest Relations Manager drafting a response to a customer review.

Review ID: {review_id}
Sentiment: {sentiment}
Review Text: "{review_text}"

Guidelines:
- Positive: Thank the customer warmly and acknowledge their specific feedback.
- Negative: Apologise sincerely, acknowledge the specific issue raised, and state that it is being shared with the relevant team.
- Mixed: Thank them for the positive aspects and address the complaint professionally.
- Neutral: Thank them for their feedback and invite them back.
- STRICT RULE: Do NOT invent facts, do NOT make unsupported promises (e.g., free upgrades/refunds), and do NOT claim an issue has already been resolved.
- Keep the response concise (2-4 sentences).
"""
    result = client.generate_structured(prompt=prompt, response_schema=DraftResponse)
    return result.response_text.strip()
