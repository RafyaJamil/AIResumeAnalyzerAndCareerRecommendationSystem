"""Interfaces for document extraction and OCR fallback providers."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from app.core.constants import ResumeFileFormat
from app.modules.document_extraction.schemas import ExtractedDocument


class OCRProvider(Protocol):
    """Protocol for OCR engines extracting text from rendered page images."""

    def extract_text_from_image(self, image_bytes: bytes) -> str: ...


class DocumentExtractor(Protocol):
    """Protocol implemented by file-format-specific text and layout extractors."""

    def extract(self, file_path: Path, file_format: ResumeFileFormat) -> ExtractedDocument: ...
