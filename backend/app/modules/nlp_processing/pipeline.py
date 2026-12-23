"""Full 10-stage modular NLP resume preprocessing and structured extraction pipeline."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime

from app.core.constants import ResumeSectionType
from app.modules.document_extraction.schemas import LayoutBlock
from app.modules.nlp_processing.interfaces import LinguisticProcessor, SectionClassifier
from app.modules.nlp_processing.linguistics import DeterministicLinguisticProcessor
from app.modules.nlp_processing.schemas import ProcessedResumeText, SegmentedSection
from app.modules.nlp_processing.section_extractors import (
    extract_certifications,
    extract_contact_info,
    extract_education,
    extract_experience,
    extract_projects,
)
from app.modules.nlp_processing.temporal import (
    compute_merged_duration_months,
    extract_date_ranges,
)

_WHITESPACE_RE = re.compile(r"[ \t]+")
_HYPHEN_BREAK_RE = re.compile(r"([A-Za-z])-\n([a-z])")
_BLANK_LINES_RE = re.compile(r"\n{3,}")
_BULLET_NORMALIZE_RE = re.compile(r"^\s*[•◦▪‣●]\s*", re.MULTILINE)
_BULLET_LINE_RE = re.compile(r"^\s*(?:[-*•◦▪])\s+", re.MULTILINE)

_HEADING_PATTERNS: list[tuple[ResumeSectionType, re.Pattern[str]]] = [
    (
        ResumeSectionType.SUMMARY,
        re.compile(r"^(?:professional\s+|executive\s+|career\s+)?(?:summary|profile|objective|about(?:\s+me)?)$", re.IGNORECASE),
    ),
    (
        ResumeSectionType.EXPERIENCE,
        re.compile(r"^(?:work\s+|professional\s+|relevant\s+|industry\s+)?(?:experience|employment(?:\s+history)?|career\s+history)$", re.IGNORECASE),
    ),
    (
        ResumeSectionType.EDUCATION,
        re.compile(r"^(?:education(?:al\s+background)?|academic\s+background|academics)$", re.IGNORECASE),
    ),
    (
        ResumeSectionType.SKILLS,
        re.compile(r"^(?:technical\s+|core\s+|key\s+)?(?:skills|competencies|technologies|tech\s+stack)(?:\s*(?:&|and)\s*tools)?$", re.IGNORECASE),
    ),
    (
        ResumeSectionType.PROJECTS,
        re.compile(r"^(?:selected\s+|key\s+|personal\s+|academic\s+|open[- ]source\s+)?projects$", re.IGNORECASE),
    ),
    (
        ResumeSectionType.CERTIFICATIONS,
        re.compile(r"^(?:certifications?(?:\s*(?:&|and)\s*licenses?)?|licenses?(?:\s*(?:&|and)\s*certifications?)?|credentials)$", re.IGNORECASE),
    ),
    (
        ResumeSectionType.PUBLICATIONS,
        re.compile(r"^(?:publications?|research(?:\s+papers?)?|papers)$", re.IGNORECASE),
    ),
]


class ResumeTextPreprocessor:
    """Executes cleaning, segmentation, linguistics, temporal & section extraction."""

    def __init__(
        self,
        *,
        linguistic_processor: LinguisticProcessor | None = None,
        section_classifier: SectionClassifier | None = None,
        reference_date: datetime | None = None,
    ) -> None:
        self._linguistics = linguistic_processor or DeterministicLinguisticProcessor()
        self._section_classifier = section_classifier
        self._reference_date = reference_date

    def normalize(self, raw_text: str) -> str:
        text = unicodedata.normalize("NFKC", raw_text)
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = _HYPHEN_BREAK_RE.sub(r"\1\2", text)
        text = _BULLET_NORMALIZE_RE.sub("- ", text)
        text = "\n".join(_WHITESPACE_RE.sub(" ", line).strip() for line in text.split("\n"))
        return _BLANK_LINES_RE.sub("\n\n", text).strip()

    def _classify_heading(
        self,
        line: str,
        *,
        is_layout_heading: bool = False,
    ) -> tuple[ResumeSectionType, float, str] | None:
        candidate = line.strip().strip(":").strip()
        if not candidate or len(candidate) > 65 or len(candidate.split()) > 6:
            return None
        if candidate.startswith(("-", "*")):
            return None

        for section_type, pattern in _HEADING_PATTERNS:
            if pattern.match(candidate):
                return section_type, 0.96, "heuristic"

        # Consult optional zero-shot HF classifier only on layout-detected headings.
        if is_layout_heading and self._section_classifier is not None:
            section_type, score = self._section_classifier.classify_heading(candidate)
            if section_type != ResumeSectionType.OTHER and score >= 0.5:
                return section_type, score, "zero_shot_classifier"

        return None

    def segment_sections(
        self,
        cleaned_text: str,
        *,
        layout_blocks: list[LayoutBlock] | None = None,
    ) -> list[SegmentedSection]:
        heading_texts = {
            self.normalize(b.text).strip(":").strip().lower()
            for b in (layout_blocks or [])
            if b.is_heading
        }

        sections: list[SegmentedSection] = []
        current_type = ResumeSectionType.OTHER
        current_heading: str | None = None
        current_conf = 0.8
        current_src = "heuristic"
        current_lines: list[str] = []

        def _flush() -> None:
            body = "\n".join(current_lines).strip()
            if body:
                sections.append(
                    SegmentedSection(
                        section_type=current_type,
                        heading=current_heading,
                        content=body,
                        display_order=len(sections),
                        confidence=current_conf,
                        classifier_source=current_src,
                    )
                )

        for raw_line in cleaned_text.splitlines():
            stripped = raw_line.strip()
            is_layout_heading = stripped.strip(":").strip().lower() in heading_texts
            matched = self._classify_heading(stripped, is_layout_heading=is_layout_heading)
            if matched is not None:
                _flush()
                current_type, current_conf, current_src = matched
                current_heading = stripped.strip(":")
                current_lines = []
            else:
                current_lines.append(raw_line)

        _flush()
        return sections

    def process(
        self,
        raw_text: str,
        *,
        layout_blocks: list[LayoutBlock] | None = None,
    ) -> ProcessedResumeText:
        cleaned = self.normalize(raw_text)
        sections = self.segment_sections(cleaned, layout_blocks=layout_blocks)
        tokens = self._linguistics.tokenize(cleaned)
        sentences = self._linguistics.extract_sentences(cleaned)
        bullets = _BULLET_LINE_RE.findall(cleaned)
        contact = extract_contact_info(cleaned)

        summary_parts = [s.content for s in sections if s.section_type == ResumeSectionType.SUMMARY]
        edu_parts = [s.content for s in sections if s.section_type == ResumeSectionType.EDUCATION]
        exp_parts = [s.content for s in sections if s.section_type == ResumeSectionType.EXPERIENCE]
        proj_parts = [s.content for s in sections if s.section_type == ResumeSectionType.PROJECTS]
        cert_parts = [s.content for s in sections if s.section_type == ResumeSectionType.CERTIFICATIONS]

        education = [
            item
            for block in edu_parts
            for item in extract_education(block, reference_date=self._reference_date)
        ]
        experience = [
            item
            for block in exp_parts
            for item in extract_experience(block, reference_date=self._reference_date)
        ]
        projects = [
            item
            for block in proj_parts
            for item in extract_projects(block, reference_date=self._reference_date)
        ]
        certifications = [
            item
            for block in cert_parts
            for item in extract_certifications(block, reference_date=self._reference_date)
        ]

        exp_dates = [e.date_range for e in experience if e.date_range is not None]
        all_dates = extract_date_ranges(cleaned, reference_date=self._reference_date)
        total_exp_months = compute_merged_duration_months(
            exp_dates,
            reference_date=self._reference_date,
        )

        return ProcessedResumeText(
            cleaned_text=cleaned,
            sections=sections,
            tokens=tokens,
            sentences=sentences,
            word_count=len(cleaned.split()) if cleaned else 0,
            bullet_count=len(bullets),
            contact=contact,
            date_ranges=all_dates,
            total_experience_months=total_exp_months,
            education=education,
            experience=experience,
            projects=projects,
            certifications=certifications,
            summary="\n".join(summary_parts).strip() or None,
        )
