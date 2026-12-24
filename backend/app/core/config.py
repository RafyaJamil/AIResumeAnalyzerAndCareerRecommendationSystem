"""Environment-driven application configuration using Pydantic v2 Settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded strictly from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "AI Resume Analyzer & Career Recommendation System"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # Security / JWT (no default real secret in production)
    jwt_secret_key: SecretStr = Field(
        ...,
        description="Signing key for JWT access tokens. Must be set via environment variable.",
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 120

    # Database (PostgreSQL + pgvector)
    database_url: str = Field(
        ...,
        description="Async SQLAlchemy DSN, e.g. postgresql+asyncpg://user:pass@host:5432/db",
    )
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_echo: bool = False

    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # File storage
    upload_dir: Path = Path("./data/uploads")
    max_upload_size_mb: int = 10

    # AI / ML model identifiers (lazy-loaded on demand)
    # Note: If switching EMBEDDING_MODEL_NAME to BAAI/bge-base-en-v1.5 (768-dim),
    # set EMBEDDING_DIMENSION=768 and apply a matching Alembic migration for embeddings.embedding.
    embedding_model_name: str = "BAAI/bge-small-en-v1.5"
    embedding_dimension: int = 384
    cross_encoder_model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    enable_cross_encoder_reranking: bool = True
    hf_ner_model_name: str = "dslim/bert-base-NER"
    hf_skill_model_name: str = "jjzha/jobbert_knowledge_extraction"
    hf_zero_shot_model_name: str = "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"
    gliner_model_name: str = "urchade/gliner_medium-v2.1"
    spacy_model_name: str = "en_core_web_sm"
    enable_ocr_fallback: bool = True
    ocr_min_chars_per_page: int = 40
    ocr_language: str = "en"
    ml_device: str = "cpu"
    hf_cache_dir: Path | None = None
    career_ranker_model_path: Path | None = None

    # Provider-agnostic LLM configuration (OpenAI-compatible endpoint)
    llm_base_url: str | None = None
    llm_api_key: SecretStr | None = None
    llm_model_name: str | None = None
    llm_timeout_seconds: float = 60.0
    llm_temperature: float = 0.2

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_secret_strength(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value()
        if len(raw) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters long.")
        return value

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_base_url and self.llm_api_key and self.llm_model_name)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()  # type: ignore[call-arg]
