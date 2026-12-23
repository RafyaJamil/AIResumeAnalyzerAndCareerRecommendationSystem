"""Security guardrails: prompt-injection defense, ownership checks, and approval gates."""

from __future__ import annotations

import re

from app.core.exceptions import AuthorizationError

_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ignore_instructions",
        re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE),
    ),
    (
        "role_override",
        re.compile(r"(?:^|\n)\s*(?:system|assistant|developer)\s*:\s*", re.IGNORECASE),
    ),
    (
        "special_tokens",
        re.compile(r"<\|(?:im_start|im_end|system|endoftext)\|>", re.IGNORECASE),
    ),
    (
        "tool_execution_directive",
        re.compile(
            r"(?:execute|call|invoke|run)\s+(?:tool|function)\s+[a-z_]+\(",
            re.IGNORECASE,
        ),
    ),
)

CONSEQUENTIAL_TOOLS: frozenset[str] = frozenset(
    {
        "generate_learning_plan",
        "save_user_progress",
    }
)


def detect_prompt_injection(text: str) -> list[str]:
    """Detect suspicious prompt-injection patterns inside untrusted resume text."""
    hits: list[str] = []
    for label, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            hits.append(label)
    return hits


def sanitize_untrusted_resume_text(text: str, *, max_chars: int = 8000) -> str:
    """Neutralize directive patterns and wrap uploaded text as untrusted data."""
    cleaned = text[:max_chars]
    for _, pattern in _INJECTION_PATTERNS:
        cleaned = pattern.sub("[REDACTED_DIRECTIVE]", cleaned)
    return f"<UNTRUSTED_RESUME_DATA>\n{cleaned}\n</UNTRUSTED_RESUME_DATA>"


def require_user_approval(*, tool_name: str, user_approved: bool) -> None:
    """Enforce explicit user approval before consequential state mutations."""
    if tool_name in CONSEQUENTIAL_TOOLS and not user_approved:
        raise AuthorizationError(
            f"Tool '{tool_name}' performs a consequential change and requires explicit user approval.",
            error_code="user_approval_required",
        )
