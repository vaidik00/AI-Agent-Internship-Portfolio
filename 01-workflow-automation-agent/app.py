"""Redesigned SaaS Dashboard for Project 1: Workflow Automation Agent."""

import html
import json
import math
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from shared.config import Config
from shared.gemini_client import GeminiClientError
from shared.ui_system import (
    COLORS,
    apply_design_system,
    apply_plotly_dark_theme,
    lucide_icon,
    render_metric_card,
    render_page_header,
    render_studio_sidebar,
    status_badge,
)
from shared.validators import validate_uploaded_file

from ai_analyser import generate_ai_status_report
from processor import (
    SpreadsheetError,
    load_spreadsheet,
    process_attendance,
    to_csv_bytes,
    to_excel_bytes,
)

st.set_page_config(
    page_title="Workflow Automation — AI Agent Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_design_system()

SAMPLE_DATA_PATH = (
    Path(__file__).resolve().parent / "sample_data" / "employee_attendance.csv"
)

# Consistent Studio Sidebar + Contextual Controls
api_ready = render_studio_sidebar("workflow")
with st.sidebar:
    st.markdown('<div class="nav-section-label">Rule Engine</div>', unsafe_allow_html=True)
    threshold = st.slider(
        "Attendance Threshold (%)",
        min_value=50.0,
        max_value=95.0,
        value=75.0,
        step=1.0,
        help="Records below this percentage are flagged as Low Attendance.",
    )

# Session state
if "data_source" not in st.session_state:
    st.session_state["data_source"] = None
if "show_uploader" not in st.session_state:
    st.session_state["show_uploader"] = True

# Header + Primary Action
if st.session_state["data_source"] is not None:
    head_left, head_right = st.columns([3.2, 1.5])
    with head_left:
        render_page_header(
            breadcrumb_label="Workflow Automation",
            title="Workflow Automation",
            subtitle="Intelligent spreadsheet validation and automated exception monitoring.",
            status_text="AI Engine Connected" if api_ready else "AI Engine Standby",
            status_variant="success" if api_ready else "warning",
        )
    with head_right:
        st.markdown('<div style="height: 28px;"></div>', unsafe_allow_html=True)
        if st.button("Process New Dataset", type="primary", use_container_width=True):
            st.session_state["show_uploader"] = not st.session_state["show_uploader"]
            st.session_state.pop("ai_report", None)
else:
    render_page_header(
        breadcrumb_label="Workflow Automation",
        title="Workflow Automation",
        subtitle="Intelligent spreadsheet validation and automated exception monitoring.",
        status_text="AI Engine Connected" if api_ready else "AI Engine Standby",
        status_variant="success" if api_ready else "warning",
    )

# Upload Zone
if st.session_state["data_source"] is None or st.session_state["show_uploader"]:
    st.markdown(
        f"""
        <div class="saas-card" style="border-style: dashed; border-color: #3F3F46; background: linear-gradient(180deg, rgba(139,92,246,0.05) 0%, #18181B 100%);">
            <div style="display:flex; align-items:center; gap:14px;">
                <div class="metric-icon-wrap" style="width:42px; height:42px; border-color: rgba(139,92,246,0.4);">
                    {lucide_icon("upload-cloud", 20, "#8B5CF6")}
                </div>
                <div>
                    <div style="font-size:15px; font-weight:600; color:#FAFAFA;">Upload Attendance Dataset</div>
                    <div style="font-size:13px; color:#A1A1AA;">
                        Drag and drop a <b>.csv</b> or <b>.xlsx</b> file (Max {Config.MAX_UPLOAD_SIZE_MB} MB).
                        Required columns: Employee ID, Employee Name, Department, Attendance Percentage.
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    up_col, sample_col = st.columns([2.2, 1])
    with up_col:
        uploaded_file = st.file_uploader(
            "Drop spreadsheet here",
            type=["csv", "xlsx"],
            label_visibility="collapsed",
        )
    with sample_col:
        st.markdown('<div style="height: 6px;"></div>', unsafe_allow_html=True)
        use_sample = st.button(
            "Load Sample Dataset (35 records)",
            use_container_width=True,
        )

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
        st.session_state["show_uploader"] = False
        st.session_state.pop("ai_report", None)
        st.rerun()
    elif use_sample:
        st.session_state["data_source"] = (
            "sample",
            SAMPLE_DATA_PATH,
            SAMPLE_DATA_PATH.name,
        )
        st.session_state["show_uploader"] = False
        st.session_state.pop("ai_report", None)
        st.rerun()

source = st.session_state["data_source"]
if source is None:
    st.markdown(
        f"""
        <div class="empty-state-box">
            <div class="empty-state-icon">{lucide_icon("workflow", 24, "#8B5CF6")}</div>
            <div class="empty-state-title">No Dataset Loaded</div>
            <div class="empty-state-desc">
                Upload an employee attendance spreadsheet above or click <b>Load Sample Dataset</b>
                to run deterministic validation rules and Gemini structured insights.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# Load & process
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

# Active dataset status bar
st.markdown(
    f"""
    <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px;
                background:#111114; border:1px solid #27272A; border-radius:10px; padding:10px 16px; margin-bottom:16px;">
        <div style="display:flex; align-items:center; gap:10px; font-size:13px; color:#A1A1AA;">
            {lucide_icon("file-text", 16, "#8B5CF6")}
            <span>Active File: <b style="color:#FAFAFA;">{html.escape(filename)}</b></span>
            <span>•</span>
            <span>Threshold: <b style="color:#FAFAFA;">{threshold:.0f}%</b></span>
        </div>
        <div>{status_badge("Processed", "success", dot=True)}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# 4 Metric Cards
pass_rate = (
    (result.valid_records / result.total_records * 100)
    if result.total_records > 0
    else 0.0
)
m1, m2, m3, m4 = st.columns(4)
with m1:
    render_metric_card(
        "Total Records",
        result.total_records,
        "database",
        "100% ingested from file",
        "#8B5CF6",
    )
with m2:
    render_metric_card(
        "Valid Records",
        result.valid_records,
        "check-circle",
        f"{pass_rate:.1f}% compliance rate",
        "#22C55E",
    )
with m3:
    render_metric_card(
        "Invalid Records",
        result.invalid_records,
        "x-circle",
        "Requires HR / ops review",
        "#EF4444",
    )
with m4:
    render_metric_card(
        "Total Exceptions",
        result.total_exceptions,
        "alert-triangle",
        f"{len(result.exception_distribution)} distinct categories",
        "#F59E0B",
    )

st.markdown('<div style="height: 18px;"></div>', unsafe_allow_html=True)

# Analytics Section: Exception Distribution + Record Processing Summary
st.markdown('<div class="saas-section-title">Analytics Overview</div>', unsafe_allow_html=True)
chart_left, chart_right = st.columns([1.2, 1])

with chart_left:
    with st.container(border=True):
        st.markdown('<div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">Exception Distribution</div>', unsafe_allow_html=True)
        if result.exception_distribution:
            dist_df = pd.DataFrame(
                {
                    "Exception Type": list(result.exception_distribution.keys()),
                    "Count": list(result.exception_distribution.values()),
                }
            )
            max_cnt = int(dist_df["Count"].max()) if not dist_df.empty else 1
            fig_bar = px.bar(
                dist_df,
                x="Exception Type",
                y="Count",
                text="Count",
                color_discrete_sequence=["#8B5CF6"],
            )
            fig_bar.update_traces(
                textposition="outside",
                cliponaxis=False,
                marker_line_width=0,
            )
            apply_plotly_dark_theme(fig_bar, height=310)
            fig_bar.update_layout(
                margin=dict(t=30, b=45, l=16, r=16),
                yaxis=dict(range=[0, max(max_cnt * 1.25, 2)], gridcolor="#27272A"),
                xaxis=dict(tickangle=-25),
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.success("No exceptions detected! All records meet validation criteria.")

with chart_right:
    with st.container(border=True):
        st.markdown('<div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">Record Summary</div>', unsafe_allow_html=True)
        summary_fig = go.Figure(
            data=[
                go.Pie(
                    labels=["Valid", "Exceptions"],
                    values=[result.valid_records, result.invalid_records],
                    hole=0.62,
                    marker=dict(colors=["#22C55E", "#EF4444"]),
                    textinfo="percent",
                    textposition="inside",
                    textfont=dict(color="#FAFAFA", size=12),
                )
            ]
        )
        apply_plotly_dark_theme(summary_fig, height=310)
        summary_fig.update_layout(
            showlegend=True,
            margin=dict(t=24, b=45, l=12, r=12),
            legend=dict(orientation="h", yanchor="bottom", y=-0.18, xanchor="center", x=0.5),
        )
        st.plotly_chart(summary_fig, use_container_width=True)

st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)

# Exception Table with Search, Filter, Sort, Pagination & Badges
st.markdown('<div class="saas-section-title">Employee Exception Monitor</div>', unsafe_allow_html=True)

if result.exceptions_df.empty:
    st.success("All employee records passed deterministic validation with zero exceptions.")
else:
    f1, f2, f3, f4 = st.columns([1.4, 1.1, 1.1, 1.1])
    search_q = f1.text_input(
        "Search Employee",
        placeholder="ID or name...",
    ).strip().lower()

    all_types = ["All"] + sorted(result.exceptions_df["Status"].unique().tolist())
    sel_type = f2.selectbox("Exception Type", all_types)

    depts = ["All"] + sorted(
        result.exceptions_df["Department"].fillna("Unknown").astype(str).unique().tolist()
    )
    sel_dept = f3.selectbox("Department", depts)

    sort_opt = f4.selectbox(
        "Sort By",
        ["Default", "ID (A-Z)", "Department", "Exception"],
    )

    filtered_df = result.exceptions_df.copy()
    if search_q:
        mask = (
            filtered_df["Employee ID"].fillna("").astype(str).str.lower().str.contains(search_q)
            | filtered_df["Employee Name"].fillna("").astype(str).str.lower().str.contains(search_q)
        )
        filtered_df = filtered_df[mask]
    if sel_type != "All":
        filtered_df = filtered_df[filtered_df["Status"] == sel_type]
    if sel_dept != "All":
        filtered_df = filtered_df[
            filtered_df["Department"].fillna("Unknown").astype(str) == sel_dept
        ]

    if sort_opt == "ID (A-Z)":
        filtered_df = filtered_df.sort_values(by="Employee ID", na_position="last")
    elif sort_opt == "Department":
        filtered_df = filtered_df.sort_values(by="Department", na_position="last")
    elif sort_opt == "Exception":
        filtered_df = filtered_df.sort_values(by="Status")

    page_size = 8
    total_rows = len(filtered_df)
    total_pages = max(1, math.ceil(total_rows / page_size))

    pg_col1, pg_col2 = st.columns([3, 1.2])
    with pg_col1:
        st.markdown(f'<div style="padding-top:28px;font-size:13px;color:#A1A1AA;">Showing <b>{total_rows}</b> matching exception record(s)</div>', unsafe_allow_html=True)
    with pg_col2:
        page_num = st.number_input(
            f"Page (1–{total_pages})",
            min_value=1,
            max_value=total_pages,
            value=1,
            step=1,
        )

    start_idx = (page_num - 1) * page_size
    page_df = filtered_df.iloc[start_idx : start_idx + page_size]

    def _badge_for_status(status_text: str) -> str:
        s = status_text.lower()
        if "low" in s:
            return status_badge("Warning", "warning")
        if "duplicate" in s:
            return status_badge("Duplicate", "accent")
        return status_badge("Error", "error")

    rows_html = ""
    for _, r in page_df.iterrows():
        emp_id = html.escape(str(r["Employee ID"]) if pd.notna(r["Employee ID"]) else "—")
        emp_name = html.escape(str(r["Employee Name"]) if pd.notna(r["Employee Name"]) else "—")
        dept = html.escape(str(r["Department"]) if pd.notna(r["Department"]) else "—")
        att = html.escape(str(r["Attendance Percentage"]) if pd.notna(r["Attendance Percentage"]) else "—")
        exc_type = html.escape(str(r["Status"]))
        details = html.escape(str(r["Exception Details"]))
        badge = _badge_for_status(str(r["Status"]))
        rows_html += (
            f"<tr>"
            f"<td><code style='color:#C4B5FD;'>{emp_id}</code></td>"
            f"<td>{emp_name}</td>"
            f"<td>{dept}</td>"
            f"<td>{att}</td>"
            f"<td><div style='font-weight:500;'>{exc_type}</div>"
            f"<div style='font-size:12px;color:#71717A;'>{details}</div></td>"
            f"<td>{badge}</td>"
            f"</tr>"
        )

    st.markdown(
        f"""
        <div class="saas-table-wrap">
            <table class="saas-table">
                <thead>
                    <tr>
                        <th>Employee ID</th>
                        <th>Employee Name</th>
                        <th>Department</th>
                        <th>Attendance</th>
                        <th>Exception Type</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html if rows_html else '<tr><td colspan="6" style="text-align:center;color:#71717A;">No matching records.</td></tr>'}
                </tbody>
            </table>
        </div>
        <div style="font-size:12px;color:#71717A;margin-top:6px;">Page {page_num} of {total_pages}</div>
        """,
        unsafe_allow_html=True,
    )

st.markdown('<div style="height: 18px;"></div>', unsafe_allow_html=True)

# AI Insights Panel
st.markdown('<div class="saas-section-title">AI Insights Panel</div>', unsafe_allow_html=True)
if not api_ready:
    st.warning(
        "Configure `GEMINI_API_KEY` in `.env` to generate AI status insights. "
        "Deterministic validation and report downloads remain fully functional."
    )
else:
    ai_btn_col, _ = st.columns([2, 3])
    with ai_btn_col:
        if st.button("Generate AI Insights", type="primary", use_container_width=True):
            with st.spinner("Synthesizing structured audit insights with Gemini..."):
                try:
                    report = generate_ai_status_report(result)
                    st.session_state["ai_report"] = report
                except GeminiClientError as exc:
                    st.error(f"AI Generation Failed: {exc}")

    if "ai_report" in st.session_state:
        report = st.session_state["ai_report"]
        findings_html = "".join(
            f"<li style='margin-bottom:6px;color:#D4D4D8;'>{html.escape(item)}</li>"
            for item in report.exception_descriptions
        )
        actions_html = "".join(
            f"<li style='margin-bottom:6px;color:#D4D4D8;'>{html.escape(item)}</li>"
            for item in report.recommended_actions
        )

        st.markdown(
            f"""
            <div class="saas-card" style="border-color: rgba(139, 92, 246, 0.35);">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
                    <div style="display:flex;align-items:center;gap:8px;font-weight:600;color:#FAFAFA;font-size:15px;">
                        {lucide_icon("sparkles", 18, "#8B5CF6")}
                        <span>Main Findings</span>
                    </div>
                    {status_badge("Gemini Structured JSON", "accent")}
                </div>
                <p style="color:#E4E4E7;font-size:14px;line-height:1.6;margin-bottom:16px;">
                    {html.escape(report.overall_summary)}
                </p>
                <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(260px, 1fr));gap:16px;margin-bottom:14px;">
                    <div style="background:#111114;border:1px solid #27272A;border-radius:10px;padding:14px;">
                        <div style="font-size:13px;font-weight:600;color:#FBBF24;margin-bottom:8px;">Important Exceptions</div>
                        <ul style="padding-left:18px;margin:0;font-size:13.5px;">{findings_html}</ul>
                    </div>
                    <div style="background:#111114;border:1px solid #27272A;border-radius:10px;padding:14px;">
                        <div style="font-size:13px;font-weight:600;color:#4ADE80;margin-bottom:8px;">Suggested Actions</div>
                        <ul style="padding-left:18px;margin:0;font-size:13.5px;">{actions_html}</ul>
                    </div>
                </div>
                <div style="background:rgba(99,102,241,0.1);border:1px solid rgba(99,102,241,0.3);border-radius:8px;padding:12px 14px;font-size:13.5px;color:#E0E7FF;">
                    <b>Status Note:</b> {html.escape(report.status_notes)}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        plain_summary = (
            f"Summary: {report.overall_summary}\n\n"
            f"Exceptions:\n" + "\n".join(f"- {x}" for x in report.exception_descriptions) + "\n\n"
            f"Recommended Actions:\n" + "\n".join(f"- {x}" for x in report.recommended_actions) + "\n\n"
            f"Status Note: {report.status_notes}"
        )
        escaped_js = json.dumps(plain_summary)
        components.html(
            f"""
            <button id="copyBtn" onclick='navigator.clipboard.writeText({escaped_js}).then(() => {{
                const b = document.getElementById("copyBtn");
                b.innerText = "Copied to Clipboard";
                b.style.borderColor = "#22C55E";
                b.style.color = "#4ADE80";
                setTimeout(() => {{
                    b.innerText = "Copy Summary";
                    b.style.borderColor = "#27272A";
                    b.style.color = "#FAFAFA";
                }}, 2000);
            }})' style="
                font-family: Inter, sans-serif;
                background: #18181B;
                color: #FAFAFA;
                border: 1px solid #27272A;
                border-radius: 8px;
                padding: 8px 14px;
                font-size: 13px;
                font-weight: 500;
                cursor: pointer;
            ">Copy Summary</button>
            """,
            height=46,
        )

st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)

# Downloads
st.markdown('<div class="saas-section-title">Export Audit Reports</div>', unsafe_allow_html=True)
d_col1, d_col2 = st.columns(2)
with d_col1:
    st.download_button(
        label="Download Excel Report (.xlsx)",
        data=to_excel_bytes(result.processed_df, result.exceptions_df),
        file_name="attendance_audit_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
        type="primary",
    )
with d_col2:
    st.download_button(
        label="Download CSV Report (.csv)",
        data=to_csv_bytes(result.processed_df),
        file_name="attendance_audit_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
