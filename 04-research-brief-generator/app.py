"""Redesigned SaaS Workspace for Project 4: Research Intelligence."""

import html
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from shared.gemini_client import GeminiClientError
from shared.ui_system import (
    apply_design_system,
    lucide_icon,
    render_metric_card,
    render_page_header,
    render_studio_sidebar,
    status_badge,
)

from report_generator import generate_pdf_bytes
from research_engine import extract_and_verify_claims, generate_research_brief
from source_collector import fetch_url_source, load_sample_sources

st.set_page_config(
    page_title="Research Intelligence — AI Agent Studio",
    page_icon="📑",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_design_system()

SAMPLE_SOURCES_PATH = (
    Path(__file__).resolve().parent / "sample_data" / "ev_india_sources.json"
)

if "sources" not in st.session_state:
    st.session_state["sources"] = []

api_ready = render_studio_sidebar("research")

# Sidebar quick stats
with st.sidebar:
    st.markdown('<div class="nav-section-label">Workspace Status</div>', unsafe_allow_html=True)
    st.caption(f"Collected Sources: **{len(st.session_state['sources'])}**")
    if "claims" in st.session_state:
        verified_n = sum(1 for c in st.session_state["claims"] if c.status == "Verified")
        st.caption(f"Verified Claims: **{verified_n} / {len(st.session_state['claims'])}**")

# Header
render_page_header(
    breadcrumb_label="Research Intelligence",
    title="Research Intelligence",
    subtitle="Generate evidence-backed market research briefs with traceable sources.",
    status_text="Research Engine Connected" if api_ready else "Research Engine Standby",
    status_variant="success" if api_ready else "warning",
)

# 1. Research Parameters Card
st.markdown('<div class="saas-section-title">Research Parameters</div>', unsafe_allow_html=True)
with st.container(border=True):
    c1, c2 = st.columns(2)
    topic = c1.text_input("Research Topic", value="Electric Vehicle Market in India")
    industry = c2.text_input("Industry", value="Automotive & Clean Mobility")
    scope = c1.text_input("Geographic Scope", value="India")
    focus = c2.text_input(
        "Research Focus",
        value="Market growth, major companies, consumer demand, opportunities, challenges",
    )

    gen_col1, _ = st.columns([1.8, 2.5])
    with gen_col1:
        generate_clicked = st.button(
            "Generate Research Brief",
            type="primary",
            use_container_width=True,
        )

st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)

# 2. Source Collection Section
st.markdown('<div class="saas-section-title">Source Collection</div>', unsafe_allow_html=True)
with st.container(border=True):
    custom_url = st.text_input(
        "Add Public Source URL",
        placeholder="https://example.com/market-report",
    )
    sc_b1, sc_b2, _ = st.columns([1.4, 1.4, 1.2])
    with sc_b1:
        if st.button("Load Sample Sources", use_container_width=True):
            st.session_state["sources"] = load_sample_sources(SAMPLE_SOURCES_PATH)
            st.rerun()
    with sc_b2:
        fetch_clicked = st.button("Fetch and Add URL", use_container_width=True)

    if fetch_clicked and custom_url.strip():
        with st.spinner(f"Fetching {custom_url.strip()}..."):
            st.session_state["sources"].append(fetch_url_source(custom_url))
            st.rerun()

sources = st.session_state["sources"]

