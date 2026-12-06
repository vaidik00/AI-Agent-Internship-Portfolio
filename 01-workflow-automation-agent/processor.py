"""Deterministic spreadsheet loading, validation, and exception detection."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Tuple
import pandas as pd

REQUIRED_COLUMNS = [
    "Employee ID",
    "Employee Name",
    "Department",
    "Attendance Percentage",
]


class SpreadsheetError(Exception):
    """Raised when a spreadsheet cannot be read or fails schema validation."""


@dataclass
class ProcessingResult:
    """Structured result of deterministic attendance processing."""

    total_records: int
    valid_records: int
    invalid_records: int
    total_exceptions: int
    exception_distribution: Dict[str, int]
    processed_df: pd.DataFrame
    exceptions_df: pd.DataFrame


def load_spreadsheet(file_obj, filename: str) -> pd.DataFrame:
    """Load a CSV or Excel file into a DataFrame and validate required columns."""
    ext = Path(filename).suffix.lower()
    try:
        if ext == ".csv":
            df = pd.read_csv(file_obj)
        elif ext in (".xlsx", ".xls"):
            df = pd.read_excel(file_obj)
        else:
            raise SpreadsheetError(
                f"Unsupported file format '{ext}'. Please upload a .csv or .xlsx file."
            )
    except SpreadsheetError:
        raise
    except pd.errors.EmptyDataError as exc:
        raise SpreadsheetError("The uploaded file is empty.") from exc
    except Exception as exc:
        raise SpreadsheetError(f"Failed to read file '{filename}': {exc}") from exc

    if df.empty:
        raise SpreadsheetError("The uploaded spreadsheet contains no rows.")

    df.columns = [str(c).strip() for c in df.columns]
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise SpreadsheetError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected: {', '.join(REQUIRED_COLUMNS)}."
        )

    return df


def _is_missing(val) -> bool:
    return pd.isna(val) or str(val).strip() == ""


def process_attendance(
    df: pd.DataFrame, attendance_threshold: float = 75.0
) -> ProcessingResult:
    """Apply deterministic validation and exception rules to attendance records."""
    work_df = df.copy()

    # Identify duplicate Employee IDs (excluding missing IDs)
    id_series = work_df["Employee ID"].astype(str).str.strip()
    non_empty_mask = ~work_df["Employee ID"].apply(_is_missing)
    dup_mask = non_empty_mask & id_series.duplicated(keep=False)

    statuses: List[str] = []
    reasons: List[str] = []
    is_valid_flags: List[bool] = []

    for idx, row in work_df.iterrows():
        emp_id = row["Employee ID"]
        emp_name = row["Employee Name"]
        att_raw = row["Attendance Percentage"]

        row_exceptions: List[str] = []

        if _is_missing(emp_id):
            row_exceptions.append("Invalid Record (Missing Employee ID)")
        elif dup_mask.loc[idx]:
            row_exceptions.append("Duplicate Record (Duplicate Employee ID)")

        if _is_missing(emp_name):
            row_exceptions.append("Incomplete Record (Missing Employee Name)")

        # Validate Attendance Percentage
        att_val = None
        if _is_missing(att_raw):
            row_exceptions.append("Invalid Attendance (Missing Value)")
        else:
            try:
                att_val = float(att_raw)
                if att_val < 0 or att_val > 100:
                    row_exceptions.append("Invalid Attendance (Out of 0-100 Range)")
                elif att_val < attendance_threshold:
                    row_exceptions.append(
                        f"Low Attendance (< {attendance_threshold:.0f}%)"
                    )
            except (ValueError, TypeError):
                row_exceptions.append("Invalid Attendance (Non-Numeric)")

        if not row_exceptions:
            statuses.append("Valid")
            reasons.append("Meets all criteria")
            is_valid_flags.append(True)
        else:
            # Primary category for distribution chart
            primary = row_exceptions[0].split(" (")[0]
            statuses.append(primary)
            reasons.append("; ".join(row_exceptions))
            is_valid_flags.append(False)

    work_df["Status"] = statuses
    work_df["Exception Details"] = reasons

    exceptions_df = work_df[~pd.Series(is_valid_flags, index=work_df.index)].copy()

    # Count exception categories
    dist_series = exceptions_df["Status"].value_counts()
    exception_distribution = {str(k): int(v) for k, v in dist_series.items()}

    total_records = len(work_df)
    valid_records = int(sum(is_valid_flags))
    invalid_records = total_records - valid_records

    return ProcessingResult(
        total_records=total_records,
        valid_records=valid_records,
        invalid_records=invalid_records,
        total_exceptions=len(exceptions_df),
        exception_distribution=exception_distribution,
        processed_df=work_df,
        exceptions_df=exceptions_df,
    )


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Export DataFrame to UTF-8 CSV bytes."""
    return df.to_csv(index=False).encode("utf-8")


def to_excel_bytes(df: pd.DataFrame, exceptions_df: pd.DataFrame) -> bytes:
    """Export processed records and exceptions to a multi-sheet Excel workbook."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="All Records")
        exceptions_df.to_excel(writer, index=False, sheet_name="Exceptions")
    return output.getvalue()
