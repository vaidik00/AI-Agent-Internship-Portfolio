"""Shared dark SaaS design system (Linear / Vercel / Raycast inspired) for all 4 apps."""

import html
from typing import Optional
import streamlit as st
from shared.config import Config

# Color tokens
COLORS = {
    "bg": "#09090B",
    "bg_secondary": "#111114",
    "card": "#18181B",
    "card_elevated": "#202024",
    "accent": "#8B5CF6",
    "accent_secondary": "#6366F1",
    "success": "#22C55E",
    "warning": "#F59E0B",
    "error": "#EF4444",
    "text": "#FAFAFA",
    "text_secondary": "#A1A1AA",
    "text_muted": "#71717A",
    "border": "#27272A",
}

# Clean inline Lucide SVG paths (stroke-based, 24x24 viewBox)
_LUCIDE_PATHS = {
    "sparkles": '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/><path d="M20 3v4"/><path d="M22 5h-4"/>',
    "layout-grid": '<rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/>',
    "workflow": '<rect width="8" height="8" x="3" y="3" rx="2"/><path d="M7 11v4a2 2 0 0 0 2 2h4"/><rect width="8" height="8" x="13" y="13" rx="2"/>',
    "message-square": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "graduation-cap": '<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"/><path d="M22 10v6"/><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
    "file-search": '<path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M4.268 21a2 2 0 0 0 1.727 1H18a2 2 0 0 0 2-2V7l-5-5H6a2 2 0 0 0-2 2v3"/><path d="m9 18-1.5-1.5"/><circle cx="5" cy="14" r="3"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
    "check-circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/>',
    "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "x-circle": '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    "upload-cloud": '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M12 12v9"/><path d="m16 16-4-4-4 4"/>',
    "file-text": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    "thumbs-up": '<path d="M7 10v12"/><path d="M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z"/>',
    "thumbs-down": '<path d="M17 14V2"/><path d="M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88Z"/>',
    "minus-circle": '<circle cx="12" cy="12" r="10"/><path d="M8 12h8"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
    "shield-check": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "book-open": '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
    "trending-up": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
}


