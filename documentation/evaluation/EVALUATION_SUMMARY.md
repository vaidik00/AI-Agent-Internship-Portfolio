# Evaluation Summary

All automated unit tests were executed in `.venv` (`Python 3.13.9`, `pytest 9.2.0`):

| Project | Test File | Tests Run | Passed | Failed |
| :--- | :--- | :---: | :---: | :---: |
| 01 - Workflow Automation Agent | `01-workflow-automation-agent/tests/test_processor.py` | 6 | 6 | 0 |
| 02 - Review Summariser | `02-review-summariser/tests/test_review_processor.py` | 4 | 4 | 0 |
| 03 - Campus FAQ Agent | `03-campus-faq-agent/tests/test_rag_pipeline.py` | 3 | 3 | 0 |
| 04 - Research Brief Generator | `04-research-brief-generator/tests/test_research_brief.py` | 3 | 3 | 0 |
| **Total** | | **16** | **16** | **0** |

> **Note**: Live Gemini API calls (structured JSON generation, embeddings, and RAG synthesis) require configuring `GEMINI_API_KEY` in `.env` (copied from `.env.example`).
