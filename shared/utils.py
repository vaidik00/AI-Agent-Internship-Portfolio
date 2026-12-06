"""Common UI and formatting utilities for Streamlit apps."""

import streamlit as st
from shared.config import Config


def apply_common_styles() -> None:
    """Apply consistent minimal SaaS dashboard CSS across all four Streamlit apps."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 1200px;
        }
        .stMetric {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 12px 16px;
        }
        div[data-testid="stSidebar"] {
            background-color: #f8fafc;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_api_key_status() -> bool:
    """Display API key status in the sidebar and return True if configured."""
    if Config.has_valid_api_key():
        st.sidebar.success("Gemini API Key: Configured")
        return True
    st.sidebar.warning(
        "Gemini API Key: Not configured.\n\n"
        "Copy `.env.example` to `.env` and set `GEMINI_API_KEY` to enable AI features."
    )
    return False
