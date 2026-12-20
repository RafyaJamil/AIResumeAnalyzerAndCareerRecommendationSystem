"""Shared pytest fixtures for backend foundation tests."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest

# Provide isolated test env vars without touching real secrets.
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-signing-key-with-more-than-32-chars")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://test_user:test_pass@localhost:5432/test_db",
)

from app.core.config import Settings


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret_key="test-only-signing-key-with-more-than-32-chars",  # type: ignore[arg-type]
        database_url="postgresql+asyncpg://test_user:test_pass@localhost:5432/test_db",
        llm_base_url=None,
        llm_api_key=None,
        llm_model_name=None,
    )


@pytest.fixture
def sample_user_id():
    return uuid4()
