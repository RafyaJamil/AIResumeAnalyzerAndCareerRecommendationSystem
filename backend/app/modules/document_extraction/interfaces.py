"""Interfaces for document text extraction."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from app.core.constants import ResumeFileFormat
from app.modules.document_extraction.schemas import ExtractedDocument


class DocumentExtractor(Protocol):
    """Protocol implemented by file-format-specific text extractors."""

    def extract(self, file_path: Path, file_format: ResumeFileFormat) -> ExtractedDocument: ...
