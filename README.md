# AI Resume Analyzer & Intelligent Career Recommendation System

A modular, scalable, full-stack Agentic AI platform built with **FastAPI**, **PostgreSQL + pgvector**, **SQLAlchemy 2.0**, **Alembic**, **LangGraph**, **Hugging Face Transformers**, **Sentence Transformers**, **Redis + Celery**, **React + TypeScript**, and **Docker**.

> **Current Phase:** **Phase 1 — Project Foundation**
> Clean architecture, security (Argon2 + JWT rotation), database schema + `pgvector` HNSW indexes, modular AI/ML adapters, LangGraph workflow graph, Celery worker setup, FastAPI `/api/v1` API, React/TS frontend shell, and Docker Compose orchestration are in place. No hardcoded fake AI results or embedded secrets are used.

## Architecture Overview

See the full architecture specification in [docs/architecture.md](docs/architecture.md).

- `backend/app/core/` — Env-based settings (`pydantic-settings`), structured JSON logging (`structlog`), exception hierarchy, Argon2id & JWT security.
- `backend/app/db/` — Async SQLAlchemy 2.0 engine, ORM entities, and `pgvector` HNSW indexes; Alembic migrations in `backend/alembic/`.
- `backend/app/modules/` — Independent domain, AI adapter, and orchestration modules:
  - `auth`, `document_extraction`, `resume_processing`, `nlp_processing`, `ner`, `skill_extraction`, `vector_search`, `llm`, `resume_evaluation`, `career_recommendation`, `skill_gap`, `learning_plan`, `agents` (LangGraph).
- `backend/app/workers/` — Celery + Redis background task definitions.
- `backend/app/api/v1/` — Versioned REST routers with dependency injection.
- `frontend/` — Modular React + TypeScript + Vite SPA with typed API client and protected routing.

## Quick Start (Docker Compose)

1. Copy `.env.example` to `.env` and fill in secure values for `JWT_SECRET_KEY` and `POSTGRES_PASSWORD`.
   ```bash
   cp .env.example .env
   ```
2. Start all services:
   ```bash
   docker compose up --build
   ```
3. Run database migrations:
   ```bash
   docker compose exec backend alembic upgrade head
   ```
4. Open:
   - Frontend: http://localhost:3000
   - API Swagger Docs: http://localhost:8000/docs
   - Readiness Probe: http://localhost:8000/api/v1/health/ready

## Local Development

### Backend
```bash
cd backend
python -m venv .venv
# Activate .venv, then:
pip install -e ".[dev]"
# Optional ML stack (transformers, sentence-transformers, torch):
pip install -e ".[ml]"

pytest
ruff check app tests
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run typecheck
npm run dev
```
