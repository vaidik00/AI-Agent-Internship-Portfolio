"""Unit and validation tests for Project 1: Workflow Automation Agent."""

import io
import sys
from pathlib import Path
import pandas as pd
import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from processor import (
    SpreadsheetError,
    load_spreadsheet,
    process_attendance,
    to_csv_bytes,
    to_excel_bytes,
)


def test_load_sample_dataset():
    sample_path = PROJECT_DIR / "sample_data" / "employee_attendance.csv"
    df = load_spreadsheet(sample_path, sample_path.name)
    assert len(df) >= 30
    result = process_attendance(df, attendance_threshold=75.0)
    assert result.total_records == len(df)
    assert result.valid_records + result.invalid_records == result.total_records
    assert result.total_exceptions > 0


def test_deterministic_exception_rules():
    df = pd.DataFrame(
        [
            {"Employee ID": "E1", "Employee Name": "Alice", "Department": "Eng", "Attendance Percentage": 90.0},
            {"Employee ID": "E2", "Employee Name": "Bob", "Department": "Eng", "Attendance Percentage": 70.0},
            {"Employee ID": "", "Employee Name": "Charlie", "Department": "HR", "Attendance Percentage": 85.0},
            {"Employee ID": "E4", "Employee Name": "", "Department": "HR", "Attendance Percentage": 85.0},
            {"Employee ID": "E5", "Employee Name": "Eve", "Department": "Sales", "Attendance Percentage": -5.0},
            {"Employee ID": "E6", "Employee Name": "Frank", "Department": "Sales", "Attendance Percentage": 105.0},
            {"Employee ID": "E7", "Employee Name": "Grace", "Department": "Ops", "Attendance Percentage": "bad"},
            {"Employee ID": "E1", "Employee Name": "Alice Dup", "Department": "Eng", "Attendance Percentage": 90.0},
        ]
    )
    result = process_attendance(df, attendance_threshold=75.0)
    assert result.total_records == 8
    assert result.valid_records == 0  # E1 is duplicated, so both E1 rows are flagged
    assert result.total_exceptions == 8


def test_missing_columns_raises():
    csv_bytes = io.BytesIO(b"Employee ID,Employee Name\nE1,Alice\n")
    with pytest.raises(SpreadsheetError, match="Missing required column"):
        load_spreadsheet(csv_bytes, "bad.csv")


def test_empty_file_raises():
    csv_bytes = io.BytesIO(b"")
    with pytest.raises(SpreadsheetError):
        load_spreadsheet(csv_bytes, "empty.csv")


def test_unsupported_extension_raises():
    csv_bytes = io.BytesIO(b"data")
    with pytest.raises(SpreadsheetError, match="Unsupported file format"):
        load_spreadsheet(csv_bytes, "data.txt")


def test_exports():
    df = pd.DataFrame(
        [{"Employee ID": "E1", "Employee Name": "Alice", "Department": "Eng", "Attendance Percentage": 90.0}]
    )
    result = process_attendance(df)
    csv_data = to_csv_bytes(result.processed_df)
    xlsx_data = to_excel_bytes(result.processed_df, result.exceptions_df)
    assert b"Employee ID" in csv_data
    assert len(xlsx_data) > 0
