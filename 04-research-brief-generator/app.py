"""Streamlit dashboard for Project 4: Research Brief Generator."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st

from shared.gemini_client import GeminiClientError
from shared.utils import apply_common_styles, render_api_key_status

from report_generator import generate_pdf_bytes
from research_engine import extract_and_verify_claims, generate_research_brief
from source_collector import fetch_url_source, load_sample_sources

st.set_page_config(page_title="Research Brief Generator", page_icon="📑", layout="wide")
apply_common_styles()

SAMPLE_SOURCES_PATH = (
    Path(__file__).resolve().parent / "sample_data" / "ev_india_sources.json"
)

st.title("📑 Source-Backed Research Brief Generator")
st.caption(
    "Collects sources, verifies every statistic against source excerpts, and exports a one-page PDF brief."
)

st.sidebar.header("Configuration")
api_ready = render_api_key_status()

if "sources" not in st.session_state:
    st.session_state["sources"] = []

# Research Inputs
with st.expander("1. Research Parameters", expanded=True):
    c1, c2 = st.columns(2)
    topic = c1.text_input("Research Topic", value="Electric Vehicle Market in India")
    industry = c2.text_input("Industry", value="Automotive & Clean Mobility")
    scope = c1.text_input("Geographic Scope", value="India")
    focus = c2.text_input(
        "Research Focus",
        value="Market growth, major companies, consumer demand, opportunities, challenges",
    )

# Source Collection
st.subheader("2. Source Collection")
sc1, sc2 = st.columns([1, 2])
with sc1:
    if st.button("Load Sample EV India Sources (3)", use_container_width=True):
        st.session_state["sources"] = load_sample_sources(SAMPLE_SOURCES_PATH)
with sc2:
    custom_url = st.text_input("Add Public Source URL", placeholder="https://example.com/report")
    if st.button("Fetch & Add URL") and custom_url.strip():
        with st.spinner(f"Fetching {custom_url}..."):
            st.session_state["sources"].append(fetch_url_source(custom_url))

sources = st.session_state["sources"]
if sources:
    src_df = pd.DataFrame(
        [
            {
                "Title": s.title,
                "Publisher": s.publisher,
                "Date": s.publication_date,
                "URL": s.url,
                "Access Status": s.access_status,
            }
            for s in sources
        ]
    )
    st.dataframe(src_df, use_container_width=True)
else:
    st.info("Load the sample sources or add a public URL to begin.")
    st.stop()

st.divider()

# Claim Extraction, Verification & Brief Generation
st.subheader("3. Fact Verification & Brief Generation")
if not api_ready:
    st.warning("Configure `GEMINI_API_KEY` in `.env` to extract claims and generate the brief.")
    st.stop()

if st.button("Extract, Verify & Generate One-Page Brief", type="primary"):
    with st.spinner("Extracting claims, verifying excerpts, and synthesizing brief..."):
        try:
            claims = extract_and_verify_claims(topic, sources)
            brief = generate_research_brief(topic, industry, scope, focus, claims, sources)
            st.session_state["claims"] = claims
            st.session_state["brief"] = brief
        except GeminiClientError as exc:
            st.error(f"Generation Failed: {exc}")

if "claims" in st.session_state and "brief" in st.session_state:
    claims = st.session_state["claims"]
    brief = st.session_state["brief"]

    st.markdown("**Extracted Statistics & Verification Status**")
    if claims:
        claims_df = pd.DataFrame([c.model_dump() for c in claims])
        st.dataframe(claims_df, use_container_width=True)
    else:
        st.info("No statistics extracted.")

    st.divider()
    st.subheader("4. Generated One-Page Research Brief")
    st.markdown(f"**Executive Summary**\n\n{brief.executive_summary}")
    st.markdown(f"**Market Overview**\n\n{brief.market_overview}")
    st.markdown(f"**Market Growth**\n\n{brief.market_growth}")
    st.markdown(f"**Major Industry Players**\n\n{brief.major_players}")
    st.markdown(f"**Consumer Demand**\n\n{brief.consumer_demand}")
    st.markdown(f"**Market Opportunities**\n\n{brief.market_opportunities}")
    st.markdown(f"**Industry Challenges**\n\n{brief.industry_challenges}")
    st.markdown("**References**")
    for r in brief.references:
        st.markdown(f"- {r}")

    pdf_bytes = generate_pdf_bytes(topic, brief)
    st.download_button(
        label="Download One-Page PDF Brief",
        data=pdf_bytes,
        file_name="market_research_brief.pdf",
        mime="application/pdf",
        type="primary",
    )
