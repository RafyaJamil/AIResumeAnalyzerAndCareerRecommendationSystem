"""File storage backend abstraction with safe local disk implementation."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol
from uuid import uuid4

from app.core.exceptions import ValidationDomainError


class FileStorageBackend(Protocol):
    """Abstract storage interface so local disk can be swapped for S3/GCS."""

    def save(self, *, owner_prefix: str, extension: str, content: bytes) -> str: ...
    def resolve_path(self, storage_key: str) -> Path: ...
    def delete(self, storage_key: str) -> None: ...


class LocalFileStorage:
    """Stores uploaded files inside a sandboxed root directory preventing path traversal."""

    def __init__(self, root_dir: Path) -> None:
        self._root_dir = root_dir.resolve()
        self._root_dir.mkdir(parents=True, exist_ok=True)

    def save(self, *, owner_prefix: str, extension: str, content: bytes) -> str:
        safe_ext = extension.lower() if extension.startswith(".") else f".{extension.lower()}"
        safe_owner = "".join(ch for ch in owner_prefix if ch.isalnum() or ch in ("-", "_"))
        if not safe_owner:
            raise ValidationDomainError("Invalid storage owner prefix.")
        storage_key = f"{safe_owner}/{uuid4().hex}{safe_ext}"
        target = self.resolve_path(storage_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return storage_key

    def resolve_path(self, storage_key: str) -> Path:
        candidate = (self._root_dir / storage_key).resolve()
        if not candidate.is_relative_to(self._root_dir):
            raise ValidationDomainError("Unsafe storage key rejected.")
        return candidate

    def delete(self, storage_key: str) -> None:
        target = self.resolve_path(storage_key)
        if target.exists():
            target.unlink()
