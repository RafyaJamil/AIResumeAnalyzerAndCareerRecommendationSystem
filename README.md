# AI Resume Analyzer & Intelligent Career Recommendation System (CareerLens AI)

A modular, production-oriented, full-stack **Agentic AI** platform built with **FastAPI**, **PostgreSQL + pgvector**, **SQLAlchemy 2.0**, **Alembic**, **LangGraph**, **Hugging Face Transformers**, **GLiNER**, **Sentence Transformers**, **spaCy**, **Redis + Celery**, **React + TypeScript**, and **Docker**.

## Implemented Capabilities

1. **Authentication & Security:** Argon2id password hashing, JWT access + rotated SHA-256 refresh tokens, user-level data isolation, upload size/format validation, sliding-window rate limiting (`RateLimitMiddleware`), and prompt-injection sanitization for uploaded resumes.
2. **Document & 10-Stage NLP Pipeline:** PyMuPDF (`fitz`) PDF extraction with table/layout detection, `python-docx` extraction, PaddleOCR fallback for scanned PDFs, NFKC cleaning, section segmentation, tokenization/sentence extraction (`spaCy` + deterministic fallback), GLiNER + BERT NER, hybrid skill extraction with taxonomy synonym normalization, and `pgvector` chunk embeddings.
3. **LangGraph Resume Audit Agent (with HITL):** 13 analysis modules, explainable 6-dimension rubric scoring with explicit limitations, and human-in-the-loop review (`accept`, `reject`, `edit`, `request_another_version`) stored in PostgreSQL without altering the original uploaded resume.
4. **LangGraph Career Discovery Agent:** ESCO/O*NET-aligned 12-role career knowledge base, hybrid ranking (TF-IDF, BGE/SBERT embeddings, cross-encoder reranking, weighted skill overlap, education/experience relevance, optional XGBoost/LightGBM artifact ranker), and evidence-grounded career Q&A.
5. **LangGraph Skill Gap Analysis Agent:** Evidence-based proficiency estimation (never assuming mastery from keyword mentions alone), 5-category skill classification, prerequisite-aware prioritization, and multi-career comparison.
6. **LangGraph Personalized Learning Plan Agent:** Prerequisite-ordered weekly roadmaps paced to user availability (5/10/15/custom hrs/week), curated verified resources (zero invented URLs), roadmap regeneration, and milestone progress tracking.
7. **Central LangGraph Career Intelligence Coordinator:** Orchestrates all 4 specialized agents using typed, ownership-enforced tools, thread-scoped checkpoints, `AgentExecution` audit logs, and approval gates for consequential actions.
8. **12-Page React + TypeScript Frontend:** Landing page, Register, Login, Main Dashboard, Resume Upload & Extraction, Resume Analysis Report, HITL Suggestions Review, Career Recommendations, Career Details, Skill Gap Dashboard, Personalized Learning Roadmap, AI Career Assistant Chat, and User Profile & Settings.

## Quick Start (Docker Compose)

1. Copy `.env.example` to `.env` and set secure values for `JWT_SECRET_KEY` (>= 32 chars) and `POSTGRES_PASSWORD`.
   ```bash
   cp .env.example .env
   ```
2. Build and start PostgreSQL (`pgvector`), Redis, FastAPI backend, Celery worker, and React/Nginx frontend:
   ```bash
   docker compose up --build -d
   ```
3. Apply Alembic migrations and seed the ESCO/O*NET career knowledge base & curated learning resources:
   ```bash
   docker compose exec backend alembic upgrade head
   ```
4. Open:
   - **Frontend:** http://localhost:3000
   - **Swagger API Docs:** http://localhost:8000/docs
   - **Readiness Probe:** http://localhost:8000/api/v1/health/ready

## Local Development & Testing

### Backend
```bash
cd backend
python -m venv .venv
# Activate .venv, then:
pip install -r requirements.txt
pip install -e ".[dev]"
# Optional ML & OCR extras:
pip install -e ".[ml,ocr]"

pytest
ruff check app tests
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run typecheck
npm run build
npm run dev
```
