"""Unit tests for Project 4: Research Brief Generator."""

import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from fact_checker import ClaimVerification, verify_claims_against_sources
from report_generator import generate_pdf_bytes
from research_engine import ResearchBrief
from source_collector import load_sample_sources


def test_load_sample_sources():
    sample_path = PROJECT_DIR / "sample_data" / "ev_india_sources.json"
    sources = load_sample_sources(sample_path)
    assert len(sources) == 3
    assert all(s.extracted_text for s in sources)


def test_fact_verification_rules():
    sample_path = PROJECT_DIR / "sample_data" / "ev_india_sources.json"
    sources = load_sample_sources(sample_path)

    claims = [
        ClaimVerification(
            figure="42%",
            description="YoY EV sales growth in FY2024",
            source_url="https://www.niti.gov.in/ev-market-outlook-2025",
            source_title="India Electric Vehicle Market Outlook 2025",
            supporting_excerpt="representing a 42% year-on-year growth",
        ),
        ClaimVerification(
            figure="99%",
            description="Fabricated stat",
            source_url="https://fake-url.example.com",
            source_title="Fake",
            supporting_excerpt="99% of cars are EVs",
        ),
    ]
    verified = verify_claims_against_sources(claims, sources)
    assert verified[0].status == "Verified"
    assert verified[1].status == "Unsupported"


def test_pdf_generation():
    brief = ResearchBrief(
        executive_summary="Summary text.",
        market_overview="Overview text.",
        market_growth="Growth text.",
        major_players="Players text.",
        consumer_demand="Demand text.",
        market_opportunities="Opportunities text.",
        industry_challenges="Challenges text.",
        references=["Sample Source — https://example.com"],
    )
    pdf_bytes = generate_pdf_bytes("EV Market in India", brief)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 500
