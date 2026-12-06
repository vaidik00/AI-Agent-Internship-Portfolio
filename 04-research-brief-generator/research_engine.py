"""Gemini-powered claim extraction and one-page research brief synthesis."""

from typing import List
from pydantic import BaseModel, Field

from shared.gemini_client import GeminiClient
from fact_checker import ClaimVerification, verify_claims_against_sources
from source_collector import SourceRecord


class ExtractedClaims(BaseModel):
    """Wrapper for claims extracted from sources."""

    claims: List[ClaimVerification]


class ResearchBrief(BaseModel):
    """Structured one-page market research brief."""

    executive_summary: str
    market_overview: str
    market_growth: str
    major_players: str
    consumer_demand: str
    market_opportunities: str
    industry_challenges: str
    references: List[str] = Field(description="List of 'Title — URL' strings.")


def extract_and_verify_claims(
    topic: str, sources: List[SourceRecord]
) -> List[ClaimVerification]:
    """Extract factual statistics from sources and deterministically verify them."""
    usable = [s for s in sources if s.extracted_text]
    if not usable:
        return []

    sources_block = "\n\n".join(
        f"Title: {s.title}\nURL: {s.url}\nText: {s.extracted_text}" for s in usable
    )
    prompt = f"""
You are a Market Research Analyst researching: "{topic}".
Extract key factual statistics and figures from ONLY the provided sources below.
For each claim, provide:
- figure: exact number/percentage
- description: what it measures
- source_url: exact URL from the source
- source_title: exact title from the source
- supporting_excerpt: a verbatim substring copied from the source text containing the figure.

NEVER invent statistics, URLs, or excerpts.

Sources:
{sources_block}
"""
    client = GeminiClient()
    extracted = client.generate_structured(prompt=prompt, response_schema=ExtractedClaims)
    return verify_claims_against_sources(extracted.claims, usable)


def generate_research_brief(
    topic: str,
    industry: str,
    scope: str,
    focus: str,
    verified_claims: List[ClaimVerification],
    sources: List[SourceRecord],
) -> ResearchBrief:
    """Synthesize a concise one-page research brief grounded in verified claims."""
    verified_only = [c for c in verified_claims if c.status == "Verified"]
    claims_text = "\n".join(
        f"- {c.figure}: {c.description} (Source: {c.source_title}, {c.source_url})"
        for c in verified_only
    )
    sources_text = "\n".join(f"- {s.title}: {s.url}" for s in sources if s.extracted_text)

    prompt = f"""
You are a Senior Market Research Analyst.
Write a concise, evidence-based one-page research brief on:
- Topic: {topic}
- Industry: {industry}
- Geographic Scope: {scope}
- Focus Areas: {focus}

STRICT GROUNDING RULE:
Use ONLY the verified statistics and sources below. Do NOT invent any numbers or citations.
Keep each section concise (2-4 sentences) so the entire brief fits on one page.

Verified Statistics:
{claims_text if claims_text else "No verified statistics available."}

Available Sources:
{sources_text}
"""
    client = GeminiClient()
    return client.generate_structured(prompt=prompt, response_schema=ResearchBrief)
