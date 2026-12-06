"""ReportLab one-page PDF generator with clickable source links."""

from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from research_engine import ResearchBrief


def generate_pdf_bytes(topic: str, brief: ResearchBrief) -> bytes:
    """Render a concise one-page PDF brief using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=42,
        rightMargin=42,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BriefTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=10,
        textColor=colors.HexColor("#1e40af"),
        spaceBefore=6,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "BriefBody",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#1e293b"),
    )

    story = [Paragraph(f"Market Research Brief: {topic}", title_style), Spacer(1, 4)]

    sections = [
        ("1. Executive Summary", brief.executive_summary),
        ("2. Market Overview", brief.market_overview),
        ("3. Market Growth", brief.market_growth),
        ("4. Major Industry Players", brief.major_players),
        ("5. Consumer Demand", brief.consumer_demand),
        ("6. Market Opportunities", brief.market_opportunities),
        ("7. Industry Challenges", brief.industry_challenges),
    ]

    for heading, content in sections:
        story.append(Paragraph(heading, heading_style))
        story.append(Paragraph(content, body_style))

    story.append(Paragraph("8. References", heading_style))
    for ref in brief.references:
        story.append(Paragraph(f"• {ref}", body_style))

    doc.build(story)
    return buffer.getvalue()
