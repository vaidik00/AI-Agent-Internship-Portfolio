"""Gemini structured JSON analyser for validated attendance exception summaries."""

from typing import List
from pydantic import BaseModel, Field

from shared.gemini_client import GeminiClient, GeminiClientError
from processor import ProcessingResult


class AttendanceStatusReport(BaseModel):
    """Structured AI status report generated from deterministic exceptions."""

    overall_summary: str = Field(
        description="Concise executive summary of the attendance audit."
    )
    exception_descriptions: List[str] = Field(
        description="Clear descriptions of the key exception patterns found."
    )
    recommended_actions: List[str] = Field(
        description="Actionable next steps for HR or operations teams."
    )
    status_notes: str = Field(
        description="Human-readable status note suitable for sharing with management."
    )


def generate_ai_status_report(result: ProcessingResult) -> AttendanceStatusReport:
    """Send validated exception summary to Gemini and return structured status notes."""
    client = GeminiClient()

    # Build a concise, privacy-conscious summary (no raw PII beyond necessary exception context)
    exceptions_preview = result.exceptions_df[
        ["Employee ID", "Department", "Status", "Exception Details"]
    ].head(25)

    prompt = f"""
You are an HR Operations & Workflow Automation Assistant.
Analyze the following deterministic employee attendance audit results and produce a structured status report.
Do NOT recalculate numbers; rely strictly on the provided counts.

Audit Metrics:
- Total Records Processed: {result.total_records}
- Valid Records: {result.valid_records}
- Records with Exceptions: {result.total_exceptions}
- Exception Distribution: {result.exception_distribution}

Sample Exceptions (up to 25 rows):
{exceptions_preview.to_string(index=False) if not exceptions_preview.empty else "No exceptions found."}

Provide:
1. overall_summary: A concise 2-3 sentence summary.
2. exception_descriptions: Bullet-style descriptions of each exception category observed.
3. recommended_actions: Practical, specific next steps for HR/managers.
4. status_notes: A polished, human-readable status note ready for an email or Slack update.
"""
    return client.generate_structured(prompt=prompt, response_schema=AttendanceStatusReport)
