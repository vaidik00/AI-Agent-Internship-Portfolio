# AI Agent Development Portfolio

A collection of four independent, production-structured AI applications demonstrating practical AI engineering, workflow automation, retrieval-augmented generation (RAG), human-in-the-loop systems, and source-grounded research synthesis.

## Projects

1. **[01 - Workflow Automation Agent](./01-workflow-automation-agent/README.md)**: Deterministic spreadsheet validation paired with Gemini structured JSON status note generation and downloadable Excel/CSV reports.
2. **[02 - Review Summariser](./02-review-summariser/README.md)**: Customer review sentiment classification, theme extraction, executive summarisation, and a mandatory Human-in-the-Loop response approval workflow.
3. **[03 - Campus FAQ Agent](./03-campus-faq-agent/README.md)**: Document-grounded RAG chatbot using PyMuPDF, ChromaDB, and Gemini with strict relevance thresholding, source citations, and refusal behaviour.
4. **[04 - Research Brief Generator](./04-research-brief-generator/README.md)**: Source-backed one-page market research brief generator with claim-to-source verification and ReportLab PDF export.

## Quick Start

1. **Clone & enter the repository**:
   ```bash
   cd AI-Agent-Internship-Portfolio
   ```
2. **Create a virtual environment & install dependencies**:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```
3. **Configure environment variables**:
   Copy `.env.example` to `.env` and add your `GEMINI_API_KEY`:
   ```bash
   copy .env.example .env
   ```
4. **Run any project**:
   ```bash
   streamlit run 01-workflow-automation-agent/app.py
   ```
