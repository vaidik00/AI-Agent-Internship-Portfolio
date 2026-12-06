"""Streamlit chat interface for Project 3: Campus FAQ Agent."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from shared.config import Config
from shared.gemini_client import GeminiClientError
from shared.utils import apply_common_styles, render_api_key_status
from shared.validators import validate_uploaded_file

from document_processor import PDFExtractionError, extract_and_chunk_pdf
from embeddings import generate_embeddings
from rag_pipeline import answer_question
from vector_store import CampusVectorStore

st.set_page_config(page_title="Campus FAQ Agent", page_icon="🎓", layout="wide")
apply_common_styles()

SAMPLE_PDF = Path(__file__).resolve().parent / "documents" / "campus_handbook.pdf"

st.title("🎓 Campus FAQ Agent (Document-Grounded RAG)")
st.caption(
    "Answers questions exclusively from indexed department PDFs with page-level citations and strict refusal."
)

if "vector_store" not in st.session_state:
    st.session_state["vector_store"] = CampusVectorStore()
if "messages" not in st.session_state:
    st.session_state["messages"] = []

store: CampusVectorStore = st.session_state["vector_store"]

# Sidebar: Document Management
st.sidebar.header("Knowledge Base")
api_ready = render_api_key_status()

uploaded_pdf = st.sidebar.file_uploader("Upload Department PDF", type=["pdf"])
if uploaded_pdf is not None and st.sidebar.button("Index Uploaded PDF", use_container_width=True):
    ok, msg = validate_uploaded_file(
        uploaded_pdf.name, uploaded_pdf.size, [".pdf"], Config.MAX_UPLOAD_SIZE_MB
    )
    if not ok:
        st.sidebar.error(msg)
    elif not api_ready:
        st.sidebar.error("Configure GEMINI_API_KEY to generate embeddings.")
    else:
        try:
            chunks = extract_and_chunk_pdf(uploaded_pdf.read(), uploaded_pdf.name)
            embs = generate_embeddings([c.text for c in chunks])
            store.add_chunks(chunks, embs)
            st.sidebar.success(f"Indexed {len(chunks)} chunks from {uploaded_pdf.name}.")
        except (PDFExtractionError, GeminiClientError) as exc:
            st.sidebar.error(str(exc))

if st.sidebar.button("Load Sample Campus Handbook", use_container_width=True):
    if not api_ready:
        st.sidebar.error("Configure GEMINI_API_KEY to generate embeddings.")
    else:
        try:
            chunks = extract_and_chunk_pdf(SAMPLE_PDF.read_bytes(), SAMPLE_PDF.name)
            embs = generate_embeddings([c.text for c in chunks])
            store.add_chunks(chunks, embs)
            st.sidebar.success(f"Indexed {len(chunks)} chunks from {SAMPLE_PDF.name}.")
        except (PDFExtractionError, GeminiClientError) as exc:
            st.sidebar.error(str(exc))

indexed_docs = store.list_documents()
st.sidebar.subheader(f"Indexed Documents ({len(indexed_docs)})")
for doc_name in indexed_docs:
    c1, c2 = st.sidebar.columns([3, 1])
    c1.write(f"📄 {doc_name}")
    if c2.button("🗑️", key=f"del_{doc_name}"):
        store.delete_document(doc_name)
        st.rerun()

if st.sidebar.button("Clear Conversation", use_container_width=True):
    st.session_state["messages"] = []
    st.rerun()

# Chat History
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("View Retrieved Sources"):
                for s in msg["sources"]:
                    st.markdown(
                        f"**{s['document_name']} (Page {s['page_number']})** "
                        f"— cosine distance: `{s['distance']:.3f}`\n\n> {s['text']}"
                    )

# Chat Input
if prompt := st.chat_input("Ask a question about attendance, exams, or placements..."):
    st.session_state["messages"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        if not indexed_docs:
            reply = "No documents are indexed yet. Please load the Sample Campus Handbook or upload a PDF."
            st.warning(reply)
            st.session_state["messages"].append({"role": "assistant", "content": reply})
        elif not api_ready:
            reply = "GEMINI_API_KEY is not configured. Please set it in `.env`."
            st.error(reply)
            st.session_state["messages"].append({"role": "assistant", "content": reply})
        else:
            with st.spinner("Searching documents and generating grounded answer..."):
                try:
                    res = answer_question(prompt, store)
                    st.markdown(res.answer)
                    if res.sources:
                        with st.expander("View Retrieved Sources"):
                            for s in res.sources:
                                st.markdown(
                                    f"**{s['document_name']} (Page {s['page_number']})** "
                                    f"— cosine distance: `{s['distance']:.3f}`\n\n> {s['text']}"
                                )
                    st.session_state["messages"].append(
                        {"role": "assistant", "content": res.answer, "sources": res.sources}
                    )
                except GeminiClientError as exc:
                    st.error(f"Error: {exc}")
