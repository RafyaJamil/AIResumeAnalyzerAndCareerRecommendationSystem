"""Schemas for Named Entity Recognition outputs."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RecognizedEntity(BaseModel):
    label: str
    text: str
    start_char: int = Field(ge=0)
    end_char: int = Field(ge=0)
    confidence: float = Field(ge=0.0, le=1.0)
    source_model: str
