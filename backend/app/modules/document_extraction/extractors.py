"""Layout-aware PyMuPDF (PDF), python-docx (DOCX), and TXT extractors with OCR fallback."""

from __future__ import annotations

import re
import zipfile
from io import BytesIO
from pathlib import Path
from statistics import median
from typing import Any

from docx import Document
from docx.document import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.core.constants import ResumeFileFormat
from app.core.exceptions import ValidationDomainError
from app.core.logging import get_logger
from app.modules.document_extraction.interfaces import OCRProvider
from app.modules.document_extraction.schemas import (
    ExtractedDocument,
    ExtractedTable,
    LayoutBlock,
)

logger = get_logger(__name__)

_PDF_MAGIC = b"%PDF"
_ZIP_MAGIC = b"PK\x03\x04"
_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[-*•◦▪‣–—]|\d+[.)])\s+")


def _iter_docx_block_items(parent: DocxDocument) -> list[Paragraph | Table]:
    """Yield DOCX paragraphs and tables in exact document body order."""
    items: list[Paragraph | Table] = []
    body = parent.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            items.append(Paragraph(child, parent))
        elif isinstance(child, CT_Tbl):
            items.append(Table(child, parent))
    return items


class MultiFormatDocumentExtractor:
    """Extracts ordered text, layout blocks, and tables from PDF, DOCX, and TXT files."""

    def __init__(
        self,
        *,
        ocr_provider: OCRProvider | None = None,
        enable_ocr_fallback: bool = True,
        ocr_min_chars_per_page: int = 40,
    ) -> None:
        self._ocr_provider = ocr_provider
        self._enable_ocr_fallback = enable_ocr_fallback
        self._ocr_min_chars_per_page = ocr_min_chars_per_page

    def extract(self, file_path: Path, file_format: ResumeFileFormat) -> ExtractedDocument:
        if not file_path.exists():
            raise ValidationDomainError(f"Resume file not found: {file_path.name}")

        raw_bytes = file_path.read_bytes()
        if not raw_bytes or not raw_bytes.strip():
            raise ValidationDomainError(
                "Uploaded resume file is empty.",
                error_code="empty_resume_file",
            )

        if file_format == ResumeFileFormat.PDF:
            return self._extract_pdf(raw_bytes)
        if file_format == ResumeFileFormat.DOCX:
            return self._extract_docx(raw_bytes)
        if file_format == ResumeFileFormat.TXT:
            return self._extract_txt(raw_bytes)

        raise ValidationDomainError(
            f"Unsupported resume file format: {file_format}",
            error_code="unsupported_file_format",
        )

    def _extract_pdf(self, raw_bytes: bytes) -> ExtractedDocument:
        if not raw_bytes.lstrip()[:8].startswith(_PDF_MAGIC):
            raise ValidationDomainError(
                "Corrupted or invalid PDF file (missing PDF header signature).",
                error_code="invalid_pdf",
            )

        try:
            import fitz  # PyMuPDF
        except ImportError as exc:
            raise ValidationDomainError(
                "PyMuPDF (fitz) is required for PDF extraction. Install project dependencies."
            ) from exc

        try:
            doc = fitz.open(stream=raw_bytes, filetype="pdf")
        except Exception as exc:
            raise ValidationDomainError(
                f"Corrupted PDF document could not be opened: {exc}",
                error_code="corrupted_pdf",
            ) from exc

        if doc.needs_pass:
            doc.close()
            raise ValidationDomainError(
                "Password-protected PDFs are not supported. Please upload an unlocked copy.",
                error_code="encrypted_pdf",
            )

        try:
            page_count = max(doc.page_count, 1)
            blocks: list[LayoutBlock] = []
            tables: list[ExtractedTable] = []
            ocr_pages: list[int] = []
            order = 0

            # Estimate baseline body font size for heading detection.
            font_sizes: list[float] = []
            for page in doc:
                page_dict: dict[str, Any] = page.get_text("dict")
                for b in page_dict.get("blocks", []):
                    for line in b.get("lines", []):
                        for span in line.get("spans", []):
                            text = str(span.get("text", "")).strip()
                            size = float(span.get("size", 0.0))
                            if text and size > 0:
                                font_sizes.append(size)
            body_font_size = median(font_sizes) if font_sizes else 10.5

            for page_idx, page in enumerate(doc):
                page_num = page_idx + 1
                page_text_parts: list[str] = []
                page_blocks: list[LayoutBlock] = []

                # Detect tables via PyMuPDF layout analyzer when available.
                table_bboxes: list[tuple[float, float, float, float]] = []
                if hasattr(page, "find_tables"):
                    try:
                        found = page.find_tables()
                        for t_idx, tbl in enumerate(found.tables):
                            extracted_rows = [
                                [str(cell or "").strip() for cell in row]
                                for row in tbl.extract()
                            ]
                            cleaned_rows = [r for r in extracted_rows if any(r)]
                            if cleaned_rows:
                                table_obj = ExtractedTable(
                                    page_number=page_num,
                                    table_index=t_idx,
                                    rows=cleaned_rows,
                                )
                                tables.append(table_obj)
                                table_bboxes.append(tuple(tbl.bbox))  # type: ignore[arg-type]
                                page_blocks.append(
                                    LayoutBlock(
                                        block_type="table",
                                        text=table_obj.to_markdown_text(),
                                        page_number=page_num,
                                        order=order,
                                    )
                                )
                                order += 1
                    except Exception as exc:
                        logger.warning("pdf_table_detection_skipped", page=page_num, error=str(exc))

                page_dict = page.get_text("dict", sort=True)
                for raw_block in page_dict.get("blocks", []):
                    if raw_block.get("type") != 0:  # skip image blocks
                        continue
                    bbox = raw_block.get("bbox", (0, 0, 0, 0))
                    if _overlaps_any(bbox, table_bboxes):
                        continue

                    lines_text: list[str] = []
                    block_sizes: list[float] = []
                    bold_flags: list[bool] = []
                    for line in raw_block.get("lines", []):
                        spans = line.get("spans", [])
                        line_str = "".join(str(s.get("text", "")) for s in spans).strip()
                        if line_str:
                            lines_text.append(line_str)
                        for s in spans:
                            if str(s.get("text", "")).strip():
                                block_sizes.append(float(s.get("size", body_font_size)))
                                bold_flags.append(bool(int(s.get("flags", 0)) & 16))

                    block_text = "\n".join(lines_text).strip()
                    if not block_text:
                        continue

                    avg_size = sum(block_sizes) / len(block_sizes) if block_sizes else body_font_size
                    is_bold = bool(bold_flags) and (sum(bold_flags) / len(bold_flags) >= 0.6)
                    is_heading = (
                        len(block_text) <= 90
                        and "\n" not in block_text
                        and (avg_size >= body_font_size + 1.5 or (is_bold and block_text.isupper()))
                    )
                    block_type = (
                        "heading"
                        if is_heading
                        else ("list_item" if _BULLET_PREFIX_RE.match(block_text) else "paragraph")
                    )

                    page_blocks.append(
                        LayoutBlock(
                            block_type=block_type,  # type: ignore[arg-type]
                            text=block_text,
                            page_number=page_num,
                            order=order,
                            is_heading=is_heading,
                            font_size=round(avg_size, 2),
                            is_bold=is_bold,
                        )
                    )
                    page_text_parts.append(block_text)
                    order += 1

                joined_page_text = "\n".join(page_text_parts).strip()

                # OCR fallback when a page appears scanned (very little selectable text).
                if (
                    self._enable_ocr_fallback
                    and self._ocr_provider is not None
                    and len(joined_page_text) < self._ocr_min_chars_per_page
                ):
                    pix = page.get_pixmap(dpi=200)
                    ocr_text = self._ocr_provider.extract_text_from_image(pix.tobytes("png")).strip()
                    if ocr_text:
                        ocr_pages.append(page_num)
                        page_blocks = [
                            LayoutBlock(
                                block_type="paragraph",
                                text=ocr_text,
                                page_number=page_num,
                                order=order,
                            )
                        ]
                        order += 1

                blocks.extend(page_blocks)

            full_text = "\n\n".join(b.text for b in blocks if b.text.strip()).strip()
            if not full_text:
                raise ValidationDomainError(
                    "No readable text could be extracted from the PDF (enable OCR for scanned files).",
                    error_code="empty_pdf_content",
                )

            raw_meta = doc.metadata or {}
            metadata = {k: str(v) for k, v in raw_meta.items() if v}
            return ExtractedDocument(
                text=full_text,
                file_format=ResumeFileFormat.PDF,
                page_count=page_count,
                blocks=blocks,
                tables=tables,
                ocr_used=bool(ocr_pages),
                ocr_pages=ocr_pages,
                metadata=metadata,
            )
        finally:
            doc.close()

    def _extract_docx(self, raw_bytes: bytes) -> ExtractedDocument:
        if not raw_bytes.startswith(_ZIP_MAGIC) or not zipfile.is_zipfile(BytesIO(raw_bytes)):
            raise ValidationDomainError(
                "Corrupted or invalid DOCX file (invalid ZIP container).",
                error_code="invalid_docx",
            )

        try:
            document = Document(BytesIO(raw_bytes))
        except Exception as exc:
            raise ValidationDomainError(
                f"Corrupted DOCX document could not be opened: {exc}",
                error_code="corrupted_docx",
            ) from exc

        blocks: list[LayoutBlock] = []
        tables: list[ExtractedTable] = []
        order = 0
        table_idx = 0

        for item in _iter_docx_block_items(document):
            if isinstance(item, Paragraph):
                text = item.text.strip()
                if not text:
                    continue
                style_name = (item.style.name if item.style else "") or ""
                is_heading = style_name.lower().startswith("heading") or style_name.lower() == "title"
                heading_level: int | None = None
                if style_name.lower().startswith("heading"):
                    digits = "".join(ch for ch in style_name if ch.isdigit())
                    heading_level = int(digits) if digits else 1
                is_list = (
                    "list" in style_name.lower() or bool(_BULLET_PREFIX_RE.match(text))
                )
                is_bold = any(run.bold for run in item.runs if run.text.strip())
                blocks.append(
                    LayoutBlock(
                        block_type="heading" if is_heading else ("list_item" if is_list else "paragraph"),
                        text=text,
                        page_number=1,
                        order=order,
                        is_heading=is_heading,
                        is_bold=is_bold,
                        heading_level=heading_level,
                    )
                )
                order += 1
            elif isinstance(item, Table):
                rows = [
                    [cell.text.replace("\n", " ").strip() for cell in row.cells]
                    for row in item.rows
                ]
                cleaned_rows = [r for r in rows if any(r)]
                if cleaned_rows:
                    table_obj = ExtractedTable(
                        page_number=1,
                        table_index=table_idx,
                        rows=cleaned_rows,
                    )
                    tables.append(table_obj)
                    blocks.append(
                        LayoutBlock(
                            block_type="table",
                            text=table_obj.to_markdown_text(),
                            page_number=1,
                            order=order,
                        )
                    )
                    table_idx += 1
                    order += 1

        full_text = "\n\n".join(b.text for b in blocks if b.text.strip()).strip()
        if not full_text:
            raise ValidationDomainError(
                "No readable text could be extracted from the DOCX document.",
                error_code="empty_docx_content",
            )

        return ExtractedDocument(
            text=full_text,
            file_format=ResumeFileFormat.DOCX,
            page_count=1,
            blocks=blocks,
            tables=tables,
            metadata={"source": "python-docx"},
        )

    def _extract_txt(self, raw_bytes: bytes) -> ExtractedDocument:
        if b"\x00" in raw_bytes[:512]:
            raise ValidationDomainError(
                "Binary content detected in plain text file.",
                error_code="invalid_txt",
            )
        text = raw_bytes.decode("utf-8", errors="replace").strip()
        if not text:
            raise ValidationDomainError("Plain text resume file is empty.", error_code="empty_txt")

        blocks = [
            LayoutBlock(
                block_type="list_item" if _BULLET_PREFIX_RE.match(line) else "paragraph",
                text=line.strip(),
                page_number=1,
                order=idx,
            )
            for idx, line in enumerate(text.splitlines())
            if line.strip()
        ]
        return ExtractedDocument(
            text=text,
            file_format=ResumeFileFormat.TXT,
            page_count=1,
            blocks=blocks,
            metadata={"encoding": "utf-8"},
        )


def _overlaps_any(
    bbox: tuple[float, float, float, float],
    regions: list[tuple[float, float, float, float]],
) -> bool:
    bx0, by0, bx1, by1 = bbox
    for rx0, ry0, rx1, ry1 in regions:
        if bx0 < rx1 and bx1 > rx0 and by0 < ry1 and by1 > ry0:
            return True
    return False
