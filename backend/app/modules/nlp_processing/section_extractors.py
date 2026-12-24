"""Structured extractors for contact info, education, experience, projects, and certifications."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime

from app.modules.nlp_processing.schemas import (
    ExtractedCertification,
    ExtractedContactInfo,
    ExtractedEducation,
    ExtractedExperience,
    ExtractedProject,
)
from app.modules.nlp_processing.temporal import extract_date_ranges

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{3}\)?[\s.\-]?)\d{3}[\s.\-]?\d{4}\b")
_LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?", re.IGNORECASE)
_GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9\-_]+/?", re.IGNORECASE)
_URL_RE = re.compile(r"https?://[^\s,)]+", re.IGNORECASE)

_DEGREE_RE = re.compile(
    r"\b(Ph\.?D\.?|Doctor(?:ate)?|Master(?:'s)?|M\.?S\.?|M\.?Sc\.?|M\.?Tech\.?|M\.?E\.?|MBA|"
    r"Bachelor(?:'s)?|B\.?S\.?|B\.?Sc\.?|B\.?Tech\.?|B\.?E\.?|B\.?A\.?|Associate(?:'s)?|Diploma)\b"
    r"(?:\s+(?:of|in)\s+([^,\n|()–—]+))?",
    re.IGNORECASE,
)
_INSTITUTION_HINT_RE = re.compile(
    r"\b(University|Institute|College|School|Academy|Polytechnic|ETH|MIT|Stanford|Harvard)\b",
    re.IGNORECASE,
)
_GPA_RE = re.compile(r"\b(?:GPA|CGPA)[:\s]*([0-4]\.\d{1,2}(?:\s*/\s*(?:4|5|10)(?:\.0)?)?)", re.IGNORECASE)
_BULLET_RE = re.compile(r"^\s*[-*•◦▪‣]\s*")
_ORG_SEP_RE = re.compile(r"\s+(?:at|@|\||[-–—])\s+", re.IGNORECASE)
_TECH_LINE_RE = re.compile(r"(?:technologies|tech stack|tools|stack|built with)[:\s]+(.+)", re.IGNORECASE)
_ISSUER_HINT_RE = re.compile(r"\b(?:by|from|issued by|\||[-–—])\s+(.+)", re.IGNORECASE)


def extract_contact_info(text: str) -> ExtractedContactInfo:
    email_match = _EMAIL_RE.search(text)
    phone_match = _PHONE_RE.search(text)
    linkedin_match = _LINKEDIN_RE.search(text)
    github_match = _GITHUB_RE.search(text)
    return ExtractedContactInfo(
        email=email_match.group(0) if email_match else None,
        phone=phone_match.group(0).strip() if phone_match else None,
        linkedin_url=linkedin_match.group(0) if linkedin_match else None,
        github_url=github_match.group(0) if github_match else None,
    )


def _split_entries(
    content: str,
    *,
    is_new_entry: Callable[[str, list[str]], bool] | None = None,
) -> list[str]:
    """Split a section into logical entry blocks separated by blank lines or entry boundaries."""
    blocks = [b.strip() for b in re.split(r"\n\s*\n", content.strip()) if b.strip()]
    raw_chunks = blocks if len(blocks) > 1 else [content.strip()]

    entries: list[str] = []
    for chunk in raw_chunks:
        current: list[str] = []
        for line in chunk.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            is_bullet = bool(_BULLET_RE.match(stripped))
            bullet_boundary = not is_bullet and current and any(_BULLET_RE.match(l) for l in current)
            custom_boundary = (
                not is_bullet
                and bool(current)
                and is_new_entry is not None
                and is_new_entry(stripped, current)
            )
            if bullet_boundary or custom_boundary:
                entries.append("\n".join(current))
                current = [stripped]
            else:
                current.append(stripped)
        if current:
            entries.append("\n".join(current))
    return entries


def _is_new_education_entry(line: str, current_lines: list[str]) -> bool:
    """Detect consecutive education records that lack a blank line separator."""
    has_degree = any(_DEGREE_RE.search(prev) for prev in current_lines)
    has_inst = any(_INSTITUTION_HINT_RE.search(prev) for prev in current_lines)
    if has_degree and _DEGREE_RE.search(line):
        return True
    if has_degree and has_inst and _INSTITUTION_HINT_RE.search(line):
        return True
    return False


def _extract_institution_from_line(clean_line: str, dates: list) -> str:
    """Extract clean institution name from pipe-separated or inline education lines."""
    # Prefer pipe-delimited segments when present (e.g. "M.S. in CS | Stanford University | 2017 - 2019")
    candidates = [seg.strip() for seg in clean_line.split("|") if seg.strip()] if "|" in clean_line else [clean_line]

    # Filter out segments that are purely date ranges
    date_texts = {d.raw_text.strip() for d in dates}
    non_date = [seg for seg in candidates if seg not in date_texts]

    for seg in non_date:
        if _INSTITUTION_HINT_RE.search(seg) and not _DEGREE_RE.match(seg):
            cleaned = re.sub(r"\s*\|?\s*(?:19|20)\d{2}.*$", "", seg).strip(" ,|-–—()")
            return cleaned or seg

    # Fallback when degree and institution share the same segment
    for seg in non_date:
        if _INSTITUTION_HINT_RE.search(seg):
            without_dates = seg
            for dt in date_texts:
                without_dates = without_dates.replace(dt, "")
            # Split on common inline separators if degree precedes institution
            parts = [p.strip(" ,|-–—()") for p in re.split(r"\s+[–—-]\s+|,\s+", without_dates) if p.strip()]
            for part in parts:
                if _INSTITUTION_HINT_RE.search(part) and not _DEGREE_RE.match(part):
                    return part
            cleaned = re.sub(r"\s*\|?\s*(?:19|20)\d{2}.*$", "", without_dates).strip(" ,|-–—()")
            return cleaned or seg

    return clean_line


def extract_education(
    content: str,
    *,
    reference_date: datetime | None = None,
) -> list[ExtractedEducation]:
    entries = _split_entries(content, is_new_entry=_is_new_education_entry)
    results: list[ExtractedEducation] = []
    for entry in entries:
        degree_match = _DEGREE_RE.search(entry)
        gpa_match = _GPA_RE.search(entry)
        dates = extract_date_ranges(entry, reference_date=reference_date)
        institution: str | None = None
        for line in entry.splitlines():
            clean = _BULLET_RE.sub("", line).strip()
            if _INSTITUTION_HINT_RE.search(clean):
                institution = _extract_institution_from_line(clean, dates)
                break

        confidence = 0.35
        if degree_match:
            confidence += 0.3
        if institution:
            confidence += 0.25
        if dates:
            confidence += 0.1

        if degree_match or institution:
            results.append(
                ExtractedEducation(
                    degree=degree_match.group(1).strip() if degree_match else None,
                    field_of_study=(
                        degree_match.group(2).strip(" ,|-–—")
                        if degree_match and degree_match.group(2)
                        else None
                    ),
                    institution=institution,
                    gpa=gpa_match.group(1).strip() if gpa_match else None,
                    date_range=dates[0] if dates else None,
                    evidence=entry,
                    confidence=round(min(confidence, 0.99), 2),
                )
            )
    return results


def extract_experience(
    content: str,
    *,
    reference_date: datetime | None = None,
) -> list[ExtractedExperience]:
    entries = _split_entries(content)
    results: list[ExtractedExperience] = []
    for entry in entries:
        lines = [ln.strip() for ln in entry.splitlines() if ln.strip()]
        if not lines:
            continue
        header_lines: list[str] = []
        highlights: list[str] = []
        for line in lines:
            if _BULLET_RE.match(line):
                highlights.append(_BULLET_RE.sub("", line).strip())
            elif not highlights:
                header_lines.append(line)
            else:
                highlights.append(line)

        header = " | ".join(header_lines)
        dates = extract_date_ranges(entry, reference_date=reference_date)
        header_no_dates = header
        for d in dates:
            header_no_dates = header_no_dates.replace(d.raw_text, "")
        header_no_dates = re.sub(r"\s*\|\s*\|\s*", " | ", header_no_dates).strip(" ,|-–—")

        parts = [p.strip() for p in _ORG_SEP_RE.split(header_no_dates) if p.strip()]
        job_title = parts[0] if parts else None
        organization = parts[1] if len(parts) >= 2 else None
        location = parts[2] if len(parts) >= 3 else None

        confidence = 0.35
        if job_title:
            confidence += 0.2
        if organization:
            confidence += 0.2
        if dates:
            confidence += 0.15
        if highlights:
            confidence += 0.1

        results.append(
            ExtractedExperience(
                job_title=job_title,
                organization=organization,
                location=location,
                date_range=dates[0] if dates else None,
                highlights=highlights,
                evidence=entry,
                confidence=round(min(confidence, 0.99), 2),
            )
        )
    return results


def extract_projects(
    content: str,
    *,
    reference_date: datetime | None = None,
) -> list[ExtractedProject]:
    entries = _split_entries(content)
    results: list[ExtractedProject] = []
    for entry in entries:
        lines = [ln.strip() for ln in entry.splitlines() if ln.strip()]
        if not lines:
            continue
        first_line = _BULLET_RE.sub("", lines[0]).strip()
        # Separate inline tech stack after "|" if present.
        name_part = first_line.split("|")[0].split(":")[0].strip(" -–—")
        if not name_part:
            continue
        dates = extract_date_ranges(entry, reference_date=reference_date)
        url_match = _URL_RE.search(entry)
        tech_items: list[str] = []
        tech_match = _TECH_LINE_RE.search(entry)
        if tech_match:
            tech_items = [t.strip(" .") for t in re.split(r"[,;/|]", tech_match.group(1)) if t.strip(" .")]
        elif "|" in first_line:
            possible_tech = first_line.split("|", 1)[1]
            if not extract_date_ranges(possible_tech, reference_date=reference_date):
                tech_items = [t.strip() for t in re.split(r"[,;/]", possible_tech) if t.strip()]

        body_lines = [_BULLET_RE.sub("", ln).strip() for ln in lines[1:]]
        description = " ".join(body_lines).strip() or first_line
        confidence = 0.55 + (0.15 if len(body_lines) > 0 else 0.0) + (0.15 if tech_items else 0.0) + (0.1 if url_match else 0.0)
        results.append(
            ExtractedProject(
                name=name_part,
                description=description,
                technologies=tech_items,
                url=url_match.group(0) if url_match else None,
                date_range=dates[0] if dates else None,
                evidence=entry,
                confidence=round(min(confidence, 0.99), 2),
            )
        )
    return results


def extract_certifications(
    content: str,
    *,
    reference_date: datetime | None = None,
) -> list[ExtractedCertification]:
    results: list[ExtractedCertification] = []
    for raw_line in content.splitlines():
        line = _BULLET_RE.sub("", raw_line).strip()
        if not line:
            continue
        dates = extract_date_ranges(line, reference_date=reference_date)
        cleaned = line
        for d in dates:
            cleaned = cleaned.replace(d.raw_text, "")
        cleaned = re.sub(r"\(\s*\)", "", cleaned).strip(" ,|-–—")

        name = cleaned
        issuer: str | None = None
        issuer_match = _ISSUER_HINT_RE.search(cleaned)
        if issuer_match and issuer_match.start() > 3:
            name = cleaned[: issuer_match.start()].strip(" ,|-–—")
            issuer = issuer_match.group(1).strip(" ,|-–—")

        if name:
            confidence = 0.65 + (0.2 if issuer else 0.0) + (0.1 if dates else 0.0)
            results.append(
                ExtractedCertification(
                    name=name,
                    issuer=issuer,
                    date_range=dates[0] if dates else None,
                    evidence=raw_line.strip(),
                    confidence=round(min(confidence, 0.99), 2),
                )
            )
    return results
