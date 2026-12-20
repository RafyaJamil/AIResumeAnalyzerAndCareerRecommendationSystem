# System Architecture Summary

For the complete rendered diagrams and design plan generated during Phase 1, see the project plan artifact. This document tracks the core repository architecture contract:

## Layers
1. **Presentation**: React + TypeScript SPA (`frontend/`) and FastAPI REST API v1 (`backend/app/api/v1/`).
2. **Application & Orchestration**: Domain services (`backend/app/modules/*`), LangGraph `StateGraph` (`backend/app/modules/agents/`), and Celery async workers (`backend/app/workers/`).
3. **AI / ML Adapters** (lazy-loaded, environment-configured, zero fake outputs):
   - Document extraction: `pypdf`, `python-docx`, UTF-8 text.
   - Embeddings: `BAAI/bge-small-en-v1.5` (384-dim, configurable via `EMBEDDING_MODEL_NAME`).
   - NER: `dslim/bert-base-NER` / `jjzha/jobbert_knowledge_extraction`.
   - Zero-shot classification: `MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli`.
   - LLM client: Provider-agnostic OpenAI-compatible async HTTP client (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL_NAME`).
4. **Persistence**: PostgreSQL 16 with `pgvector` HNSW cosine indexes, SQLAlchemy 2.0 async ORM, Alembic migrations, Redis broker/backend, and pluggable `FileStorageBackend`.

## Security & Reliability Rules
- Zero secrets in source code; Pydantic Settings fails fast on missing/weak `JWT_SECRET_KEY` or missing `DATABASE_URL`.
- Passwords hashed with Argon2id; opaque refresh tokens stored as SHA-256 hashes and rotated on every refresh.
- Missing provider credentials return HTTP `503 Service Unavailable`; pending pipeline phases return HTTP `501 Not Implemented`.
