"""13 deterministic and NLP-based resume audit analyzers producing actionable findings."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from app.core.constants import AuditIssueCategory, IssueSeverity, ResumeSectionType
from app.modules.nlp_processing.schemas import ProcessedResumeText
from app.modules.resume_evaluation.schemas import AuditIssue

_COMMON_TYPOS: dict[str, str] = {
    "recieve": "receive",
    "managment": "management",
    "experiance": "experience",
    "seperate": "separate",
    "langauge": "language",
    "responsable": "responsible",
    "developement": "development",
    "enviroment": "environment",
    "perfomance": "performance",
    "databse": "database",
    "algorithim": "algorithm",
    "architecure": "architecture",
    "teh": "the",
    "untill": "until",
    "occured": "occurred",
}

_REPEATED_WORD_RE = re.compile(r"\b([A-Za-z]+)\s+\1\b", re.IGNORECASE)
_FIRST_PERSON_RE = re.compile(r"\b(?:I|my|me|myself)\b")
_WEAK_VERB_PHRASES: dict[str, str] = {
    "responsible for": "Led / Owned",
    "worked on": "Engineered / Built",
    "helped with": "Collaborated to deliver / Implemented",
    "assisted in": "Supported delivery of / Contributed to",
    "tasked with": "Executed / Delivered",
    "participated in": "Contributed to / Co-designed",
    "dealt with": "Resolved / Managed",
    "handled": "Orchestrated / Streamlined",
}
_VAGUE_WORDS_RE = re.compile(
    r"\b(?:various|many|several|some|things|stuff|etc\.?|a lot of|helped)\b",
    re.IGNORECASE,
)
_METRIC_RE = re.compile(
    r"(?:\d+(?:\.\d+)?\s*%|\$\s*\d[\d,]*(?:[KMBkmb])?|\b\d+(?:\.\d+)?\s*(?:x|ms|s|hrs?|hours?|days?|users?|requests?|req/s|rps|clients?|engineers?|team members?)\b|\b\d{2,}[+]?\b)",
    re.IGNORECASE,
)
_IRRELEVANT_PATTERNS: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(r"\b(?:marital status|married|single|unmarried|date of birth|dob|age\s*:\s*\d+|nationality|religion)\b", re.IGNORECASE),
        "Personal demographic details (age, marital status, nationality, or religion)",
        "Modern hiring standards and anti-bias guidelines discourage personal demographic details because they do not demonstrate job capability and consume valuable space.",
    ),
    (
        re.compile(r"\breferences?\s+available\s+upon\s+request\b", re.IGNORECASE),
        "References boilerplate",
        "'References available upon request' is assumed by recruiters and takes up space that is better used for a measurable achievement or technical project.",
    ),
    (
        re.compile(r"\b\d{1,5}\s+[A-Za-z0-9\s]+(?:Street|St\.|Avenue|Ave\.|Road|Rd\.|Boulevard|Blvd\.|Lane|Ln\.)\b", re.IGNORECASE),
        "Full street address",
        "Including a full street address exposes sensitive personal location data unnecessarily; city and state/country are sufficient.",
    ),
]
_GENERIC_SUMMARY_RE = re.compile(
    r"\b(?:hardworking|self-motivated|team player|seeking a challenging|fast learner|detail-oriented)\b",
    re.IGNORECASE,
)
_HIGH_SCHOOL_RE = re.compile(r"\b(?:high school|secondary school|ssc|hsc|12th grade|10th grade)\b", re.IGNORECASE)


def _jaccard(a: str, b: str) -> float:
    sa = set(re.findall(r"[a-z0-9]+", a.lower()))
    sb = set(re.findall(r"[a-z0-9]+", b.lower()))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def run_all_deterministic_audit_modules(
    *,
    raw_text: str,
    nlp: ProcessedResumeText,
    extracted_skills: list[dict[str, Any]],
    target_role_hint: str | None = None,
) -> list[AuditIssue]:
    """Execute all 13 deterministic/NLP audit modules over raw text and structured profile."""
    issues: list[AuditIssue] = []
    section_map = {s.section_type: s for s in nlp.sections}

    # 1. Grammar and spelling analysis
    for typo, correction in _COMMON_TYPOS.items():
        match = re.search(rf"\b{re.escape(typo)}\b", raw_text, re.IGNORECASE)
        if match:
            sent = _sentence_for_offset(raw_text, match.start())
            issues.append(
                AuditIssue(
                    section_name="Document-wide",
                    original_text=sent,
                    issue_category=AuditIssueCategory.GRAMMAR_AND_SPELLING,
                    severity=IssueSeverity.WARNING,
                    explanation=f"Detected likely spelling error '{match.group(0)}' (expected '{correction}'). Spelling mistakes reduce perceived attention to detail.",
                    recommended_improvement=f"Replace '{match.group(0)}' with '{correction}'.",
                    suggested_rewrite=re.sub(rf"\b{re.escape(typo)}\b", correction, sent, flags=re.IGNORECASE),
                    confidence_score=0.95,
                    source_module="grammar_spelling_analyzer",
                )
            )
    for rep in _REPEATED_WORD_RE.finditer(raw_text):
        sent = _sentence_for_offset(raw_text, rep.start())
        issues.append(
            AuditIssue(
                section_name="Document-wide",
                original_text=sent,
                issue_category=AuditIssueCategory.GRAMMAR_AND_SPELLING,
                severity=IssueSeverity.WARNING,
                explanation=f"Repeated consecutive word '{rep.group(0)}' found in resume text.",
                recommended_improvement="Remove the duplicated word so the sentence reads cleanly.",
                suggested_rewrite=_REPEATED_WORD_RE.sub(r"\1", sent),
                confidence_score=0.94,
                source_module="grammar_spelling_analyzer",
            )
        )

    # 2. Resume formatting evaluation
    if nlp.word_count < 140:
        issues.append(
            AuditIssue(
                section_name="Formatting",
                original_text=f"Total word count: {nlp.word_count}",
                issue_category=AuditIssueCategory.FORMATTING,
                severity=IssueSeverity.WARNING,
                explanation=f"Your resume contains only {nlp.word_count} words, which is too sparse to convey technical depth, project scope, and measurable impact.",
                recommended_improvement="Expand your experience and project sections with 3–4 concise, metric-backed bullets per role.",
                suggested_rewrite="Add 3–4 structured bullet points per role detailing architecture, tools used, and quantified outcomes.",
                confidence_score=0.88,
                source_module="formatting_analyzer",
            )
        )
    elif nlp.word_count > 1200:
        issues.append(
            AuditIssue(
                section_name="Formatting",
                original_text=f"Total word count: {nlp.word_count}",
                issue_category=AuditIssueCategory.FORMATTING,
                severity=IssueSeverity.WARNING,
                explanation=f"Your resume is {nlp.word_count} words long, which risks exceeding a concise 1–2 page recruiter scan budget.",
                recommended_improvement="Trim older or redundant bullets and keep only high-impact achievements relevant to your target role.",
                suggested_rewrite="Condense descriptions to 1–2 lines per bullet and target 450–850 words total.",
                confidence_score=0.86,
                source_module="formatting_analyzer",
            )
        )
    for sec in nlp.sections:
        for para in sec.content.split("\n\n"):
            if len(para.split()) > 75 and not para.lstrip().startswith(("-", "*")):
                issues.append(
                    AuditIssue(
                        section_name=sec.heading or sec.section_type.value.title(),
                        original_text=para[:260],
                        issue_category=AuditIssueCategory.FORMATTING,
                        severity=IssueSeverity.WARNING,
                        explanation="This block is a dense wall of text (>75 words without bullet points), making it hard for reviewers to scan key achievements.",
                        recommended_improvement="Break dense prose into 3–4 scannable bullet points starting with strong action verbs.",
                        suggested_rewrite="- " + "\n- ".join(s.strip() for s in para.split(".")[:3] if s.strip()),
                        confidence_score=0.85,
                        source_module="formatting_analyzer",
                    )
                )
                break

    # 3. Section completeness evaluation
    required_sections = [
        (ResumeSectionType.SUMMARY, "Professional Summary"),
        (ResumeSectionType.EXPERIENCE, "Work Experience"),
        (ResumeSectionType.EDUCATION, "Education"),
        (ResumeSectionType.SKILLS, "Skills"),
    ]
    for sec_type, label in required_sections:
        if sec_type not in section_map:
            issues.append(
                AuditIssue(
                    section_name=label,
                    original_text="[Missing Section]",
                    issue_category=AuditIssueCategory.SECTION_COMPLETENESS,
                    severity=IssueSeverity.CRITICAL if sec_type != ResumeSectionType.SUMMARY else IssueSeverity.WARNING,
                    explanation=f"No dedicated '{label}' section was detected. Standard resume parsers and hiring managers expect this section to locate qualifications quickly.",
                    recommended_improvement=f"Add a clearly labeled '{label}' section with structured entries.",
                    suggested_rewrite=f"{label}\n- Add structured {label.lower()} details tailored to your target role.",
                    confidence_score=0.9,
                    source_module="section_completeness_analyzer",
                )
            )

    # 4. Professional summary evaluation
    if nlp.summary:
        if _GENERIC_SUMMARY_RE.search(nlp.summary) or _FIRST_PERSON_RE.search(nlp.summary):
            issues.append(
                AuditIssue(
                    section_name="Professional Summary",
                    original_text=nlp.summary[:300],
                    issue_category=AuditIssueCategory.PROFESSIONAL_SUMMARY,
                    severity=IssueSeverity.WARNING,
                    explanation="Your summary relies on generic clichés or first-person pronouns ('I'/'my') rather than specific domain expertise, years of experience, and core technical strengths.",
                    recommended_improvement="Replace generic phrasing with a crisp 2–3 line pitch stating your role, years of experience, top technologies, and measurable domain impact.",
                    suggested_rewrite="Senior Software Engineer with 5+ years of experience architecting Python/FastAPI microservices, PostgreSQL data pipelines, and production ML systems.",
                    confidence_score=0.84,
                    source_module="summary_analyzer",
                )
            )

    # 5. Experience description evaluation & 12. Weak verbs + 13. Achievement/impact
    exp_bullets: list[tuple[str, str]] = []
    for exp in nlp.experience:
        if not exp.highlights:
            issues.append(
                AuditIssue(
                    section_name="Work Experience",
                    original_text=exp.evidence[:260],
                    issue_category=AuditIssueCategory.EXPERIENCE_DESCRIPTION,
                    severity=IssueSeverity.CRITICAL,
                    explanation=f"The role '{exp.job_title or 'Experience entry'}' lists a title/company without bullet-point accomplishments, leaving recruiters unable to assess what you built or delivered.",
                    recommended_improvement="Add 3–4 bullet points describing your technical ownership, architecture decisions, and measurable results.",
                    suggested_rewrite=f"{exp.job_title or 'Engineer'} | {exp.organization or 'Company'}\n- Designed and delivered [system/feature], improving [metric] by [X]%.",
                    confidence_score=0.9,
                    source_module="experience_analyzer",
                )
            )
        for bullet in exp.highlights:
            exp_bullets.append(("Work Experience", bullet))

    # 6. Project description evaluation
    for proj in nlp.projects:
        has_outcome = bool(_METRIC_RE.search(proj.description)) or any(
            kw in proj.description.lower()
            for kw in ("improved", "reduced", "achieved", "accuracy", "latency", "automated", "deployed", "serving")
        )
        if not has_outcome:
            issues.append(
                AuditIssue(
                    section_name="Projects",
                    original_text=proj.evidence[:300],
                    issue_category=AuditIssueCategory.PROJECT_DESCRIPTION,
                    severity=IssueSeverity.WARNING,
                    explanation=f"Your project description for '{proj.name}' mentions technologies or setup but does not clearly communicate your specific contribution or measurable outcome.",
                    recommended_improvement="Explain what problem you solved, your architectural contribution, and a concrete result (e.g., latency reduction, accuracy, or user adoption).",
                    suggested_rewrite=f"{proj.name}: Engineered [core component] using {', '.join(proj.technologies[:3]) or 'the target stack'}, achieving [specific outcome or metric].",
                    confidence_score=0.87,
                    source_module="project_analyzer",
                )
            )
        exp_bullets.append(("Projects", proj.description))

    # 7. Skills relevance analysis
    body_text_without_skills = "\n".join(
        s.content for s in nlp.sections if s.section_type != ResumeSectionType.SKILLS
    ).lower()
    unsubstantiated = [
        sk["skill_name"]
        for sk in extracted_skills
        if sk.get("skill_name", "").lower() not in body_text_without_skills
        and sk.get("category") != "soft_skill"
    ]
    if len(unsubstantiated) >= 3:
        sample = ", ".join(unsubstantiated[:5])
        issues.append(
            AuditIssue(
                section_name="Skills",
                original_text=f"Skills without experience/project evidence: {sample}",
                issue_category=AuditIssueCategory.SKILLS_RELEVANCE,
                severity=IssueSeverity.INFO,
                explanation=f"Several listed skills ({sample}) appear in your Skills section without supporting evidence in your Work Experience or Projects, which weakens credibility during technical screening.",
                recommended_improvement="Either reference where you applied these skills in your experience/project bullets or remove skills you cannot defend in an interview.",
                suggested_rewrite=f"Demonstrate {sample} directly inside relevant Experience or Project bullet points.",
                confidence_score=0.81,
                source_module="skills_relevance_analyzer",
            )
        )

    # 8. Education section evaluation
    if nlp.education:
        has_university = any(
            edu.degree and not _HIGH_SCHOOL_RE.search(edu.evidence) for edu in nlp.education
        )
        for edu in nlp.education:
            if has_university and _HIGH_SCHOOL_RE.search(edu.evidence):
                issues.append(
                    AuditIssue(
                        section_name="Education",
                        original_text=edu.evidence[:240],
                        issue_category=AuditIssueCategory.EDUCATION,
                        severity=IssueSeverity.INFO,
                        explanation="High school education is unnecessary once you hold a college or university degree and takes up space better spent on projects or certifications.",
                        recommended_improvement="Remove the high school entry and keep your university degree(s).",
                        suggested_rewrite="[Remove high school entry to keep Education focused on higher-education degrees.]",
                        confidence_score=0.89,
                        source_module="education_analyzer",
                    )
                )
            elif not edu.date_range:
                issues.append(
                    AuditIssue(
                        section_name="Education",
                        original_text=edu.evidence[:240],
                        issue_category=AuditIssueCategory.EDUCATION,
                        severity=IssueSeverity.INFO,
                        explanation="This education entry is missing a graduation date or date range, which makes career timeline verification harder.",
                        recommended_improvement="Add your graduation month/year or expected graduation date.",
                        suggested_rewrite=f"{edu.evidence.strip()} | [Month Year]",
                        confidence_score=0.8,
                        source_module="education_analyzer",
                    )
                )

    # 9. Redundancy and repetition detection
    opening_verbs = [b.split()[0].lower().rstrip(",.:") for _, b in exp_bullets if b.split()]
    for verb, count in Counter(opening_verbs).items():
        if count >= 3 and len(verb) > 2:
            issues.append(
                AuditIssue(
                    section_name="Work Experience",
                    original_text=f"'{verb.title()}' starts {count} separate bullet points.",
                    issue_category=AuditIssueCategory.REDUNDANCY,
                    severity=IssueSeverity.INFO,
                    explanation=f"You start {count} bullets with the same verb ('{verb.title()}'), creating repetitive phrasing that flattens distinct contributions.",
                    recommended_improvement="Vary your opening action verbs to reflect specific ownership (e.g., Architected, Automated, Spearheaded, Optimized, Mentored).",
                    suggested_rewrite=f"Replace repeated '{verb.title()}' openings with varied verbs matched to each task (e.g., 'Architected', 'Automated', 'Optimized').",
                    confidence_score=0.87,
                    source_module="redundancy_analyzer",
                )
            )
    for i in range(len(exp_bullets)):
        for j in range(i + 1, len(exp_bullets)):
            if _jaccard(exp_bullets[i][1], exp_bullets[j][1]) >= 0.72:
                issues.append(
                    AuditIssue(
                        section_name=exp_bullets[j][0],
                        original_text=exp_bullets[j][1][:260],
                        issue_category=AuditIssueCategory.REDUNDANCY,
                        severity=IssueSeverity.WARNING,
                        explanation="This bullet closely duplicates another bullet in your resume, adding length without new signal.",
                        recommended_improvement="Merge the two bullets or rewrite this one to highlight a distinct technical challenge or outcome.",
                        suggested_rewrite=f"Highlight a distinct outcome or metric rather than repeating: {exp_bullets[j][1][:140]}",
                        confidence_score=0.83,
                        source_module="redundancy_analyzer",
                    )
                )
                break

    # 10. Irrelevant or unnecessary information detection
    for pattern, label, reason in _IRRELEVANT_PATTERNS:
        match = pattern.search(raw_text)
        if match:
            sent = _sentence_for_offset(raw_text, match.start())
            issues.append(
                AuditIssue(
                    section_name="Header / Additional Info",
                    original_text=sent[:240],
                    issue_category=AuditIssueCategory.IRRELEVANT_INFO,
                    severity=IssueSeverity.WARNING,
                    explanation=f"{label} detected. {reason}",
                    recommended_improvement=f"Remove {label.lower()} from the resume.",
                    suggested_rewrite="[Remove this personal/boilerplate detail and use the space for relevant skills or achievements.]",
                    confidence_score=0.92,
                    source_module="irrelevant_info_analyzer",
                )
            )

    # 11. Missing important information detection
    if not nlp.contact.email:
        issues.append(
            AuditIssue(
                section_name="Header / Contact",
                original_text="[No email address found]",
                issue_category=AuditIssueCategory.MISSING_INFO,
                severity=IssueSeverity.CRITICAL,
                explanation="No email address was detected in your resume header, preventing recruiters and ATS systems from contacting you.",
                recommended_improvement="Add a professional email address at the top of your resume.",
                suggested_rewrite="your.name@domain.com | City, Country | linkedin.com/in/yourhandle",
                confidence_score=0.96,
                source_module="missing_info_analyzer",
            )
        )
    if target_role_hint and not (nlp.contact.github_url or nlp.contact.linkedin_url):
        issues.append(
            AuditIssue(
                section_name="Header / Contact",
                original_text="[No LinkedIn or GitHub profile URL found]",
                issue_category=AuditIssueCategory.MISSING_INFO,
                severity=IssueSeverity.INFO,
                explanation="Adding a LinkedIn or GitHub URL helps technical hiring managers verify your portfolio, code quality, and professional network.",
                recommended_improvement="Include a clean hyperlink to your LinkedIn and/or GitHub profile in the header.",
                suggested_rewrite="linkedin.com/in/your-handle | github.com/your-handle",
                confidence_score=0.82,
                source_module="missing_info_analyzer",
            )
        )

    # 12. Weak action verbs and vague statements detection
    for sec_name, bullet in exp_bullets:
        low_bullet = bullet.lower()
        for weak, replacement in _WEAK_VERB_PHRASES.items():
            if low_bullet.startswith(weak) or f" {weak} " in low_bullet:
                rewritten = re.sub(rf"\b{re.escape(weak)}\b", replacement.split("/")[0].strip(), bullet, count=1, flags=re.IGNORECASE)
                issues.append(
                    AuditIssue(
                        section_name=sec_name,
                        original_text=bullet[:260],
                        issue_category=AuditIssueCategory.WEAK_VERBS_AND_VAGUENESS,
                        severity=IssueSeverity.WARNING,
                        explanation=f"The phrase '{weak}' sounds passive and obscures your individual ownership and engineering contribution.",
                        recommended_improvement=f"Replace '{weak}' with a strong ownership verb such as '{replacement}'.",
                        suggested_rewrite=rewritten,
                        confidence_score=0.88,
                        source_module="weak_verbs_analyzer",
                    )
                )
                break
        if _VAGUE_WORDS_RE.search(bullet):
            issues.append(
                AuditIssue(
                    section_name=sec_name,
                    original_text=bullet[:260],
                    issue_category=AuditIssueCategory.WEAK_VERBS_AND_VAGUENESS,
                    severity=IssueSeverity.INFO,
                    explanation="Vague quantifiers ('various', 'many', 'several', 'etc.') weaken technical credibility compared to naming specific systems or numbers.",
                    recommended_improvement="Replace vague terms with the exact technologies, count, or scope.",
                    suggested_rewrite=f"{bullet.rstrip('.')} (specify exact tools, scale, or count instead of vague terms).",
                    confidence_score=0.79,
                    source_module="weak_verbs_analyzer",
                )
            )

    # 13. Achievement and measurable impact analysis
    unquantified = [(sec, b) for sec, b in exp_bullets if not _METRIC_RE.search(b)]
    if exp_bullets and len(unquantified) / len(exp_bullets) > 0.5:
        sample_sec, sample_bullet = unquantified[0]
        issues.append(
            AuditIssue(
                section_name=sample_sec,
                original_text=sample_bullet[:260],
                issue_category=AuditIssueCategory.ACHIEVEMENT_AND_IMPACT,
                severity=IssueSeverity.WARNING,
                explanation=f"{len(unquantified)} of {len(exp_bullets)} experience/project bullets lack measurable metrics (percentages, latency, throughput, revenue, or user scale).",
                recommended_improvement="Quantify the impact of your work using concrete before/after metrics, scale, or time saved.",
                suggested_rewrite=f"{sample_bullet.rstrip('.')}, reducing latency by [X]% / serving [N]+ users.",
                confidence_score=0.91,
                source_module="impact_analyzer",
            )
        )

    return issues


def _sentence_for_offset(text: str, offset: int) -> str:
    start = max(0, text.rfind("\n", 0, offset) + 1)
    end = text.find("\n", offset)
    if end == -1:
        end = len(text)
    return text[start:end].strip()[:300]
