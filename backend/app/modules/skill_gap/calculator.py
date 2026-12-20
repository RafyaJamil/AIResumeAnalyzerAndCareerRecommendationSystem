"""Deterministic weighted skill gap calculator (pure domain logic)."""

from __future__ import annotations

from app.core.constants import SkillImportance
from app.modules.skill_gap.schemas import (
    SkillGapComputationResult,
    SkillGapItem,
    TargetSkillRequirement,
    UserSkillInput,
)

_IMPORTANCE_ORDER: dict[SkillImportance, int] = {
    SkillImportance.REQUIRED: 0,
    SkillImportance.PREFERRED: 1,
    SkillImportance.BONUS: 2,
}


class SkillGapCalculator:
    """Computes weighted readiness and categorizes matched, weak, and missing skills."""

    def compute(
        self,
        *,
        user_skills: list[UserSkillInput],
        requirements: list[TargetSkillRequirement],
    ) -> SkillGapComputationResult:
        if not requirements:
            return SkillGapComputationResult(
                readiness_score=0.0,
                matched_skills=[],
                weak_skills=[],
                missing_skills=[],
                gap_summary={"matched": 0, "weak": 0, "missing": 0, "total_required": 0},
            )

        user_map = {s.skill_slug.lower(): s.proficiency for s in user_skills}

        matched: list[SkillGapItem] = []
        weak: list[SkillGapItem] = []
        missing: list[SkillGapItem] = []

        total_weight = 0.0
        achieved_weight = 0.0

        for req in requirements:
            current = user_map.get(req.skill_slug.lower(), 0.0)
            target = max(req.target_proficiency, 1e-6)
            coverage = min(current / target, 1.0)
            gap = round(max(req.target_proficiency - current, 0.0), 4)

            total_weight += req.weight
            achieved_weight += req.weight * coverage

            item = SkillGapItem(
                skill_slug=req.skill_slug,
                skill_name=req.skill_name,
                importance=req.importance,
                weight=req.weight,
                current_proficiency=round(current, 4),
                target_proficiency=round(req.target_proficiency, 4),
                gap=gap,
            )

            if current <= 0.0:
                missing.append(item)
            elif current >= req.target_proficiency:
                matched.append(item)
            else:
                weak.append(item)

        def sort_key(item: SkillGapItem) -> tuple[int, float, str]:
            return (_IMPORTANCE_ORDER[item.importance], -item.weight, item.skill_name)

        matched.sort(key=sort_key)
        weak.sort(key=sort_key)
        missing.sort(key=sort_key)

        readiness = round((achieved_weight / total_weight) * 100.0, 2) if total_weight > 0 else 0.0
        return SkillGapComputationResult(
            readiness_score=readiness,
            matched_skills=matched,
            weak_skills=weak,
            missing_skills=missing,
            gap_summary={
                "matched": len(matched),
                "weak": len(weak),
                "missing": len(missing),
                "total_required": len(requirements),
            },
        )
