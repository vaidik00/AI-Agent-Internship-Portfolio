"""Gemini-powered sentiment classification, theme extraction, and executive summarisation."""

from typing import List, Literal
import pandas as pd
from pydantic import BaseModel, Field

from shared.gemini_client import GeminiClient

ALLOWED_THEMES = [
    "Food Quality",
    "Customer Service",
    "Pricing",
    "Cleanliness",
    "Location",
    "Staff Behaviour",
    "Delivery Speed",
    "Room Quality",
]


class ReviewAnalysis(BaseModel):
    """Structured sentiment and theme analysis for a single review."""

    review_id: str
    sentiment: Literal["Positive", "Negative", "Neutral", "Mixed"]
    reasoning: str = Field(description="Brief evidence-based reason for the classification.")
    themes: List[str] = Field(
        description="Applicable themes from the allowed list supported by the review text."
    )


class BatchReviewAnalysis(BaseModel):
    """Batch response wrapper for multiple reviews."""

    items: List[ReviewAnalysis]


class ExecutiveSummary(BaseModel):
    """Overall executive summary across all analysed reviews."""

    overall_summary: str
    positive_feedback: List[str]
    negative_feedback: List[str]
    frequent_complaints: List[str]
    customer_expectations: List[str]
    improvement_suggestions: List[str]


def analyse_reviews_batch(
    df: pd.DataFrame, batch_size: int = 20
) -> List[ReviewAnalysis]:
    """Classify sentiment and extract themes for reviews in batches."""
    client = GeminiClient()
    all_results: List[ReviewAnalysis] = []

    for start in range(0, len(df), batch_size):
        chunk = df.iloc[start : start + batch_size]
        reviews_block = "\n".join(
            f"- [{row['Review ID']}] {row['Review Text']}" for _, row in chunk.iterrows()
        )
        prompt = f"""
You are a Customer Experience Analyst.
For each review below:
1. Classify sentiment strictly as one of: Positive, Negative, Neutral, Mixed.
2. Provide a concise 1-sentence reasoning grounded in the review text.
3. Extract only themes from this list that are explicitly supported by the review: {ALLOWED_THEMES}. Do NOT invent themes.

Reviews:
{reviews_block}
"""
        batch_res = client.generate_structured(
            prompt=prompt, response_schema=BatchReviewAnalysis
        )
        all_results.extend(batch_res.items)

    return all_results


def generate_executive_summary(
    df: pd.DataFrame, analyses: List[ReviewAnalysis]
) -> ExecutiveSummary:
    """Generate an executive summary from analysed reviews."""
    client = GeminiClient()
    sample_lines = "\n".join(
        f"- [{a.review_id}] ({a.sentiment}, themes={a.themes}): {a.reasoning}"
        for a in analyses[:50]
    )
    prompt = f"""
You are a Hospitality Operations Lead.
Based on the {len(analyses)} analysed customer reviews below, produce a structured executive summary:
- overall_summary: 2-3 sentences summarizing overall customer sentiment.
- positive_feedback: Key strengths mentioned by customers.
- negative_feedback: Key pain points mentioned by customers.
- frequent_complaints: Recurring issues.
- customer_expectations: What guests expect based on their feedback.
- improvement_suggestions: Actionable, realistic operational improvements.

Analysed Reviews (sample up to 50):
{sample_lines}
"""
    return client.generate_structured(
        prompt=prompt, response_schema=ExecutiveSummary
    )
