"""Curated, verified learning resource catalog (never invent course URLs or certifications)."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ResourceType
from app.db.models.learning import LearningResource
from app.db.models.skill import Skill


@dataclass(frozen=True)
class CuratedResourceSpec:
    skill_slug: str
    title: str
    provider: str
    resource_url: str
    resource_type: ResourceType
    difficulty_level: str
    estimated_hours: int


CURATED_LEARNING_RESOURCES: tuple[CuratedResourceSpec, ...] = (
    CuratedResourceSpec(
        skill_slug="python",
        title="The Official Python Tutorial",
        provider="Python Software Foundation",
        resource_url="https://docs.python.org/3/tutorial/",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="beginner",
        estimated_hours=15,
    ),
    CuratedResourceSpec(
        skill_slug="sql",
        title="PostgreSQL Tutorial & SQL Fundamentals",
        provider="PostgreSQL Global Development Group",
        resource_url="https://www.postgresql.org/docs/current/tutorial.html",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="beginner",
        estimated_hours=14,
    ),
    CuratedResourceSpec(
        skill_slug="postgresql",
        title="pgvector: Open-Source Vector Similarity Search for Postgres",
        provider="pgvector",
        resource_url="https://github.com/pgvector/pgvector",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=8,
    ),
    CuratedResourceSpec(
        skill_slug="fastapi",
        title="FastAPI Official User Guide",
        provider="Tiangolo / FastAPI",
        resource_url="https://fastapi.tiangolo.com/tutorial/",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=12,
    ),
    CuratedResourceSpec(
        skill_slug="docker",
        title="Docker Get Started Guide",
        provider="Docker",
        resource_url="https://docs.docker.com/get-started/",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="beginner",
        estimated_hours=10,
    ),
    CuratedResourceSpec(
        skill_slug="kubernetes",
        title="Kubernetes Basics Interactive Tutorials",
        provider="Cloud Native Computing Foundation",
        resource_url="https://kubernetes.io/docs/tutorials/kubernetes-basics/",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="advanced",
        estimated_hours=20,
    ),
    CuratedResourceSpec(
        skill_slug="ml",
        title="Machine Learning Crash Course",
        provider="Google Developers",
        resource_url="https://developers.google.com/machine-learning/crash-course",
        resource_type=ResourceType.COURSE,
        difficulty_level="intermediate",
        estimated_hours=18,
    ),
    CuratedResourceSpec(
        skill_slug="ml",
        title="scikit-learn User Guide",
        provider="scikit-learn",
        resource_url="https://scikit-learn.org/stable/user_guide.html",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=16,
    ),
    CuratedResourceSpec(
        skill_slug="pytorch",
        title="Learn the Basics — PyTorch Tutorials",
        provider="PyTorch",
        resource_url="https://pytorch.org/tutorials/beginner/basics/intro.html",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=18,
    ),
    CuratedResourceSpec(
        skill_slug="deep-learning",
        title="Practical Deep Learning for Coders",
        provider="fast.ai",
        resource_url="https://course.fast.ai/",
        resource_type=ResourceType.COURSE,
        difficulty_level="advanced",
        estimated_hours=30,
    ),
    CuratedResourceSpec(
        skill_slug="nlp",
        title="Hugging Face NLP Course",
        provider="Hugging Face",
        resource_url="https://huggingface.co/learn/nlp-course/chapter1/1",
        resource_type=ResourceType.COURSE,
        difficulty_level="intermediate",
        estimated_hours=20,
    ),
    CuratedResourceSpec(
        skill_slug="huggingface-transformers",
        title="Transformers Documentation & Pipelines",
        provider="Hugging Face",
        resource_url="https://huggingface.co/docs/transformers/index",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=14,
    ),
    CuratedResourceSpec(
        skill_slug="spacy",
        title="spaCy 101: Everything You Need to Know",
        provider="Explosion AI",
        resource_url="https://spacy.io/usage/spacy-101",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=10,
    ),
    CuratedResourceSpec(
        skill_slug="langgraph",
        title="LangGraph Official Documentation & Quickstart",
        provider="LangChain",
        resource_url="https://langchain-ai.github.io/langgraph/",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="advanced",
        estimated_hours=14,
    ),
    CuratedResourceSpec(
        skill_slug="llm-engineering",
        title="Prompt Engineering & LLM Best Practices Guide",
        provider="OpenAI / Community",
        resource_url="https://platform.openai.com/docs/guides/prompt-engineering",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=10,
    ),
    CuratedResourceSpec(
        skill_slug="react",
        title="React Official Learn Documentation",
        provider="Meta / React",
        resource_url="https://react.dev/learn",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=18,
    ),
    CuratedResourceSpec(
        skill_slug="typescript",
        title="The TypeScript Handbook",
        provider="Microsoft",
        resource_url="https://www.typescriptlang.org/docs/handbook/intro.html",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=14,
    ),
    CuratedResourceSpec(
        skill_slug="nextjs",
        title="Next.js App Router Foundations",
        provider="Vercel",
        resource_url="https://nextjs.org/learn",
        resource_type=ResourceType.COURSE,
        difficulty_level="intermediate",
        estimated_hours=14,
    ),
    CuratedResourceSpec(
        skill_slug="aws",
        title="AWS Skill Builder Cloud Essentials",
        provider="Amazon Web Services",
        resource_url="https://explore.skillbuilder.aws/learn",
        resource_type=ResourceType.COURSE,
        difficulty_level="intermediate",
        estimated_hours=20,
    ),
    CuratedResourceSpec(
        skill_slug="ci-cd",
        title="GitHub Actions Quickstart & CI/CD Workflows",
        provider="GitHub",
        resource_url="https://docs.github.com/en/actions/quickstart",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=10,
    ),
    CuratedResourceSpec(
        skill_slug="network-security",
        title="OWASP Top 10 Web Application Security Risks",
        provider="OWASP Foundation",
        resource_url="https://owasp.org/www-project-top-ten/",
        resource_type=ResourceType.DOCUMENTATION,
        difficulty_level="intermediate",
        estimated_hours=16,
    ),
    CuratedResourceSpec(
        skill_slug="linux",
        title="Linux Journey — Command Line & Administration",
        provider="Linux Journey",
        resource_url="https://linuxjourney.com/",
        resource_type=ResourceType.ARTICLE,
        difficulty_level="beginner",
        estimated_hours=14,
    ),
)

CURATED_RESOURCE_URLS: set[str] = {r.resource_url for r in CURATED_LEARNING_RESOURCES}


def get_curated_resources_for_skill(
    skill_slug: str,
    *,
    preferred_types: list[ResourceType] | None = None,
) -> list[CuratedResourceSpec]:
    matches = [r for r in CURATED_LEARNING_RESOURCES if r.skill_slug == skill_slug.lower()]
    if preferred_types:
        pref_set = set(preferred_types)
        matches.sort(key=lambda r: (0 if r.resource_type in pref_set else 1, r.estimated_hours))
    return matches


async def seed_learning_resources(session: AsyncSession) -> int:
    """Idempotently seed curated learning resources into PostgreSQL."""
    created = 0
    for spec in CURATED_LEARNING_RESOURCES:
        skill = (
            await session.execute(select(Skill).where(Skill.slug == spec.skill_slug))
        ).scalar_one_or_none()
        if skill is None:
            continue
        existing = (
            await session.execute(
                select(LearningResource).where(
                    LearningResource.skill_id == skill.id,
                    LearningResource.resource_url == spec.resource_url,
                )
            )
        ).scalar_one_or_none()
        if existing is None:
            session.add(
                LearningResource(
                    skill_id=skill.id,
                    title=spec.title,
                    provider=spec.provider,
                    resource_url=spec.resource_url,
                    resource_type=spec.resource_type.value,
                    difficulty_level=spec.difficulty_level,
                    estimated_hours=spec.estimated_hours,
                )
            )
            created += 1
    await session.commit()
    return created
