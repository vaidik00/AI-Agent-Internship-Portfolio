"""Source collection and management for Project 4."""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List
import requests


@dataclass
class SourceRecord:
    """Structured source metadata and extracted text."""

    title: str
    publisher: str
    publication_date: str
    url: str
    extracted_text: str
    access_status: str


def load_sample_sources(json_path: Path) -> List[SourceRecord]:
    """Load curated sample sources from JSON."""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return [SourceRecord(**item) for item in data]


def fetch_url_source(url: str, timeout: int = 10) -> SourceRecord:
    """Fetch a public URL and extract plain text, recording access status."""
    clean_url = url.strip()
    try:
        resp = requests.get(
            clean_url,
            timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0 (ResearchBriefBot/1.0)"},
        )
        resp.raise_for_status()
        # Strip HTML tags for lightweight text extraction
        text = re.sub(r"<script[^>]*>.*?</script>", " ", resp.text, flags=re.S | re.I)
        text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()[:6000]
        return SourceRecord(
            title=clean_url.split("//")[-1][:60],
            publisher=clean_url.split("//")[-1].split("/")[0],
            publication_date="Unknown",
            url=clean_url,
            extracted_text=text,
            access_status=f"Accessible (HTTP {resp.status_code})",
        )
    except Exception as exc:
        return SourceRecord(
            title=clean_url,
            publisher="Unknown",
            publication_date="Unknown",
            url=clean_url,
            extracted_text="",
            access_status=f"Failed: {exc}",
        )
