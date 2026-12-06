"""Common UI and formatting utilities for Streamlit apps."""

from shared.ui_system import apply_design_system, render_studio_sidebar
from shared.config import Config
import streamlit as st


def apply_common_styles() -> None:
    """Apply the unified dark SaaS design system across all Streamlit apps."""
    apply_design_system()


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


__all__ = ["apply_common_styles", "render_api_key_status", "render_studio_sidebar"]
