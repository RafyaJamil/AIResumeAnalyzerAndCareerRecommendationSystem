"""Section-aware overlapping text chunker for pgvector RAG indexing."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.modules.nlp_processing.schemas import SegmentedSection


class TextChunk(BaseModel):
    chunk_index: int = Field(ge=0)
    content: str
    section_type: str = "other"
    heading: str | None = None


def chunk_resume_sections(
    sections: list[SegmentedSection],
    *,
    max_words: int = 180,
    overlap_words: int = 35,
) -> list[TextChunk]:
    """Split ordered resume sections into overlapping chunks suitable for embedding retrieval."""
    chunks: list[TextChunk] = []
    safe_overlap = min(overlap_words, max(max_words - 1, 0))
    step = max(max_words - safe_overlap, 1)

    for section in sections:
        header_prefix = f"{section.heading}: " if section.heading else ""
        words = section.content.split()
        if not words:
            continue
        if len(words) <= max_words:
            chunks.append(
                TextChunk(
                    chunk_index=len(chunks),
                    content=f"{header_prefix}{section.content}".strip(),
                    section_type=section.section_type.value,
                    heading=section.heading,
                )
            )
            continue

        for start in range(0, len(words), step):
            window = words[start : start + max_words]
            if not window:
                break
            chunks.append(
                TextChunk(
                    chunk_index=len(chunks),
                    content=f"{header_prefix}{' '.join(window)}".strip(),
                    section_type=section.section_type.value,
                    heading=section.heading,
                )
            )
            if start + max_words >= len(words):
                break

    return chunks
