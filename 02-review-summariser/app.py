"""Redesigned SaaS Dashboard for Project 2: Review Intelligence & HITL Responder."""

import html
import sys
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from shared.config import Config
from shared.gemini_client import GeminiClientError
from shared.ui_system import (
    apply_design_system,
    apply_plotly_dark_theme,
    lucide_icon,
    render_metric_card,
    render_page_header,
    render_studio_sidebar,
    status_badge,
)
from shared.validators import validate_uploaded_file

from response_generator import generate_review_response
from review_processor import ReviewDataError, load_reviews
from sentiment_analyser import analyse_reviews_batch, generate_executive_summary

st.set_page_config(
    page_title="Review Intelligence — AI Agent Studio",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_design_system()

SAMPLE_PATH = Path(__file__).resolve().parent / "sample_data" / "hotel_reviews.csv"

api_ready = render_studio_sidebar("reviews")

if "rev_source" not in st.session_state:
    st.session_state["rev_source"] = None

# Header
render_page_header(
    breadcrumb_label="Review Intelligence",
    title="Review Intelligence",
    subtitle="Understand customer sentiment, discover recurring themes, and generate intelligent responses.",
    status_text="Gemini Connected" if api_ready else "Gemini Standby",
    status_variant="success" if api_ready else "warning",
)

# Sidebar controls when data is loaded
with st.sidebar:
    st.markdown('<div class="nav-section-label">Analysis Scope</div>', unsafe_allow_html=True)
    if st.session_state["rev_source"] is not None:
        if st.button("Switch / Upload Dataset", use_container_width=True):
            st.session_state["rev_source"] = None
            st.session_state.pop("analyses", None)
            st.session_state.pop("exec_summary", None)
            st.rerun()

# Empty State before data is loaded
if st.session_state["rev_source"] is None:
    st.markdown(
        f"""
        <div class="empty-state-box">
            <div class="empty-state-icon">{lucide_icon("message-square", 24, "#8B5CF6")}</div>
            <div class="empty-state-title">Analyze Customer Feedback at Scale</div>
            <div class="empty-state-desc">
                Upload a customer review CSV (with <code>Review ID</code> and <code>Review Text</code>)
                or load our 100-review hospitality sample dataset to run sentiment classification,
                theme extraction, and Human-in-the-Loop response drafting.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    up_col, smp_col = st.columns([1.4, 1])
    with up_col:
        uploaded = st.file_uploader(
            "Upload Reviews CSV",
            type=["csv"],
            label_visibility="collapsed",
        )
    with smp_col:
        st.markdown('<div style="height: 6px;"></div>', unsafe_allow_html=True)
        use_sample = st.button(
            "Load Sample Dataset (100 reviews)",
            type="primary",
            use_container_width=True,
        )

    if uploaded is not None:
        ok, msg = validate_uploaded_file(
            uploaded.name, uploaded.size, [".csv"], Config.MAX_UPLOAD_SIZE_MB
        )
        if not ok:
            st.error(msg)
            st.stop()
        st.session_state["rev_source"] = ("upload", uploaded, uploaded.name)
        st.rerun()
    elif use_sample:
        st.session_state["rev_source"] = ("sample", SAMPLE_PATH, SAMPLE_PATH.name)
        st.rerun()

    st.stop()

# Load & clean reviews
try:
    kind, ref, fname = st.session_state["rev_source"]
    if kind != "sample":
        ref.seek(0)
    df, stats = load_reviews(ref, fname)
except ReviewDataError as exc:
    st.error(f"Data Error: {exc}")
    st.stop()

# Dataset status + cleaning summary bar
st.markdown(
    f"""
    <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px;
                background:#111114; border:1px solid #27272A; border-radius:10px; padding:10px 16px; margin-bottom:16px;">
        <div style="display:flex; align-items:center; gap:12px; font-size:13px; color:#A1A1AA; flex-wrap:wrap;">
            <span>{lucide_icon("file-text", 15, "#8B5CF6")} Source: <b style="color:#FAFAFA;">{html.escape(fname)}</b></span>
            <span>•</span>
            <span>Raw Rows: <b style="color:#FAFAFA;">{stats.raw_count}</b></span>
            <span>•</span>
            <span>Valid: <b style="color:#4ADE80;">{stats.valid_count}</b></span>
            <span>•</span>
            <span>Removed Empty/Dup: <b style="color:#FAFAFA;">{stats.removed_empty + stats.removed_duplicates}</b></span>
        </div>
        <div>{status_badge("Cleaned & Validated", "success", dot=True)}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not api_ready:
    st.warning(
        "Configure `GEMINI_API_KEY` in `.env` to run sentiment analysis, theme extraction, "
        "executive summarisation, and response drafting."
    )
    st.dataframe(df.head(20), use_container_width=True)
    st.stop()

with st.sidebar:
    max_analyse = st.slider(
        "Max Reviews to Analyse",
        min_value=10,
        max_value=min(100, len(df)),
        value=min(30, len(df)),
        step=10,
    )

# Trigger analysis bar
act_col1, act_col2 = st.columns([2.5, 2])
with act_col1:
    run_clicked = st.button(
        f"Run Sentiment & Theme Analysis ({max_analyse} reviews)",
        type="primary",
        use_container_width=True,
    )
if run_clicked:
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
    st.markdown(
        f"""
        <div class="saas-card" style="text-align:center;padding:28px;">
            <div style="font-size:15px;font-weight:600;color:#FAFAFA;margin-bottom:6px;">
                Dataset Ready ({stats.valid_count} valid reviews)
            </div>
            <div style="font-size:13.5px;color:#A1A1AA;">
                Click <b>Run Sentiment & Theme Analysis</b> above to classify sentiment,
                extract recurring themes, and prepare response drafts.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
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
    rating_val = r["Rating"] if "Rating" in analysed_df.columns and pd.notna(r["Rating"]) else "—"
    rows.append(
        {
            "Review ID": rid,
            "Review Text": r["Review Text"],
            "Sentiment": a.sentiment if a else "Unknown",
            "Reasoning": a.reasoning if a else "",
            "Detected Themes": ", ".join(a.themes) if a else "",
            "Themes List": a.themes if a else [],
            "Rating": rating_val,
        }
    )
merged_df = pd.DataFrame(rows)

# Counts
total_rev = len(merged_df)
pos_cnt = int((merged_df["Sentiment"] == "Positive").sum())
neg_cnt = int((merged_df["Sentiment"] == "Negative").sum())
neu_mix_cnt = int(merged_df["Sentiment"].isin(["Neutral", "Mixed"]).sum())

pos_pct = (pos_cnt / total_rev * 100) if total_rev else 0.0
neg_pct = (neg_cnt / total_rev * 100) if total_rev else 0.0

# 4 Metric Cards
m1, m2, m3, m4 = st.columns(4)
with m1:
    render_metric_card("Total Reviews", total_rev, "message-square", "Analysed in batch", "#8B5CF6")
with m2:
    render_metric_card("Positive Reviews", pos_cnt, "thumbs-up", f"{pos_pct:.1f}% of analysed", "#22C55E")
with m3:
    render_metric_card("Negative Reviews", neg_cnt, "thumbs-down", f"{neg_pct:.1f}% of analysed", "#EF4444")
with m4:
    render_metric_card("Neutral / Mixed", neu_mix_cnt, "minus-circle", "Balanced or average", "#F59E0B")

st.markdown('<div style="height: 16px;"></div>', unsafe_allow_html=True)

# Sentiment Analytics Section
st.markdown('<div class="saas-section-title">Sentiment Analytics</div>', unsafe_allow_html=True)
s_left, s_right = st.columns([1.2, 1])

with s_left:
    with st.container(border=True):
        st.markdown('<div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;">Sentiment Distribution</div>', unsafe_allow_html=True)
        sent_counts = merged_df["Sentiment"].value_counts().reset_index()
        sent_counts.columns = ["Sentiment", "Count"]
        color_map = {
            "Positive": "#22C55E",
            "Negative": "#EF4444",
            "Mixed": "#F59E0B",
            "Neutral": "#6366F1",
            "Unknown": "#71717A",
        }
        fig_sent = px.pie(
            sent_counts,
            names="Sentiment",
            values="Count",
            hole=0.6,
            color="Sentiment",
            color_discrete_map=color_map,
        )
        fig_sent.update_traces(textinfo="percent", textposition="inside", textfont=dict(color="#FAFAFA", size=12))
        apply_plotly_dark_theme(fig_sent, height=300)
        fig_sent.update_layout(
            margin=dict(t=20, b=45, l=12, r=12),
            legend=dict(orientation="h", yanchor="bottom", y=-0.18, xanchor="center", x=0.5),
        )
        st.plotly_chart(fig_sent, use_container_width=True)

with s_right:
    if pos_pct >= neg_pct + 15:
        overall_label, overall_var = "Net Positive", "success"
    elif neg_pct >= pos_pct + 15:
        overall_label, overall_var = "Needs Attention", "error"
    else:
        overall_label, overall_var = "Mixed Sentiment", "warning"

    with st.container(border=True):
        st.markdown(
            f"""
            <div style="display:flex;flex-direction:column;justify-content:space-between;min-height:316px;gap:14px;">
                <div>
                    <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:14px;">
                        <span style="font-size:14px;font-weight:600;color:#FAFAFA;">Positive vs. Negative Split</span>
                        {status_badge(overall_label, overall_var, dot=True)}
                    </div>
                    <div style="margin-bottom:16px;">
                        <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:6px;gap:8px;flex-wrap:wrap;">
                            <span style="color:#4ADE80;font-weight:600;">Positive ({pos_pct:.1f}%)</span>
                            <span style="color:#F87171;font-weight:600;">Negative ({neg_pct:.1f}%)</span>
                        </div>
                        <div style="height:10px;background:#27272A;border-radius:999px;overflow:hidden;display:flex;">
                            <div style="width:{pos_pct:.1f}%;background:#22C55E;"></div>
                            <div style="width:{neg_pct:.1f}%;background:#EF4444;"></div>
                        </div>
                    </div>
                    <div style="background:#111114;border:1px solid #27272A;border-radius:10px;padding:14px;">
                        <div style="font-size:12px;font-weight:600;color:#A1A1AA;text-transform:uppercase;margin-bottom:6px;">Executive Overview</div>
                        <div style="font-size:13.5px;color:#E4E4E7;line-height:1.55;">{html.escape(summary.overall_summary)}</div>
                    </div>
                </div>
                <div style="font-size:12px;color:#71717A;">
                    Based on {total_rev} classified customer reviews.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown('<div style="height: 14px;"></div>', unsafe_allow_html=True)

# Theme Analysis Cards
st.markdown('<div class="saas-section-title">Theme Intelligence</div>', unsafe_allow_html=True)
theme_buckets: dict[str, list] = {}
for _, row in merged_df.iterrows():
    for t in row["Themes List"]:
        theme_buckets.setdefault(t, []).append(row)

if not theme_buckets:
    st.info("No recurring themes were extracted from this batch.")
else:
    sorted_themes = sorted(theme_buckets.items(), key=lambda kv: len(kv[1]), reverse=True)
    used_snippets: set[str] = set()
    cols_per_row = 3
    for i in range(0, len(sorted_themes), cols_per_row):
        row_themes = sorted_themes[i : i + cols_per_row]
        t_cols = st.columns(cols_per_row)
        for col_obj, (theme_name, items) in zip(t_cols, row_themes):
            sent_counter = Counter(x["Sentiment"] for x in items)
            dom_sent = sent_counter.most_common(1)[0][0]
            badge_var = (
                "success" if dom_sent == "Positive" else "error" if dom_sent == "Negative" else "warning"
            )
            # Pick a reasoning matching the dominant sentiment and avoid repeating identical snippets
            matching_items = [x for x in items if x["Sentiment"] == dom_sent and x["Reasoning"]] or items
            chosen_reason = next(
                (x["Reasoning"] for x in matching_items if x["Reasoning"] not in used_snippets),
                matching_items[0]["Reasoning"] if matching_items else "Mentioned across guest feedback.",
            )
            used_snippets.add(chosen_reason)
            with col_obj:
                st.markdown(
                    f"""
                    <div class="saas-card" style="min-height:176px;display:flex;flex-direction:column;justify-content:space-between;">
                        <div>
                            <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
                                <span style="font-size:15px;font-weight:600;color:#FAFAFA;">{html.escape(theme_name)}</span>
                                {status_badge(dom_sent, badge_var)}
                            </div>
                            <div style="font-size:22px;font-weight:700;color:#C4B5FD;margin-bottom:6px;">
                                {len(items)} <span style="font-size:12px;font-weight:500;color:#71717A;">mentions</span>
                            </div>
                        </div>
                        <div style="font-size:12.5px;color:#A1A1AA;line-height:1.45;">
                            {html.escape(chosen_reason)}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

# Executive Summary Details
with st.expander("Detailed Executive Insights & Recommendations", expanded=False):
    ec1, ec2 = st.columns(2)
    with ec1:
        st.markdown("**Positive Feedback**")
        for p in summary.positive_feedback:
            st.markdown(f"- {p}")
        st.markdown("**Customer Expectations**")
        for e in summary.customer_expectations:
            st.markdown(f"- {e}")
    with ec2:
        st.markdown("**Frequent Complaints**")
        for comp in summary.frequent_complaints:
            st.markdown(f"- {comp}")
        st.markdown("**Improvement Suggestions**")
        for imp in summary.improvement_suggestions:
            st.markdown(f"- {imp}")

st.markdown('<div style="height: 14px;"></div>', unsafe_allow_html=True)

# Tabs for Customer Feedback Table & HITL Response Management
tab_reviews, tab_hitl = st.tabs(["Customer Feedback Table", "Response Management (HITL)"])

with tab_reviews:
    rf1, rf2 = st.columns([2, 1])
    rev_search = rf1.text_input("Search Reviews", placeholder="Filter by Review ID, text, or theme...").strip().lower()
    sent_filter = rf2.selectbox("Sentiment Filter", ["All", "Positive", "Negative", "Mixed", "Neutral"])

    vis_df = merged_df.copy()
    if rev_search:
        vis_df = vis_df[
            vis_df["Review ID"].str.lower().str.contains(rev_search)
            | vis_df["Review Text"].str.lower().str.contains(rev_search)
            | vis_df["Detected Themes"].str.lower().str.contains(rev_search)
        ]
    if sent_filter != "All":
        vis_df = vis_df[vis_df["Sentiment"] == sent_filter]

    def _sent_badge(s: str) -> str:
        if s == "Positive":
            return status_badge("Positive", "success")
        if s == "Negative":
            return status_badge("Negative", "error")
        if s in ("Mixed", "Neutral"):
            return status_badge(s, "warning")
        return status_badge(s, "neutral")

    t_rows = ""
    for _, r in vis_df.head(50).iterrows():
        t_rows += (
            f"<tr>"
            f"<td><code style='color:#C4B5FD;'>{html.escape(str(r['Review ID']))}</code></td>"
            f"<td>{html.escape(str(r['Review Text']))}</td>"
            f"<td>{_sent_badge(str(r['Sentiment']))}</td>"
            f"<td style='color:#A1A1AA;font-size:12.5px;'>{html.escape(str(r['Detected Themes']) or '—')}</td>"
            f"<td>{html.escape(str(r['Rating']))}</td>"
            f"</tr>"
        )

    st.markdown(
        f"""
        <div class="saas-table-wrap">
            <table class="saas-table">
                <thead>
                    <tr>
                        <th>Review ID</th>
                        <th>Review Text</th>
                        <th>Sentiment</th>
                        <th>Detected Themes</th>
                        <th>Rating</th>
                    </tr>
                </thead>
                <tbody>
                    {t_rows if t_rows else '<tr><td colspan="5" style="text-align:center;color:#71717A;">No matching reviews.</td></tr>'}
                </tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

with tab_hitl:
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:12px;">
            <span style="font-size:13.5px;color:#A1A1AA;">
                Human-in-the-Loop Gate: Responses are <b>never auto-published</b>. Draft, edit, approve, or reject before exporting.
            </span>
            {status_badge("Mandatory Human Approval", "accent", dot=True)}
        </div>
        """,
        unsafe_allow_html=True,
    )

    hitl_state = st.session_state.setdefault("hitl_state", {})
    selected_id = st.selectbox("Select Review to Manage", merged_df["Review ID"].tolist())
    sel_row = merged_df[merged_df["Review ID"] == selected_id].iloc[0]
    entry = hitl_state.setdefault(selected_id, {"draft": "", "status": "Pending", "editing": False})

    st_var = (
        "success" if entry["status"] == "Approved" else "error" if entry["status"] == "Rejected" else "warning"
    )
    sent_var = (
        "success" if sel_row["Sentiment"] == "Positive" else "error" if sel_row["Sentiment"] == "Negative" else "warning"
    )

    # Response Card
    st.markdown(
        f"""
        <div class="saas-card" style="border-color: rgba(139, 92, 246, 0.35);">
            <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:12px;">
                <div style="display:flex;align-items:center;gap:8px;">
                    <code style="color:#C4B5FD;font-size:13px;">{html.escape(selected_id)}</code>
                    {status_badge(sel_row["Sentiment"], sent_var)}
                </div>
                {status_badge(f"Status: {entry['status']}", st_var, dot=True)}
            </div>
            <div style="font-size:12px;font-weight:600;text-transform:uppercase;color:#71717A;margin-bottom:4px;">Original Customer Review</div>
            <div style="background:#111114;border:1px solid #27272A;border-radius:8px;padding:12px;font-size:14px;color:#FAFAFA;margin-bottom:14px;">
                {html.escape(sel_row["Review Text"])}
            </div>
            <div style="font-size:12px;font-weight:600;text-transform:uppercase;color:#71717A;margin-bottom:4px;">AI-Generated Response</div>
            <div style="background:#111114;border:1px solid #27272A;border-radius:8px;padding:12px;font-size:14px;color:#E4E4E7;">
                {html.escape(entry["draft"]) if entry["draft"] else '<span style="color:#71717A;">No draft generated yet. Click Draft AI Response below.</span>'}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    d_btn_col, a_btn_col, e_btn_col, r_btn_col = st.columns([1.4, 1, 1, 1])
    with d_btn_col:
        if st.button("Draft AI Response", type="primary", use_container_width=True):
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
    with a_btn_col:
        if st.button("Approve", use_container_width=True):
            entry["status"] = "Approved"
            st.rerun()
    with e_btn_col:
        if st.button("Save Edit", use_container_width=True):
            entry["editing"] = False
            st.rerun()
    with r_btn_col:
        if st.button("Reject", use_container_width=True):
            entry["status"] = "Rejected"
            st.rerun()

    if entry.get("editing") or entry["draft"]:
        edited_text = st.text_area(
            "Edit Response Draft",
            value=entry["draft"],
            height=145,
            key=f"edit_{selected_id}",
        )
        entry["draft"] = edited_text

# Export Section
st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)
export_df = merged_df.drop(columns=["Themes List"]).copy()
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
    type="primary",
)
