"""Streamlit dashboard for Project 1: Workflow Automation Agent."""

import sys
from pathlib import Path

# Ensure repo root is on sys.path for shared imports
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import plotly.express as px
import streamlit as st

from shared.config import Config
from shared.gemini_client import GeminiClientError
from shared.utils import apply_common_styles, render_api_key_status
from shared.validators import validate_uploaded_file

from processor import (
    SpreadsheetError,
    load_spreadsheet,
    process_attendance,
    to_csv_bytes,
    to_excel_bytes,
)
from ai_analyser import generate_ai_status_report

st.set_page_config(
    page_title="Workflow Automation Agent",
    page_icon="📊",
    layout="wide",
)
apply_common_styles()

SAMPLE_DATA_PATH = Path(__file__).resolve().parent / "sample_data" / "employee_attendance.csv"

st.title("📊 Workflow Automation Agent")
st.caption(
    "Deterministic spreadsheet validation paired with Gemini structured JSON status reporting."
)

# Sidebar controls
st.sidebar.header("Configuration")
api_ready = render_api_key_status()

threshold = st.sidebar.slider(
    "Minimum Attendance Threshold (%)",
    min_value=50.0,
    max_value=95.0,
    value=75.0,
    step=1.0,
)

uploaded_file = st.sidebar.file_uploader(
    "Upload Attendance Spreadsheet (.csv or .xlsx)",
    type=["csv", "xlsx"],
)

use_sample = st.sidebar.button("Load Sample Dataset (35 records)", use_container_width=True)

if "data_source" not in st.session_state:
    st.session_state["data_source"] = None

if uploaded_file is not None:
    is_valid, err_msg = validate_uploaded_file(
        uploaded_file.name,
        uploaded_file.size,
        allowed_extensions=[".csv", ".xlsx"],
        max_size_mb=Config.MAX_UPLOAD_SIZE_MB,
    )
    if not is_valid:
        st.error(err_msg)
        st.stop()
    st.session_state["data_source"] = ("upload", uploaded_file, uploaded_file.name)
elif use_sample:
    st.session_state["data_source"] = ("sample", SAMPLE_DATA_PATH, SAMPLE_DATA_PATH.name)

source = st.session_state["data_source"]

if source is None:
    st.info(
        "Upload a `.csv` or `.xlsx` attendance file from the sidebar, "
        "or click **Load Sample Dataset** to run a demonstration."
    )
    st.stop()

try:
    kind, file_ref, filename = source
    if kind == "sample":
        df = load_spreadsheet(file_ref, filename)
    else:
        file_ref.seek(0)
        df = load_spreadsheet(file_ref, filename)
except SpreadsheetError as exc:
    st.error(f"Spreadsheet Error: {exc}")
    st.stop()

result = process_attendance(df, attendance_threshold=threshold)

# KPI Row
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Records", result.total_records)
col2.metric("Valid Records", result.valid_records)
col3.metric("Invalid / Exception Records", result.invalid_records)
col4.metric("Total Exceptions", result.total_exceptions)

st.divider()

# Charts & Exception Table
left_col, right_col = st.columns([1, 1.5])

with left_col:
    st.subheader("Exception Distribution")
    if result.exception_distribution:
        dist_df = {
            "Exception Type": list(result.exception_distribution.keys()),
            "Count": list(result.exception_distribution.values()),
        }
        fig = px.bar(
            dist_df,
            x="Exception Type",
            y="Count",
            color="Exception Type",
            text="Count",
        )
        fig.update_layout(showlegend=False, margin=dict(t=20, b=20, l=10, r=10))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.success("No exceptions detected! All records are valid.")

with right_col:
    st.subheader("Employee Exception Table")
    if not result.exceptions_df.empty:
        st.dataframe(result.exceptions_df, use_container_width=True, height=340)
    else:
        st.info("No exception rows to display.")

st.divider()

# AI Status Note Generation
st.subheader("AI-Generated Status Notes (Gemini Structured Output)")
if not api_ready:
    st.warning(
        "Configure `GEMINI_API_KEY` in `.env` to generate AI status notes. "
        "Deterministic validation and report downloads remain fully functional."
    )
else:
    if st.button("Generate AI Status Report", type="primary"):
        with st.spinner("Generating structured status report with Gemini..."):
            try:
                report = generate_ai_status_report(result)
                st.session_state["ai_report"] = report
            except GeminiClientError as exc:
                st.error(f"AI Generation Failed: {exc}")

    if "ai_report" in st.session_state:
        report = st.session_state["ai_report"]
        st.markdown(f"**Overall Summary**\n\n{report.overall_summary}")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Exception Descriptions**")
            for item in report.exception_descriptions:
                st.markdown(f"- {item}")
        with c2:
            st.markdown("**Recommended Actions**")
            for item in report.recommended_actions:
                st.markdown(f"- {item}")
        st.info(f"**Status Note:** {report.status_notes}")

st.divider()

# Downloads
st.subheader("Export Reports")
d_col1, d_col2 = st.columns(2)
with d_col1:
    st.download_button(
        label="Download Excel Report (.xlsx)",
        data=to_excel_bytes(result.processed_df, result.exceptions_df),
        file_name="attendance_audit_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
with d_col2:
    st.download_button(
        label="Download CSV Report (.csv)",
        data=to_csv_bytes(result.processed_df),
        file_name="attendance_audit_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
