"""Date range extraction and overlapping-interval duration calculation."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from app.modules.nlp_processing.schemas import ExtractedDateRange

_MONTH_MAP: dict[str, int] = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

_MONTH_PATTERN = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
_MONTH_YEAR_RANGE_RE = re.compile(
    rf"\b(?P<s_month>{_MONTH_PATTERN})\.?\s+(?P<s_year>(?:19|20)\d{{2}})\s*(?:[-–—]|to)\s*"
    rf"(?:(?P<current>present|current|now|ongoing)|(?P<e_month>{_MONTH_PATTERN})\.?\s+(?P<e_year>(?:19|20)\d{{2}}))\b",
    re.IGNORECASE,
)
_NUMERIC_MONTH_YEAR_RANGE_RE = re.compile(
    r"\b(?P<s_month>0?[1-9]|1[0-2])/(?P<s_year>(?:19|20)\d{2})\s*(?:[-–—]|to)\s*"
    r"(?:(?P<current>present|current|now|ongoing)|(?P<e_month>0?[1-9]|1[0-2])/(?P<e_year>(?:19|20)\d{2}))\b",
    re.IGNORECASE,
)
_YEAR_RANGE_RE = re.compile(
    r"\b(?P<s_year>(?:19|20)\d{2})\s*(?:[-–—]|to)\s*"
    r"(?:(?P<current>present|current|now|ongoing)|(?P<e_year>(?:19|20)\d{2}))\b",
    re.IGNORECASE,
)
_SINGLE_MONTH_YEAR_RE = re.compile(
    rf"\b(?P<month>{_MONTH_PATTERN})\.?\s+(?P<year>(?:19|20)\d{{2}})\b",
    re.IGNORECASE,
)


def _month_index(year: int, month: int) -> int:
    return year * 12 + (month - 1)


def _parse_month(raw: str | None) -> int:
    if not raw:
        return 1
    if raw.isdigit():
        return max(1, min(12, int(raw)))
    return _MONTH_MAP.get(raw.lower().rstrip("."), 1)


def _build_range(
    *,
    raw_text: str,
    s_year: int,
    s_month: int,
    e_year: int | None,
    e_month: int | None,
    is_current: bool,
    reference_date: datetime,
) -> ExtractedDateRange | None:
    if is_current:
        end_y, end_m = reference_date.year, reference_date.month
    elif e_year is not None:
        end_y, end_m = e_year, e_month or 12
    else:
        return ExtractedDateRange(
            raw_text=raw_text,
            start_year=s_year,
            start_month=s_month,
            duration_months=0,
        )

    if _month_index(end_y, end_m) < _month_index(s_year, s_month):
        return None
    duration = _month_index(end_y, end_m) - _month_index(s_year, s_month) + 1
    return ExtractedDateRange(
        raw_text=raw_text,
        start_year=s_year,
        start_month=s_month,
        end_year=None if is_current else end_y,
        end_month=None if is_current else end_m,
        is_current=is_current,
        duration_months=duration,
    )


def extract_date_ranges(
    text: str,
    *,
    reference_date: datetime | None = None,
) -> list[ExtractedDateRange]:
    """Extract normalized date ranges and durations from resume text."""
    ref = reference_date or datetime.now(UTC)
    results: list[ExtractedDateRange] = []
    occupied: list[tuple[int, int]] = []

    def _overlaps(span: tuple[int, int]) -> bool:
        return any(span[0] < b and span[1] > a for a, b in occupied)

    for match in _MONTH_YEAR_RANGE_RE.finditer(text):
        span = match.span()
        is_curr = bool(match.group("current"))
        item = _build_range(
            raw_text=match.group(0),
            s_year=int(match.group("s_year")),
            s_month=_parse_month(match.group("s_month")),
            e_year=int(match.group("e_year")) if match.group("e_year") else None,
            e_month=_parse_month(match.group("e_month")) if match.group("e_month") else None,
            is_current=is_curr,
            reference_date=ref,
        )
        if item:
            results.append(item)
            occupied.append(span)

    for match in _NUMERIC_MONTH_YEAR_RANGE_RE.finditer(text):
        span = match.span()
        if _overlaps(span):
            continue
        is_curr = bool(match.group("current"))
        item = _build_range(
            raw_text=match.group(0),
            s_year=int(match.group("s_year")),
            s_month=_parse_month(match.group("s_month")),
            e_year=int(match.group("e_year")) if match.group("e_year") else None,
            e_month=_parse_month(match.group("e_month")) if match.group("e_month") else None,
            is_current=is_curr,
            reference_date=ref,
        )
        if item:
            results.append(item)
            occupied.append(span)

    for match in _YEAR_RANGE_RE.finditer(text):
        span = match.span()
        if _overlaps(span):
            continue
        is_curr = bool(match.group("current"))
        item = _build_range(
            raw_text=match.group(0),
            s_year=int(match.group("s_year")),
            s_month=1,
            e_year=int(match.group("e_year")) if match.group("e_year") else None,
            e_month=12 if not is_curr else None,
            is_current=is_curr,
            reference_date=ref,
        )
        if item:
            results.append(item)
            occupied.append(span)

    # Also capture standalone completion/graduation dates like "May 2024" if no range hit it.
    if not results:
        for match in _SINGLE_MONTH_YEAR_RE.finditer(text):
            span = match.span()
            if _overlaps(span):
                continue
            item = _build_range(
                raw_text=match.group(0),
                s_year=int(match.group("year")),
                s_month=_parse_month(match.group("month")),
                e_year=None,
                e_month=None,
                is_current=False,
                reference_date=ref,
            )
            if item:
                results.append(item)
                occupied.append(span)

    return results


def compute_merged_duration_months(
    ranges: list[ExtractedDateRange],
    *,
    reference_date: datetime | None = None,
) -> int:
    """Merge overlapping intervals so concurrent jobs aren't double-counted."""
    ref = reference_date or datetime.now(UTC)
    intervals: list[tuple[int, int]] = []
    for rng in ranges:
        if rng.duration_months <= 0:
            continue
        start = _month_index(rng.start_year, rng.start_month)
        if rng.is_current:
            end = _month_index(ref.year, ref.month)
        elif rng.end_year is not None:
            end = _month_index(rng.end_year, rng.end_month or 12)
        else:
            continue
        if end >= start:
            intervals.append((start, end))

    if not intervals:
        return 0
    intervals.sort()
    merged: list[tuple[int, int]] = [intervals[0]]
    for start, end in intervals[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end + 1:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return sum(end - start + 1 for start, end in merged)
