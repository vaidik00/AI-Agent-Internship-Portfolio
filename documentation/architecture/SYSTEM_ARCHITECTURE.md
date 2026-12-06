# System Architecture Diagrams

## 1. Workflow Automation Agent
```mermaid
flowchart LR
    A[CSV / XLSX Upload] --> B[Pandas Deterministic Processor]
    B --> C{Validation Rules}
    C -->|Valid| D[Summary Metrics]
    C -->|Exceptions| E[Exception Table]
    E --> F[Gemini Structured JSON]
    F --> G[Streamlit Dashboard + Excel/CSV Export]
```

## 2. Review Summariser (HITL)
```mermaid
flowchart LR
    A[Reviews CSV] --> B[Clean & Deduplicate]
    B --> C[Gemini Sentiment & Themes]
    C --> D[Executive Summary]
    C --> E[Draft Polite Responses]
    E --> F[Human-in-the-Loop Edit/Approve/Reject]
    F --> G[Export CSV Report]
```

## 3. Campus FAQ Agent (RAG)
```mermaid
flowchart LR
    A[Department PDFs] --> B[PyMuPDF Extract & Chunk]
    B --> C[Gemini Embeddings]
    C --> D[ChromaDB Vector Store]
    E[User Question] --> F[Query Embedding]
    F --> D
    D --> G{Cosine Distance <= 0.55?}
    G -->|No| H[Refuse: I don't know]
    G -->|Yes| I[Grounded Gemini Answer + Citations]
```

## 4. Research Brief Generator
```mermaid
flowchart LR
    A[Topic + Sources / URLs] --> B[Source Collector]
    B --> C[Gemini Claim Extraction]
    C --> D[Deterministic Excerpt & URL Verifier]
    D --> E[Verified Claims Only]
    E --> F[Gemini One-Page Brief]
    F --> G[ReportLab PDF Export]
```
