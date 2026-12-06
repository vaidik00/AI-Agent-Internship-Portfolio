# 01 — Workflow Automation Agent

An AI-powered employee attendance monitoring dashboard that combines **deterministic Python/Pandas validation** with **Gemini structured JSON status reporting**.

## Features
- Upload `.csv` or `.xlsx` attendance spreadsheets (or load the 35-record sample dataset).
- Deterministic exception detection: Low Attendance (`< 75%`), Invalid Record (missing ID), Incomplete Record (missing name), Duplicate Record, Invalid Attendance (`< 0`, `> 100`, or non-numeric).
- Interactive Streamlit dashboard with KPIs, Plotly exception distribution chart, and filterable exception table.
- Gemini structured JSON status report (`overall_summary`, `exception_descriptions`, `recommended_actions`, `status_notes`).
- Downloadable `.xlsx` (multi-sheet) and `.csv` audit reports.

## Run Locally
```bash
streamlit run 01-workflow-automation-agent/app.py
```

## Run Tests
```bash
pytest 01-workflow-automation-agent/tests/
```
