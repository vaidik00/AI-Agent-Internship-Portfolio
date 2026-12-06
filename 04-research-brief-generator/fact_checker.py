"""Deterministic claim-to-source fact verification."""

from typing import List, Literal
from pydantic import BaseModel, Field

from source_collector import SourceRecord

VerificationStatus = Literal[
    "Verified",
    "Pending Verification",
    "Unsupported",
    "Conflicting Sources",
]


class ClaimVerification(BaseModel):
    """A single factual statistic linked to a source and verification status."""

    figure: str = Field(description="The exact statistic or figure, e.g. '42%' or '1.67 million'.")
    description: str = Field(description="What the figure represents.")
    source_url: str = Field(description="Exact URL of the supporting source.")
    source_title: str = Field(description="Title of the supporting source.")
    supporting_excerpt: str = Field(
        description="Verbatim excerpt from the source text containing this figure."
    )
    status: VerificationStatus = "Pending Verification"


def verify_claims_against_sources(
    claims: List[ClaimVerification],
    sources: List[SourceRecord],
) -> List[ClaimVerification]:
    """Verify each claim's URL and verbatim excerpt against collected sources."""
    source_map = {s.url.strip(): s for s in sources if s.extracted_text}
    verified_list: List[ClaimVerification] = []

    for claim in claims:
        url = claim.source_url.strip()
        src = source_map.get(url)
        if not src:
            claim.status = "Unsupported"
            verified_list.append(claim)
            continue

        excerpt = claim.supporting_excerpt.strip()
        # Check that both the excerpt (or core figure) appears in the source text
        text_lower = src.extracted_text.lower()
        if excerpt and excerpt.lower() in text_lower and claim.figure.lower() in text_lower:
            claim.status = "Verified"
        elif claim.figure.lower() in text_lower:
            claim.status = "Pending Verification"
        else:
            claim.status = "Unsupported"

        verified_list.append(claim)

    return verified_list
