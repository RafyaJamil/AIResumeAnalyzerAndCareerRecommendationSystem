"""Schemas for layout-aware document extraction, tables, and OCR metadata."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.core.constants import ResumeFileFormat

LayoutBlockType = Literal["heading", "paragraph", "list_item", "table"]


class ExtractedTable(BaseModel):
    page_number: int = Field(default=1, ge=1)
    table_index: int = Field(default=0, ge=0)
    rows: list[list[str]] = Field(default_factory=list)

    def to_markdown_text(self) -> str:
        if not self.rows:
            return ""
        return "\n".join(" | ".join(cell.strip() for cell in row) for row in self.rows)


class LayoutBlock(BaseModel):
    block_type: LayoutBlockType
    text: str
    page_number: int = Field(default=1, ge=1)
    order: int = Field(ge=0)
    is_heading: bool = False
    font_size: float | None = None
    is_bold: bool = False
    heading_level: int | None = None


class ExtractedDocument(BaseModel):
    text: str
    file_format: ResumeFileFormat
    page_count: int = Field(ge=1)
    blocks: list[LayoutBlock] = Field(default_factory=list)
    tables: list[ExtractedTable] = Field(default_factory=list)
    ocr_used: bool = False
    ocr_pages: list[int] = Field(default_factory=list)
    metadata: dict[str, str] = Field(default_factory=dict)