def lucide_icon(name: str, size: int = 18, color: str = "#FAFAFA") -> str:
    """Return an inline Lucide SVG icon."""
    paths = _LUCIDE_PATHS.get(name, _LUCIDE_PATHS["sparkles"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;vertical-align:middle;">'
        f'{paths}</svg>'
    )


def apply_design_system() -> None:
    """Inject global dark SaaS CSS, Inter font, animations, and responsive layout rules."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --bg-primary: #09090B;
            --bg-secondary: #111114;
            --bg-card: #18181B;
            --bg-elevated: #202024;
            --accent: #8B5CF6;
            --accent-secondary: #6366F1;
            --success: #22C55E;
            --warning: #F59E0B;
            --error: #EF4444;
            --text-primary: #FAFAFA;
            --text-secondary: #A1A1AA;
            --text-muted: #71717A;
            --border-subtle: #27272A;
        }

        html, body, [class*="css"], .stApp {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-primary);
        }

        /* Hide Streamlit default branding without breaking sidebar toggle */
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
        [data-testid="stDecoration"] { display: none; }
        .stDeployButton, [data-testid="stAppDeployButton"] { display: none !important; }
        header[data-testid="stHeader"] {
            background-color: rgba(9, 9, 11, 0.75);
            backdrop-filter: blur(8px);
        }

        /* Main container spacing */
        .block-container,
        [data-testid="stMainBlockContainer"],
        [data-testid="stBottomBlockContainer"] {
            padding-top: 3.4rem;
            padding-bottom: 3rem;
            padding-left: 2.25rem;
            padding-right: 2.25rem;
            max-width: 1280px !important;
            width: 100% !important;
        }
        [data-testid="stBottomBlockContainer"] {
            padding-top: 0.75rem !important;
            padding-bottom: 1rem !important;
        }

        /* Sidebar styling */
        section[data-testid="stSidebar"] {
            background-color: var(--bg-secondary) !important;
            border-right: 1px solid var(--border-subtle);
            min-width: 250px;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 1.25rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }

        /* Typography hierarchy */
        h1, h2, h3, h4 {
            color: var(--text-primary) !important;
            letter-spacing: -0.02em;
        }
        p, li, span, label {
            color: var(--text-primary);
        }

        /* Buttons */
        .stButton > button, .stDownloadButton > button {
            border-radius: 8px;
            font-weight: 500;
            font-size: 0.875rem;
            border: 1px solid var(--border-subtle);
            background-color: var(--bg-card);
            color: var(--text-primary);
            padding: 0.5rem 1rem;
            white-space: normal !important;
            height: auto !important;
            min-height: 38px;
            line-height: 1.35 !important;
            transition: all 0.18s ease;
        }
        .stButton > button p, .stDownloadButton > button p,
        .stButton > button div, .stDownloadButton > button div {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: unset !important;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            border-color: var(--accent);
            background-color: var(--bg-elevated);
            transform: translateY(-1px);
        }
        .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
            background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 100%);
            border: 1px solid rgba(139, 92, 246, 0.5);
            color: #FFFFFF !important;
            box-shadow: 0 2px 10px rgba(139, 92, 246, 0.25);
        }
        .stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
            box-shadow: 0 4px 16px rgba(139, 92, 246, 0.4);
            filter: brightness(1.06);
        }

        /* Inputs & selects */
        .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div {
            background-color: var(--bg-secondary) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 8px !important;
            color: var(--text-primary) !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: var(--accent) !important;
            box-shadow: 0 0 0 1px var(--accent) !important;
        }

        /* File uploader */
        [data-testid="stFileUploader"] {
            background-color: var(--bg-card);
            border: 1px dashed #3F3F46;
            border-radius: 12px;
            padding: 0.75rem;
            transition: border-color 0.2s ease;
        }
        [data-testid="stFileUploader"]:hover {
            border-color: var(--accent);
        }

        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
            border-bottom: 1px solid var(--border-subtle);
        }
        .stTabs [data-baseweb="tab"] {
            background-color: transparent;
            color: var(--text-secondary);
            border-radius: 6px 6px 0 0;
            padding: 0.5rem 1rem;
            font-weight: 500;
        }
        .stTabs [aria-selected="true"] {
            color: var(--text-primary) !important;
            border-bottom: 2px solid var(--accent) !important;
        }

        /* Expanders & Native Bordered Containers */
        details[data-testid="stExpander"] {
            background-color: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: 10px;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: var(--bg-card);
            border: 1px solid var(--border-subtle) !important;
            border-radius: 12px !important;
            padding: 16px 18px !important;
        }

        /* Reusable SaaS Components */
        .saas-breadcrumb {
            font-size: 12.5px;
            color: #71717A;
            margin-bottom: 6px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .saas-breadcrumb span.current {
            color: #A1A1AA;
            font-weight: 500;
        }
        .saas-page-title {
            font-size: 34px;
            font-weight: 700;
            letter-spacing: -0.03em;
            color: #FAFAFA;
            line-height: 1.15;
            margin: 0;
        }
        .saas-page-subtitle {
            font-size: 15px;
            color: #A1A1AA;
            margin-top: 6px;
            margin-bottom: 0;
        }
        .saas-section-title {
            font-size: 20px;
            font-weight: 600;
            color: #FAFAFA;
            margin: 0.25rem 0 0.75rem 0;
            letter-spacing: -0.015em;
        }

        .saas-card {
            background-color: #18181B;
            border: 1px solid #27272A;
            border-radius: 12px;
            padding: 18px 20px;
            margin-bottom: 14px;
            transition: border-color 0.18s ease, transform 0.18s ease, background-color 0.18s ease;
        }
        .saas-card:hover {
            border-color: #3F3F46;
            background-color: #1C1C21;
        }

        .metric-card {
            background-color: #18181B;
            border: 1px solid #27272A;
            border-radius: 12px;
            padding: 16px 18px;
            transition: border-color 0.18s ease, transform 0.18s ease;
            min-height: 188px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .metric-card:hover {
            border-color: rgba(139, 92, 246, 0.55);
            transform: translateY(-2px);
        }
        .metric-card-top {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            flex-wrap: wrap-reverse;
            gap: 8px;
            margin-bottom: 10px;
        }
        .metric-label {
            font-size: 12.5px;
            font-weight: 500;
            color: #A1A1AA;
            min-width: 0;
            line-height: 1.3;
            overflow-wrap: anywhere;
        }
        .metric-icon-wrap {
            width: 30px;
            height: 30px;
            flex-shrink: 0;
            border-radius: 8px;
            background-color: #202024;
            border: 1px solid #27272A;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .metric-value {
            font-size: 30px;
            font-weight: 700;
            color: #FAFAFA;
            line-height: 1.1;
            letter-spacing: -0.025em;
        }
        .metric-sub {
            font-size: 12px;
            margin-top: 8px;
            color: #71717A;
        }

        /* Status Badges */
        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            border-radius: 9999px;
            font-size: 12px;
            font-weight: 500;
            border: 1px solid #27272A;
            white-space: nowrap;
        }
        .pill-success { background: rgba(34, 197, 94, 0.12); color: #4ADE80; border-color: rgba(34, 197, 94, 0.3); }
        .pill-warning { background: rgba(245, 158, 11, 0.12); color: #FBBF24; border-color: rgba(245, 158, 11, 0.3); }
        .pill-error   { background: rgba(239, 68, 68, 0.12); color: #F87171; border-color: rgba(239, 68, 68, 0.3); }
        .pill-accent  { background: rgba(139, 92, 246, 0.14); color: #C4B5FD; border-color: rgba(139, 92, 246, 0.35); }
        .pill-neutral { background: #202024; color: #A1A1AA; border-color: #27272A; }

        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            display: inline-block;
        }

        /* Empty State */
        .empty-state-box {
            background: linear-gradient(180deg, rgba(139, 92, 246, 0.06) 0%, rgba(24, 24, 27, 0.9) 100%);
            border: 1px solid #27272A;
            border-radius: 14px;
            padding: 40px 28px;
            text-align: center;
            margin: 1rem 0 1.5rem 0;
        }
        .empty-state-icon {
            width: 52px;
            height: 52px;
            margin: 0 auto 14px auto;
            border-radius: 12px;
            background-color: #202024;
            border: 1px solid rgba(139, 92, 246, 0.35);
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .empty-state-title {
            font-size: 20px;
            font-weight: 600;
            color: #FAFAFA;
            margin-bottom: 6px;
        }
        .empty-state-desc {
            font-size: 14px;
            color: #A1A1AA;
            max-width: 520px;
            margin: 0 auto;
            line-height: 1.5;
        }

        /* Styled HTML Tables */
        .saas-table-wrap {
            width: 100%;
            overflow-x: auto;
            border: 1px solid #27272A;
            border-radius: 12px;
            background-color: #18181B;
        }
        table.saas-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13.5px;
        }
        table.saas-table thead th {
            text-align: left;
            padding: 12px 14px;
            background-color: #111114;
            color: #A1A1AA;
            font-weight: 600;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            border-bottom: 1px solid #27272A;
        }
        table.saas-table tbody td {
            padding: 12px 14px;
            color: #FAFAFA;
            border-bottom: 1px solid #27272A;
            vertical-align: top;
        }
        table.saas-table tbody tr:last-child td {
            border-bottom: none;
        }
        table.saas-table tbody tr:hover {
            background-color: #202024;
        }

        /* Sidebar Navigation */
        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 8px 6px 14px 6px;
            border-bottom: 1px solid #27272A;
            margin-bottom: 14px;
        }
        .sidebar-logo-box {
            width: 34px;
            height: 34px;
            border-radius: 9px;
            background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 2px 8px rgba(139, 92, 246, 0.35);
        }
        .sidebar-brand-title {
            font-size: 15px;
            font-weight: 700;
            color: #FAFAFA;
            line-height: 1.2;
        }
        .sidebar-brand-sub {
            font-size: 11px;
            color: #71717A;
        }
        .nav-section-label {
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #71717A;
            margin: 10px 6px 6px 6px;
        }
        .nav-item {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 8px 10px;
            border-radius: 8px;
            font-size: 13.5px;
            font-weight: 500;
            color: #A1A1AA;
            margin-bottom: 3px;
            border-left: 2px solid transparent;
            transition: background-color 0.15s ease, color 0.15s ease;
        }
        .nav-item.active {
            background-color: rgba(139, 92, 246, 0.14);
            color: #FAFAFA;
            border-left: 2px solid #8B5CF6;
        }

        /* Responsive adjustments */
        @media (max-width: 768px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
                padding-top: 1.25rem;
            }
            .saas-page-title {
                font-size: 26px;
            }
            .metric-value {
                font-size: 24px;
            }
        }

        @media (prefers-reduced-motion: reduce) {
            * {
                transition: none !important;
                animation: none !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def status_badge(label: str, variant: str = "neutral", dot: bool = False) -> str:
    """Render an HTML status pill badge (variants: success, warning, error, accent, neutral)."""
    dot_colors = {
        "success": "#22C55E",
        "warning": "#F59E0B",
        "error": "#EF4444",
        "accent": "#8B5CF6",
        "neutral": "#A1A1AA",
    }
    dot_html = (
        f'<span class="status-dot" style="background:{dot_colors.get(variant, "#A1A1AA")};"></span>'
        if dot
        else ""
    )
    return f'<span class="status-pill pill-{variant}">{dot_html}{html.escape(str(label))}</span>'


def render_studio_sidebar(active_key: str) -> bool:
    """Render the consistent AI Agent Studio sidebar and return True if API key is ready."""
    nav_items = [
        ("overview", "Overview", "layout-grid"),
        ("workflow", "Workflow Automation", "workflow"),
        ("reviews", "Review Intelligence", "message-square"),
        ("campus", "Campus Knowledge Agent", "graduation-cap"),
        ("research", "Research Intelligence", "file-search"),
    ]

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-brand">
                <div class="sidebar-logo-box">{lucide_icon("sparkles", 18, "#FFFFFF")}</div>
                <div>
                    <div class="sidebar-brand-title">AI Agent Studio</div>
                    <div class="sidebar-brand-sub">Portfolio Suite v2.0</div>
                </div>
            </div>
            <div class="nav-section-label">Applications</div>
            """,
            unsafe_allow_html=True,
        )

        nav_html = ""
        for key, label, icon in nav_items:
            is_active = key == active_key
            cls = "nav-item active" if is_active else "nav-item"
            icon_color = "#C4B5FD" if is_active else "#71717A"
            nav_html += (
                f'<div class="{cls}">{lucide_icon(icon, 16, icon_color)}'
                f'<span>{html.escape(label)}</span></div>'
            )
        st.markdown(nav_html, unsafe_allow_html=True)

        st.markdown('<div style="margin: 14px 0 8px 0; border-top: 1px solid #27272A;"></div>', unsafe_allow_html=True)

        api_ready = Config.has_valid_api_key()
        st.markdown('<div class="nav-section-label">System</div>', unsafe_allow_html=True)
        if api_ready:
            st.markdown(
                f'{status_badge("API Configuration: Active", "success", dot=True)}',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'{status_badge("API Key Missing (.env)", "warning", dot=True)}',
                unsafe_allow_html=True,
            )

        with st.expander("Documentation & About"):
            st.caption(
                "**AI Agent Studio** unifies four production-structured AI applications "
                "built with Gemini, Pandas, ChromaDB, PyMuPDF, and ReportLab.\n\n"
                "Run each app independently via `streamlit run <app>/app.py`."
            )

    return api_ready


