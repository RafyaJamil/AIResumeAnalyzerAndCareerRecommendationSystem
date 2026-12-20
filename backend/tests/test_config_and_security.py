"""Foundation tests for configuration validation, Argon2 hashing, and JWT utilities."""

from __future__ import annotations

from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)


def test_short_jwt_secret_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(
            jwt_secret_key="too-short",  # type: ignore[arg-type]
            database_url="postgresql+asyncpg://u:p@localhost:5432/db",
        )


def test_password_hash_and_verify() -> None:
    hashed = hash_password("StrongP@ssword123")
    assert hashed != "StrongP@ssword123"
    assert verify_password("StrongP@ssword123", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_access_token_round_trip(test_settings: Settings, sample_user_id) -> None:
    token, expires_at = create_access_token(
        subject=sample_user_id,
        role="user",
        settings=test_settings,
    )
    assert expires_at is not None
    payload = decode_access_token(token, test_settings)
    assert payload["sub"] == str(sample_user_id)
    assert payload["role"] == "user"
    assert payload["type"] == "access"


def test_expired_jwt_rejected(test_settings: Settings, sample_user_id) -> None:
    token, _ = create_access_token(
        subject=sample_user_id,
        role="user",
        settings=test_settings,
        expires_delta=timedelta(seconds=-5),
    )
    with pytest.raises(AuthenticationError):
        decode_access_token(token, test_settings)


def test_opaque_token_hash_is_deterministic() -> None:
    assert hash_opaque_token("abc") == hash_opaque_token("abc")
    assert hash_opaque_token("abc") != hash_opaque_token("def")