if not sources:
    st.markdown(
        f"""
        <div class="empty-state-box">
            <div class="empty-state-icon">{lucide_icon("file-search", 24, "#8B5CF6")}</div>
            <div class="empty-state-title">No Research Sources Collected</div>
            <div class="empty-state-desc">
                Click <b>Load Sample Sources</b> to explore the Electric Vehicle Market in India dataset,
                or fetch any public report URL above to start verifying claims.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# Render Source Cards Grid
cols_per_row = 3
for i in range(0, len(sources), cols_per_row):
    batch = sources[i : i + cols_per_row]
    s_cols = st.columns(cols_per_row)
    for col_obj, src in zip(s_cols, batch):
        is_ok = src.access_status.lower().startswith("accessible")
        badge_html = status_badge(
            "Accessible" if is_ok else "Failed",
            "success" if is_ok else "error",
            dot=True,
        )
        safe_url = html.escape(src.url)
        with col_obj:
            st.markdown(
                f"""
                <div class="saas-card" style="min-height:192px;display:flex;flex-direction:column;justify-content:space-between;">
                    <div>
                        <div style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
                            <span style="font-size:14.5px;font-weight:600;color:#FAFAFA;line-height:1.35;">{html.escape(src.title)}</span>
                            {badge_html}
                        </div>
                        <div style="font-size:12.5px;color:#A1A1AA;margin-bottom:4px;">
                            <b>Publisher:</b> {html.escape(src.publisher)}
                        </div>
                        <div style="font-size:12px;color:#71717A;margin-bottom:10px;">
                            <b>Date:</b> {html.escape(src.publication_date)}
                        </div>
                    </div>
                    <div style="font-size:12px;word-break:break-all;">
                        <a href="{safe_url}" target="_blank" style="color:#A78BFA;text-decoration:none;">
                            {safe_url}
                        </a>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

# Handle Generate Research Brief click
if generate_clicked:
    if not api_ready:
        st.error("Configure `GEMINI_API_KEY` in `.env` to extract claims and generate the brief.")
    else:
        with st.spinner("Extracting claims, verifying excerpts, and synthesizing research brief..."):
            try:
                claims = extract_and_verify_claims(topic, sources)
                brief = generate_research_brief(topic, industry, scope, focus, claims, sources)
                st.session_state["claims"] = claims
                st.session_state["brief"] = brief
            except GeminiClientError as exc:
                st.error(f"Generation Failed: {exc}")

if "claims" not in st.session_state or "brief" not in st.session_state:
    st.info("Sources are ready. Click **Generate Research Brief** above to verify statistics and build the report.")
    st.stop()

claims = st.session_state["claims"]
brief = st.session_state["brief"]

st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)

# Verification KPI summary
verified_cnt = sum(1 for c in claims if c.status == "Verified")
pending_cnt = sum(1 for c in claims if c.status == "Pending Verification")
unsupported_cnt = sum(1 for c in claims if c.status in ("Unsupported", "Conflicting Sources"))

km1, km2, km3, km4 = st.columns(4)
with km1:
    render_metric_card("Sources Analysed", len(sources), "globe", "Curated & fetched URLs", "#8B5CF6")
with km2:
    render_metric_card("Verified Stats", verified_cnt, "shield-check", "Exact excerpt matched", "#22C55E")
with km3:
    render_metric_card("Pending Review", pending_cnt, "alert-triangle", "Partial figure match", "#F59E0B")
with km4:
    render_metric_card("Unsupported", unsupported_cnt, "x-circle", "Excluded from brief", "#EF4444")

st.markdown('<div style="height: 16px;"></div>', unsafe_allow_html=True)

# Tabs for Verification Dashboard, Research Findings, and Report Preview
tab_verify, tab_findings, tab_preview = st.tabs(
    ["Statistics Verification", "Research Findings", "Report Preview & PDF"]
)

def _verification_badge(status: str) -> str:
    if status == "Verified":
        return status_badge("Verified", "success", dot=True)
    if status == "Pending Verification":
        return status_badge("Pending Verification", "warning", dot=True)
    if status == "Conflicting Sources":
        return (
            '<span class="status-pill" style="background:rgba(249,115,22,0.14);color:#FB923C;'
            'border-color:rgba(249,115,22,0.35);">'
            '<span class="status-dot" style="background:#F97316;"></span>Conflicting Sources</span>'
        )
    return status_badge("Unsupported", "error", dot=True)

