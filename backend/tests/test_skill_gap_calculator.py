"""Unit tests for deterministic weighted skill gap calculation."""

from __future__ import annotations

from app.core.constants import SkillImportance
from app.modules.skill_gap.calculator import SkillGapCalculator
from app.modules.skill_gap.schemas import TargetSkillRequirement, UserSkillInput


def test_skill_gap_calculator_weighted_scores() -> None:
    calculator = SkillGapCalculator()
    result = calculator.compute(
        user_skills=[
            UserSkillInput(skill_slug="python", skill_name="Python", proficiency=0.9),
            UserSkillInput(skill_slug="sql", skill_name="SQL", proficiency=0.4),
        ],
        requirements=[
            TargetSkillRequirement(
                skill_slug="python",
                skill_name="Python",
                importance=SkillImportance.REQUIRED,
                weight=2.0,
                target_proficiency=0.8,
            ),
            TargetSkillRequirement(
                skill_slug="sql",
                skill_name="SQL",
                importance=SkillImportance.REQUIRED,
                weight=1.0,
                target_proficiency=0.8,
            ),
            TargetSkillRequirement(
                skill_slug="kubernetes",
                skill_name="Kubernetes",
                importance=SkillImportance.PREFERRED,
                weight=1.0,
                target_proficiency=0.6,
            ),
        ],
    )

    assert len(result.matched_skills) == 1
    assert result.matched_skills[0].skill_slug == "python"
    assert len(result.weak_skills) == 1
    assert result.weak_skills[0].skill_slug == "sql"
    assert result.weak_skills[0].gap == 0.4
    assert len(result.missing_skills) == 1
    assert result.missing_skills[0].skill_slug == "kubernetes"
    # Achieved: 2.0 * 1.0 + 1.0 * 0.5 + 1.0 * 0.0 = 2.5 / 4.0 = 62.5%
    assert result.readiness_score == 62.5
    assert result.gap_summary == {"matched": 1, "weak": 1, "missing": 1, "total_required": 3}


def test_skill_gap_calculator_empty_requirements() -> None:
    calculator = SkillGapCalculator()
    result = calculator.compute(user_skills=[], requirements=[])
    assert result.readiness_score == 0.0
    assert result.gap_summary["total_required"] == 0
