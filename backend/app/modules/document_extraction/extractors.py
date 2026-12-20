"""Concrete PDF, DOCX, and TXT document extractors."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from app.core.constants import ResumeFileFormat
from app.core.exceptions import ValidationDomainError
from app.modules.document_extraction.schemas import ExtractedDocument


class MultiFormatDocumentExtractor:
    """Extracts plain text and metadata from PDF, DOCX, and TXT resume files."""

    def extract(self, file_path: Path, file_format: ResumeFileFormat) -> ExtractedDocument:
        if not file_path.exists():
            raise ValidationDomainError(f"Resume file not found: {file_path.name}")

        raw_bytes = file_path.read_bytes()
        if not raw_bytes:
            raise ValidationDomainError("Uploaded resume file is empty.")

        if file_format == ResumeFileFormat.PDF:
            return self._extract_pdf(raw_bytes)
        if file_format == ResumeFileFormat.DOCX:
            return self._extract_docx(raw_bytes)
        if file_format == ResumeFileFormat.TXT:
            return self._extract_txt(raw_bytes)

        raise ValidationDomainError(f"Unsupported file format: {file_format}")

    def _extract_pdf(self, raw_bytes: bytes) -> ExtractedDocument:
        reader = PdfReader(BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        metadata = {
            k.lstrip("/"): str(v)
            for k, v in (reader.metadata or {}).items()
            if v is not None
        }
        return ExtractedDocument(
            text="\n\n".join(pages).strip(),
            file_format=ResumeFileFormat.PDF,
            page_count=max(len(pages), 1),
            metadata=metadata,
        )

    def _extract_docx(self, raw_bytes: bytes) -> ExtractedDocument:
        document = Document(BytesIO(raw_bytes))
        paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
        table_lines = [
            " | ".join(cell.text.strip() for cell in row.cells)
            for table in document.tables
            for row in table.rows
        ]
        combined = "\n".join([*paragraphs, *table_lines]).strip()
        return ExtractedDocument(
            text=combined,
            file_format=ResumeFileFormat.DOCX,
            page_count=1,
            metadata={"source": "python-docx"},
        )

    def _extract_txt(self, raw_bytes: bytes) -> ExtractedDocument:
        text = raw_bytes.decode("utf-8", errors="replace").strip()
        return ExtractedDocument(
            text=text,
            file_format=ResumeFileFormat.TXT,
            page_count=1,
            metadata={"encoding": "utf-8"},
        )
