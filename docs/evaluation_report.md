# AI Model Evaluation & Optimization Report

> **Zero-Fabrication Policy:** This report records only metrics directly observed during execution. Components requiring optional dependencies (`pydantic`, `langgraph`, `fitz`, `docx`, `paddleocr`, `spacy`, `transformers`, `gliner`, `sentence_transformers`, `sqlalchemy`) are marked **SKIPPED** until run inside a configured Python virtual environment or Docker container.

See `backend/evaluation/` (`dataset.py`, `metrics.py`, `run_evaluation.py`) for the reproducible 7-component evaluation harness.

## Observed Benchmark Results (Python 3.14.2)

- **TTL-LRU Embedding & Reranker Cache (`app.core.cache.TTLLRUCache`):**
  - 500 writes (384-dim vectors): `1.556 ms`
  - Cache hit latency: `p50 = 0.002 ms`, `p95 = 0.002 ms`
  - Hit rate: `1.0`
- **Backend Syntax Check:** `156` Python files compiled cleanly (`py_compile`).
- **Frontend Build:** `tsc --noEmit` + `vite build` passed with `0` errors.
- **Full ML / LangGraph / Parsing Components:** Skipped in global Python `3.14.2` (`No module named 'pydantic'` / `'langgraph'`). Run `python backend/evaluation/run_evaluation.py` inside `.venv` or `docker compose exec backend` after installing `requirements.txt` and `.[dev,ml,ocr]`.

## Implemented Optimizations
1. **TTL-LRU Cache (`backend/app/core/cache.py`):** Memoizes `SentenceTransformerEmbeddingProvider.embed_texts` (with `batch_size=32`) and `CrossEncoderReranker.score_pairs`.
2. **Eager-Loading DB Query (`backend/app/db/repositories/careers.py`):** Added `list_catalog_with_skills()` using `selectinload` to prevent N+1 queries.
3. **Swappable AI Component Registry (`backend/app/core/ai_registry.py`):** Centralizes all 8 AI/ML/OCR/LLM adapters behind `Settings`.
