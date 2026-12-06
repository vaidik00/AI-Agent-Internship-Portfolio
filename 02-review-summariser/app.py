"""Streamlit dashboard for Project 2: Review Summariser with HITL Approval."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import plotly.express as px
import streamlit as st

from shared.config import Config
from shared.gemini_client import GeminiClientError
from shared.utils import apply_common_styles, render_api_key_status
from shared.validators import validate_uploaded_file

from review_processor import ReviewDataError, load_reviews
from sentiment_analyser import analyse_reviews_batch, generate_executive_summary
from response_generator import generate_review_response

st.set_page_config(
    page_title="Review Summariser & HITL Responder",
    page_icon="💬",
    layout="wide",
)
apply_common_styles()

SAMPLE_PATH = Path(__file__).resolve().parent / "sample_data" / "hotel_reviews.csv"

st.title("💬 Review Summariser & Human-in-the-Loop Responder")
st.caption(
    "Analyse customer reviews, extract themes, summarise feedback, and approve AI-drafted responses."
)

# Sidebar
st.sidebar.header("Data Source")
api_ready = render_api_key_status()

uploaded = st.sidebar.file_uploader("Upload Reviews CSV", type=["csv"])
use_sample = st.sidebar.button("Load Sample Dataset (100 reviews)", use_container_width=True)

if "rev_source" not in st.session_state:
    st.session_state["rev_source"] = None

if uploaded is not None:
    ok, msg = validate_uploaded_file(
        uploaded.name, uploaded.size, [".csv"], Config.MAX_UPLOAD_SIZE_MB
    )
    if not ok:
        st.error(msg)
        st.stop()
    st.session_state["rev_source"] = ("upload", uploaded, uploaded.name)
elif use_sample:
    st.session_state["rev_source"] = ("sample", SAMPLE_PATH, SAMPLE_PATH.name)

if st.session_state["rev_source"] is None:
    st.info(
        "Upload a `.csv` file with `Review ID` and `Review Text` columns, "
        "or click **Load Sample Dataset (100 reviews)** in the sidebar."
    )
    st.stop()

try:
    kind, ref, fname = st.session_state["rev_source"]
    if kind != "sample":
        ref.seek(0)
    df, stats = load_reviews(ref, fname)
except ReviewDataError as exc:
    st.error(f"Data Error: {exc}")
    st.stop()

# Cleaning metrics
c1, c2, c3, c4 = st.columns(4)
c1.metric("Raw Rows", stats.raw_count)
c2.metric("Valid Reviews", stats.valid_count)
c3.metric("Removed Empty", stats.removed_empty)
c4.metric("Removed Duplicates", stats.removed_duplicates)

st.divider()

if not api_ready:
    st.warning(
        "Configure `GEMINI_API_KEY` in `.env` to run sentiment analysis, theme extraction, "
        "executive summarisation, and response drafting."
    )
    st.dataframe(df.head(20), use_container_width=True)
    st.stop()

# Run AI Analysis
max_analyse = st.sidebar.slider("Max reviews to analyse", 10, min(100, len(df)), min(30, len(df)), 10)
if st.button("Run Sentiment & Theme Analysis", type="primary"):
    subset_df = df.head(max_analyse).copy()
    with st.spinner(f"Analysing {len(subset_df)} reviews with Gemini..."):
        try:
            analyses = analyse_reviews_batch(subset_df)
            summary = generate_executive_summary(subset_df, analyses)
            st.session_state["analyses"] = analyses
            st.session_state["exec_summary"] = summary
            st.session_state["analysed_df"] = subset_df
            st.session_state["hitl_state"] = {}
        except GeminiClientError as exc:
            st.error(f"AI Analysis Error: {exc}")

if "analyses" not in st.session_state:
    st.info("Click **Run Sentiment & Theme Analysis** to begin.")
    st.stop()

analyses = st.session_state["analyses"]
summary = st.session_state["exec_summary"]
analysed_df = st.session_state["analysed_df"]

# Build merged DataFrame
analysis_map = {a.review_id: a for a in analyses}
rows = []
for _, r in analysed_df.iterrows():
    rid = r["Review ID"]
    a = analysis_map.get(rid)
    rows.append(
        {
            "Review ID": rid,
            "Review Text": r["Review Text"],
            "Sentiment": a.sentiment if a else "Unknown",
            "Reasoning": a.reasoning if a else "",
            "Themes": ", ".join(a.themes) if a else "",
        }
    )
merged_df = pd.DataFrame(rows)

# Charts
left, right = st.columns(2)
with left:
    st.subheader("Sentiment Distribution")
    sent_counts = merged_df["Sentiment"].value_counts().reset_index()
    sent_counts.columns = ["Sentiment", "Count"]
    fig = px.pie(sent_counts, names="Sentiment", values="Count", hole=0.4)
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Top Recurring Themes")
    all_themes = [t for a in analyses for t in a.themes]
    if all_themes:
        t_counts = pd.Series(all_themes).value_counts().reset_index()
        t_counts.columns = ["Theme", "Mentions"]
        fig2 = px.bar(t_counts, x="Theme", y="Mentions", text="Mentions")
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No themes extracted.")

# Executive Summary
st.subheader("Executive Summary")
st.markdown(summary.overall_summary)
sc1, sc2 = st.columns(2)
with sc1:
    st.markdown("**Positive Feedback**")
    for p in summary.positive_feedback:
        st.markdown(f"- {p}")
    st.markdown("**Customer Expectations**")
    for e in summary.customer_expectations:
        st.markdown(f"- {e}")
with sc2:
    st.markdown("**Frequent Complaints**")
    for comp in summary.frequent_complaints:
        st.markdown(f"- {comp}")
    st.markdown("**Improvement Suggestions**")
    for imp in summary.improvement_suggestions:
        st.markdown(f"- {imp}")

st.divider()

# Mandatory Human-in-the-Loop (HITL) Approval
st.subheader("Human-in-the-Loop Response Approval")
st.caption("Responses are never auto-published. Review, edit, approve, or reject each draft.")

selected_id = st.selectbox("Select Review ID", merged_df["Review ID"].tolist())
sel_row = merged_df[merged_df["Review ID"] == selected_id].iloc[0]

st.markdown(f"**Original Review ({sel_row['Sentiment']}):** {sel_row['Review Text']}")

hitl_state = st.session_state.setdefault("hitl_state", {})
entry = hitl_state.setdefault(selected_id, {"draft": "", "status": "Pending"})

if st.button("Draft AI Response"):
    with st.spinner("Drafting polite response..."):
        try:
            draft_text = generate_review_response(
                selected_id, sel_row["Review Text"], sel_row["Sentiment"]
            )
            entry["draft"] = draft_text
            entry["status"] = "Pending"
            st.session_state[f"edit_{selected_id}"] = draft_text
            st.rerun()
        except GeminiClientError as exc:
            st.error(f"Drafting failed: {exc}")

edited_text = st.text_area(
    "Response Draft (Editable)",
    value=entry["draft"],
    height=120,
    key=f"edit_{selected_id}",
)
entry["draft"] = edited_text

b1, b2, b3 = st.columns([1, 1, 2])
with b1:
    if st.button("Approve Response", type="primary", use_container_width=True):
        entry["status"] = "Approved"
with b2:
    if st.button("Reject Response", use_container_width=True):
        entry["status"] = "Rejected"
with b3:
    st.info(f"Approval Status: **{entry['status']}**")

# Export
st.divider()
export_df = merged_df.copy()
export_df["Response Draft"] = export_df["Review ID"].map(
    lambda x: hitl_state.get(x, {}).get("draft", "")
)
export_df["Approval Status"] = export_df["Review ID"].map(
    lambda x: hitl_state.get(x, {}).get("status", "Pending")
)
st.download_button(
    "Export Analysis & Approved Responses (.csv)",
    data=export_df.to_csv(index=False).encode("utf-8"),
    file_name="review_analysis_hitl_report.csv",
    mime="text/csv",
)
