"""Unit tests for Project 2: Review Summariser."""

import io
import sys
from pathlib import Path
import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from review_processor import ReviewDataError, load_reviews


def test_load_sample_reviews():
    sample_path = PROJECT_DIR / "sample_data" / "hotel_reviews.csv"
    df, stats = load_reviews(sample_path, sample_path.name)
    assert stats.raw_count == 100
    assert stats.valid_count == 100
    assert stats.removed_empty == 0
    assert stats.removed_duplicates == 0
    assert "Review ID" in df.columns
    assert "Review Text" in df.columns


def test_empty_and_duplicate_removal():
    csv_data = (
        "Review ID,Review Text,Rating\n"
        "R1,Great stay!,5\n"
        "R2,   ,4\n"
        "R1,Great stay!,5\n"
        "R3,Great stay!,5\n"
        "R4,Good food,4\n"
    )
    df, stats = load_reviews(io.BytesIO(csv_data.encode("utf-8")), "reviews.csv")
    assert stats.raw_count == 5
    assert stats.removed_empty == 1
    assert stats.removed_duplicates == 2
    assert stats.valid_count == 2
    assert list(df["Review ID"]) == ["R1", "R4"]


def test_missing_columns_raises():
    csv_data = "ID,Comment\n1,Nice\n"
    with pytest.raises(ReviewDataError, match="Missing required column"):
        load_reviews(io.BytesIO(csv_data.encode("utf-8")), "bad.csv")


def test_invalid_extension_raises():
    with pytest.raises(ReviewDataError, match="Unsupported file format"):
        load_reviews(io.BytesIO(b"abc"), "reviews.xlsx")
