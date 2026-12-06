"""Review data loading, cleaning, deduplication, and validation."""

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple
import pandas as pd

REQUIRED_COLUMNS = ["Review ID", "Review Text"]


class ReviewDataError(Exception):
    """Raised when review CSV data is invalid or cannot be processed."""


@dataclass
class ReviewCleaningStats:
    """Statistics from deterministic review preprocessing."""

    raw_count: int
    removed_empty: int
    removed_duplicates: int
    valid_count: int


def load_reviews(file_obj, filename: str) -> Tuple[pd.DataFrame, ReviewCleaningStats]:
    """Load, validate, clean, and deduplicate a review CSV."""
    ext = Path(filename).suffix.lower()
    if ext != ".csv":
        raise ReviewDataError(f"Unsupported file format '{ext}'. Please upload a .csv file.")

    try:
        df = pd.read_csv(file_obj)
    except pd.errors.EmptyDataError as exc:
        raise ReviewDataError("The uploaded CSV file is empty.") from exc
    except Exception as exc:
        raise ReviewDataError(f"Failed to read '{filename}': {exc}") from exc

    if df.empty:
        raise ReviewDataError("The uploaded CSV contains no rows.")

    df.columns = [str(c).strip() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ReviewDataError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected at least: {', '.join(REQUIRED_COLUMNS)}."
        )

    raw_count = len(df)

    # Remove rows with empty or whitespace-only Review Text
    df["Review Text"] = df["Review Text"].fillna("").astype(str).str.strip()
    non_empty_df = df[df["Review Text"] != ""].copy()
    removed_empty = raw_count - len(non_empty_df)

    # Deduplicate by Review ID first, then by exact Review Text
    before_dedup = len(non_empty_df)
    non_empty_df["Review ID"] = non_empty_df["Review ID"].astype(str).str.strip()
    cleaned_df = non_empty_df.drop_duplicates(subset=["Review ID"], keep="first")
    cleaned_df = cleaned_df.drop_duplicates(subset=["Review Text"], keep="first").reset_index(
        drop=True
    )
    removed_duplicates = before_dedup - len(cleaned_df)

    if cleaned_df.empty:
        raise ReviewDataError("No valid non-empty reviews remain after cleaning.")

    stats = ReviewCleaningStats(
        raw_count=raw_count,
        removed_empty=removed_empty,
        removed_duplicates=removed_duplicates,
        valid_count=len(cleaned_df),
    )
    return cleaned_df, stats