def render_page_header(
    breadcrumb_label: str,
    title: str,
    subtitle: str,
    status_text: str,
    status_variant: str = "success",
) -> None:
    """Render breadcrumb, 34px title, subtitle, and status badge."""
    st.markdown(
        f"""
        <div style="margin-bottom: 1.25rem;">
            <div class="saas-breadcrumb">
                <span>AI Agent Studio</span>
                <span>/</span>
                <span class="current">{html.escape(breadcrumb_label)}</span>
            </div>
            <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;">
                <div>
                    <h1 class="saas-page-title">{html.escape(title)}</h1>
                    <p class="saas-page-subtitle">{html.escape(subtitle)}</p>
                </div>
                <div>{status_badge(status_text, status_variant, dot=True)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(
    label: str,
    value: str | int,
    icon: str,
    subtext: str = "",
    accent_color: str = "#8B5CF6",
) -> None:
    """Render a high-contrast dark SaaS KPI metric card."""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-card-top">
                <span class="metric-label">{html.escape(str(label))}</span>
                <div class="metric-icon-wrap">{lucide_icon(icon, 16, accent_color)}</div>
            </div>
            <div class="metric-value">{html.escape(str(value))}</div>
            <div class="metric-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_dark_theme(fig, height: int = 330):
    """Apply consistent dark SaaS styling to any Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#A1A1AA", size=12),
        title_font=dict(color="#FAFAFA", size=15),
        height=height,
        margin=dict(t=24, b=24, l=12, r=12),
        xaxis=dict(gridcolor="#27272A", zerolinecolor="#27272A"),
        yaxis=dict(gridcolor="#27272A", zerolinecolor="#27272A"),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#A1A1AA")),
    )
    return fig