with tab_verify:
    st.markdown('<div class="saas-section-title">Claim-to-Source Verification Dashboard</div>', unsafe_allow_html=True)
    if not claims:
        st.info("No statistics were extracted from the collected sources.")
    else:
        v_rows = ""
        for c in claims:
            v_rows += (
                f"<tr>"
                f"<td><span style='font-size:16px;font-weight:700;color:#C4B5FD;'>{html.escape(c.figure)}</span></td>"
                f"<td>"
                f"<div style='font-weight:500;color:#FAFAFA;margin-bottom:4px;'>{html.escape(c.description)}</div>"
                f"<div style='font-size:12px;color:#71717A;font-style:italic;'>Excerpt: \"{html.escape(c.supporting_excerpt)}\"</div>"
                f"</td>"
                f"<td>"
                f"<div style='font-size:13px;color:#E4E4E7;'>{html.escape(c.source_title)}</div>"
                f"<a href='{html.escape(c.source_url)}' target='_blank' style='font-size:11.5px;color:#A78BFA;text-decoration:none;word-break:break-all;'>{html.escape(c.source_url)}</a>"
                f"</td>"
                f"<td>{_verification_badge(c.status)}</td>"
                f"</tr>"
            )
        st.markdown(
            f"""
            <div class="saas-table-wrap">
                <table class="saas-table">
                    <thead>
                        <tr>
                            <th>Statistic</th>
                            <th>Description & Supporting Excerpt</th>
                            <th>Source</th>
                            <th>Verification Status</th>
                        </tr>
                    </thead>
                    <tbody>{v_rows}</tbody>
                </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

with tab_findings:
    st.markdown('<div class="saas-section-title">Structured Research Findings</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="saas-card" style="border-color: rgba(139, 92, 246, 0.35);">
            <div style="font-size:13px;font-weight:600;text-transform:uppercase;color:#A78BFA;margin-bottom:6px;">Executive Summary</div>
            <div style="font-size:14.5px;color:#FAFAFA;line-height:1.6;">{html.escape(brief.executive_summary)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    sections = [
        ("Market Overview", brief.market_overview, "globe", "#8B5CF6"),
        ("Market Growth", brief.market_growth, "trending-up", "#22C55E"),
        ("Major Industry Players", brief.major_players, "database", "#6366F1"),
        ("Consumer Demand", brief.consumer_demand, "thumbs-up", "#A78BFA"),
        ("Market Opportunities", brief.market_opportunities, "sparkles", "#22C55E"),
        ("Challenges", brief.industry_challenges, "alert-triangle", "#F59E0B"),
    ]
    for i in range(0, len(sections), 2):
        f_cols = st.columns(2)
        for col_obj, (sec_title, sec_body, sec_icon, sec_color) in zip(f_cols, sections[i : i + 2]):
            with col_obj:
                st.markdown(
                    f"""
                    <div class="saas-card" style="min-height:165px;">
                        <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;">
                            {lucide_icon(sec_icon, 16, sec_color)}
                            <span style="font-size:15px;font-weight:600;color:#FAFAFA;">{html.escape(sec_title)}</span>
                        </div>
                        <div style="font-size:13.5px;color:#D4D4D8;line-height:1.55;">{html.escape(sec_body)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

with tab_preview:
    st.markdown('<div class="saas-section-title">One-Page Brief Preview</div>', unsafe_allow_html=True)
    pdf_bytes = generate_pdf_bytes(topic, brief)

    dl_col, _ = st.columns([2, 2])
    with dl_col:
        st.download_button(
            label="Download One-Page PDF Brief",
            data=pdf_bytes,
            file_name="market_research_brief.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )

    refs_html = "".join(
        f"<li style='margin-bottom:4px;color:#A1A1AA;font-size:13px;'>{html.escape(r)}</li>"
        for r in brief.references
    )
    st.markdown(
        f"""
        <div class="saas-card" style="background:#111114;padding:28px;border-color:#27272A;">
            <div style="border-bottom:1px solid #27272A;padding-bottom:12px;margin-bottom:16px;">
                <div style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:#8B5CF6;">One-Page Market Research Brief</div>
                <div style="font-size:22px;font-weight:700;color:#FAFAFA;margin-top:4px;">{html.escape(topic)}</div>
                <div style="font-size:12.5px;color:#71717A;margin-top:2px;">Industry: {html.escape(industry)} • Scope: {html.escape(scope)}</div>
            </div>
            <div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;">1. Executive Summary</div>
            <p style="font-size:13.5px;color:#D4D4D8;line-height:1.55;margin-bottom:12px;">{html.escape(brief.executive_summary)}</p>
            <div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;">2. Market Overview</div>
            <p style="font-size:13.5px;color:#D4D4D8;line-height:1.55;margin-bottom:12px;">{html.escape(brief.market_overview)}</p>
            <div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;">3. Market Growth</div>
            <p style="font-size:13.5px;color:#D4D4D8;line-height:1.55;margin-bottom:12px;">{html.escape(brief.market_growth)}</p>
            <div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;">4. Major Industry Players</div>
            <p style="font-size:13.5px;color:#D4D4D8;line-height:1.55;margin-bottom:12px;">{html.escape(brief.major_players)}</p>
            <div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;">5. Consumer Demand</div>
            <p style="font-size:13.5px;color:#D4D4D8;line-height:1.55;margin-bottom:12px;">{html.escape(brief.consumer_demand)}</p>
            <div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;">6. Market Opportunities</div>
            <p style="font-size:13.5px;color:#D4D4D8;line-height:1.55;margin-bottom:12px;">{html.escape(brief.market_opportunities)}</p>
            <div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:4px;">7. Industry Challenges</div>
            <p style="font-size:13.5px;color:#D4D4D8;line-height:1.55;margin-bottom:12px;">{html.escape(brief.industry_challenges)}</p>
            <div style="font-size:14px;font-weight:600;color:#FAFAFA;margin-bottom:6px;">8. References</div>
            <ul style="padding-left:18px;margin:0;">{refs_html}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )
