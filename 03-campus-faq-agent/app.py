"""Redesigned SaaS Interface for Project 3: Campus Knowledge Assistant (RAG)."""

import html
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from shared.config import Config
from shared.gemini_client import GeminiClientError
from shared.ui_system import (
    apply_design_system,
    lucide_icon,
    render_page_header,
    render_studio_sidebar,
    status_badge,
)
from shared.validators import validate_uploaded_file

from document_processor import PDFExtractionError, extract_and_chunk_pdf
from embeddings import generate_embeddings
from rag_pipeline import answer_question
from vector_store import CampusVectorStore

st.set_page_config(
    page_title="Campus Knowledge Assistant — AI Agent Studio",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_design_system()

# Subtle chat-specific dark SaaS styling
st.markdown(
    """
    <style>
    [data-testid="stChatMessage"] {
        background-color: #18181B;
        border: 1px solid #27272A;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 12px;
    }
    [data-testid="stChatInput"] > div {
        background-color: #111114 !important;
        border: 1px solid #27272A !important;
        border-radius: 12px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SAMPLE_PDF = Path(__file__).resolve().parent / "documents" / "campus_handbook.pdf"

if "vector_store" not in st.session_state:
    st.session_state["vector_store"] = CampusVectorStore()
if "messages" not in st.session_state:
    st.session_state["messages"] = []
if "doc_meta" not in st.session_state:
    st.session_state["doc_meta"] = {}
if "pending_question" not in st.session_state:
    st.session_state["pending_question"] = None

store: CampusVectorStore = st.session_state["vector_store"]
api_ready = render_studio_sidebar("campus")


def _index_pdf(pdf_bytes: bytes, filename: str) -> None:
    """Extract, embed, and index a PDF into ChromaDB while recording metadata."""
    chunks = extract_and_chunk_pdf(pdf_bytes, filename)
    embs = generate_embeddings([c.text for c in chunks])
    store.add_chunks(chunks, embs)
    page_count = max(c.page_number for c in chunks) if chunks else 0
    st.session_state["doc_meta"][filename] = {
        "file_type": "PDF",
        "pages": page_count,
        "chunks": len(chunks),
        "status": "Indexed",
    }


indexed_docs = store.list_documents()

# Sidebar: Dedicated Document Management Panel
with st.sidebar:
    st.markdown('<div class="nav-section-label">Document Management</div>', unsafe_allow_html=True)

    uploaded_pdf = st.file_uploader("Upload Department Documents", type=["pdf"])
    if uploaded_pdf is not None and st.button("Index Uploaded PDF", type="primary", use_container_width=True):
        ok, msg = validate_uploaded_file(
            uploaded_pdf.name, uploaded_pdf.size, [".pdf"], Config.MAX_UPLOAD_SIZE_MB
        )
        if not ok:
            st.error(msg)
        elif not api_ready:
            st.error("Configure GEMINI_API_KEY in .env to generate embeddings.")
        else:
            with st.spinner(f"Indexing {uploaded_pdf.name}..."):
                try:
                    _index_pdf(uploaded_pdf.read(), uploaded_pdf.name)
                    st.success(f"Indexed {uploaded_pdf.name}")
                    st.rerun()
                except (PDFExtractionError, GeminiClientError) as exc:
                    st.error(str(exc))

    if st.button("Load Sample Documents", use_container_width=True):
        if not api_ready:
            st.error("Configure GEMINI_API_KEY in .env to generate embeddings.")
        else:
            with st.spinner("Indexing campus_handbook.pdf..."):
                try:
                    _index_pdf(SAMPLE_PDF.read_bytes(), SAMPLE_PDF.name)
                    st.rerun()
                except (PDFExtractionError, GeminiClientError) as exc:
                    st.error(str(exc))

    st.markdown(
        f'<div class="nav-section-label" style="margin-top:14px;">Indexed Documents ({len(indexed_docs)})</div>',
        unsafe_allow_html=True,
    )
    if not indexed_docs:
        st.caption("No documents currently indexed.")
    else:
        for doc_name in indexed_docs:
            meta = st.session_state["doc_meta"].get(doc_name, {})
            pages = meta.get("pages")
            if pages is None:
                try:
                    col_data = store._collection.get(
                        where={"document_name": doc_name}, include=["metadatas"]
                    )
                    p_nums = [
                        m.get("page_number", 0)
                        for m in col_data.get("metadatas", [])
                        if m
                    ]
                    pages = max(p_nums) if p_nums else "—"
                except Exception:
                    pages = "—"
            ftype = meta.get("file_type", "PDF")
            st.markdown(
                f"""
                <div style="background:#18181B;border:1px solid #27272A;border-radius:8px;padding:10px;margin-bottom:6px;">
                    <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-bottom:4px;">
                        <span style="font-size:12.5px;font-weight:600;color:#FAFAFA;word-break:break-word;">{html.escape(doc_name)}</span>
                        {status_badge("Indexed", "success")}
                    </div>
                    <div style="font-size:11.5px;color:#71717A;">{ftype} • {pages} page(s)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(f"Remove {doc_name}", key=f"del_{doc_name}", use_container_width=True):
                store.delete_document(doc_name)
                st.session_state["doc_meta"].pop(doc_name, None)
                st.rerun()

    if st.session_state["messages"]:
        st.markdown('<div style="margin-top:10px;"></div>', unsafe_allow_html=True)
        if st.button("Clear Conversation", use_container_width=True):
            st.session_state["messages"] = []
            st.rerun()

# Header
kb_status_text = (
    f"Knowledge Base: {len(indexed_docs)} Doc(s) Ready"
    if indexed_docs
    else "Knowledge Base: Empty"
)
kb_variant = "success" if indexed_docs else "warning"

head_l, head_r = st.columns([3.5, 1.3])
with head_l:
    render_page_header(
        breadcrumb_label="Campus Knowledge Agent",
        title="Campus Knowledge Assistant",
        subtitle="Ask questions and receive evidence-backed answers from institutional documents.",
        status_text=kb_status_text,
        status_variant=kb_variant,
    )
with head_r:
    if st.session_state["messages"]:
        st.markdown('<div style="height: 28px;"></div>', unsafe_allow_html=True)
        if st.button("Clear Chat", use_container_width=True):
            st.session_state["messages"] = []
            st.rerun()

# Empty State when no documents are indexed
if not indexed_docs:
    st.markdown(
        f"""
        <div class="empty-state-box">
            <div class="empty-state-icon">{lucide_icon("graduation-cap", 26, "#8B5CF6")}</div>
            <div class="empty-state-title">No documents indexed yet.</div>
            <div class="empty-state-desc">
                Upload department PDF documents from the sidebar or load the sample Campus Handbook
                before asking questions. All answers are strictly grounded in indexed documents.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, btn_c, _ = st.columns([1.2, 1.6, 1.2])
    with btn_c:
        if st.button("Load Sample Campus Handbook", type="primary", use_container_width=True, key="main_load_sample"):
            if not api_ready:
                st.error("Configure GEMINI_API_KEY in .env to generate embeddings.")
            else:
                with st.spinner("Extracting and embedding campus_handbook.pdf..."):
                    try:
                        _index_pdf(SAMPLE_PDF.read_bytes(), SAMPLE_PDF.name)
                        st.rerun()
                    except (PDFExtractionError, GeminiClientError) as exc:
                        st.error(str(exc))
    st.stop()

# Welcome Screen & Suggested Question Cards when chat is empty
if not st.session_state["messages"] and not st.session_state["pending_question"]:
    st.markdown(
        f"""
        <div class="saas-card" style="border-color:rgba(139,92,246,0.35);background:linear-gradient(135deg, rgba(139,92,246,0.08) 0%, #18181B 100%);padding:24px;">
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
                {lucide_icon("book-open", 20, "#8B5CF6")}
                <span style="font-size:20px;font-weight:600;color:#FAFAFA;">Welcome to your Campus Knowledge Assistant</span>
            </div>
            <div style="font-size:14px;color:#A1A1AA;line-height:1.5;">
                Ask questions about attendance, examinations, academics, placements, and department guidelines.
                Every response cites exact source pages and refuses unsupported queries.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div style="font-size:13px;font-weight:600;color:#A1A1AA;margin:12px 0 8px 0;">Suggested Questions</div>', unsafe_allow_html=True)
    suggested_questions = [
        "What is the minimum attendance requirement?",
        "How do I apply for leave?",
        "What are the examination guidelines?",
        "Where can I find placement information?",
    ]
    q_cols = st.columns(2)
    for idx, q_text in enumerate(suggested_questions):
        with q_cols[idx % 2]:
            if st.button(q_text, key=f"sugg_{idx}", use_container_width=True):
                st.session_state["pending_question"] = q_text
                st.rerun()


def _render_sources(sources: list[dict]) -> None:
    """Render collapsible source reference cards below an assistant answer."""
    if not sources:
        return
    with st.expander(f"Source References ({len(sources)})"):
        for s in sources:
            st.markdown(
                f"""
                <div style="background:#111114;border:1px solid #27272A;border-radius:8px;padding:12px;margin-bottom:8px;">
                    <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px;margin-bottom:6px;">
                        <span style="font-size:13px;font-weight:600;color:#C4B5FD;">
                            {html.escape(str(s['document_name']))} — Page {s['page_number']}
                        </span>
                        {status_badge(f"Distance: {s['distance']:.3f}", "accent")}
                    </div>
                    <div style="font-size:13px;color:#D4D4D8;line-height:1.5;">
                        {html.escape(str(s['text']))}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# Render chat history
for msg in st.session_state["messages"]:
    role_avatar = ":material/person:" if msg["role"] == "user" else ":material/auto_awesome:"
    with st.chat_message(msg["role"], avatar=role_avatar):
        if msg.get("refused"):
            st.warning(msg["content"])
        else:
            st.markdown(msg["content"])
        if msg.get("sources"):
            _render_sources(msg["sources"])

# Handle submitted or suggested question
user_prompt = st.chat_input("Ask a question about attendance, exams, or placements...")
if not user_prompt and st.session_state["pending_question"]:
    user_prompt = st.session_state["pending_question"]
    st.session_state["pending_question"] = None

if user_prompt:
    st.session_state["messages"].append({"role": "user", "content": user_prompt})
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(user_prompt)

    with st.chat_message("assistant", avatar=":material/auto_awesome:"):
        if not api_ready:
            reply = "GEMINI_API_KEY is not configured. Please set it in `.env`."
            st.error(reply)
            st.session_state["messages"].append({"role": "assistant", "content": reply})
            st.rerun()
        else:
            with st.spinner("Searching indexed documents and generating grounded answer..."):
                try:
                    res = answer_question(user_prompt, store)
                    st.session_state["messages"].append(
                        {
                            "role": "assistant",
                            "content": res.answer,
                            "sources": res.sources,
                            "refused": res.refused,
                        }
                    )
                    st.rerun()
                except GeminiClientError as exc:
                    st.error(f"Error: {exc}")
