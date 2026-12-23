"""Structured career knowledge base aligned with O*NET and ESCO taxonomies."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import EmbeddingEntityType, SkillCategory, SkillImportance
from app.db.models.career import CareerRole, CareerSkill
from app.db.models.skill import Skill
from app.db.repositories.records import EmbeddingRepository
from app.modules.skill_extraction.taxonomy import SkillTaxonomy
from app.modules.vector_search.interfaces import EmbeddingProvider


@dataclass(frozen=True)
class CareerSkillRequirementSpec:
    skill_slug: str
    skill_name: str
    category: SkillCategory
    importance: SkillImportance
    weight: float
    target_proficiency: float = 0.7


@dataclass(frozen=True)
class CareerRoleSpec:
    slug: str
    title: str
    career_category: str
    seniority_level: str
    onet_code: str
    esco_uri: str
    description: str
    preferred_education_fields: tuple[str, ...]
    min_experience_months: int
    typical_responsibilities: tuple[str, ...]
    skills: tuple[CareerSkillRequirementSpec, ...]


def _req(
    slug: str,
    name: str,
    cat: SkillCategory,
    imp: SkillImportance = SkillImportance.REQUIRED,
    weight: float = 1.0,
) -> CareerSkillRequirementSpec:
    return CareerSkillRequirementSpec(
        skill_slug=slug,
        skill_name=name,
        category=cat,
        importance=imp,
        weight=weight,
        target_proficiency=0.75 if imp == SkillImportance.REQUIRED else 0.55,
    )


CAREER_KNOWLEDGE_BASE: tuple[CareerRoleSpec, ...] = (
    CareerRoleSpec(
        slug="ai-engineer",
        title="AI Engineer",
        career_category="Artificial Intelligence",
        seniority_level="mid",
        onet_code="15-2051.00",
        esco_uri="http://data.europa.eu/esco/occupation/ai-engineer",
        description="Designs, builds, and deploys production AI systems, LLM applications, RAG pipelines, and agentic workflows.",
        preferred_education_fields=("computer science", "artificial intelligence", "data science", "software engineering"),
        min_experience_months=24,
        typical_responsibilities=(
            "Architect LLM-powered and agentic AI applications using LangGraph and vector databases",
            "Integrate pretrained transformer models and embedding pipelines into scalable APIs",
            "Evaluate model latency, grounding quality, and safety guardrails in production",
        ),
        skills=(
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 2.0),
            _req("llm-engineering", "LLM Engineering", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 2.0),
            _req("langgraph", "LangGraph", SkillCategory.FRAMEWORK, SkillImportance.REQUIRED, 1.5),
            _req("huggingface-transformers", "Hugging Face Transformers", SkillCategory.FRAMEWORK, SkillImportance.REQUIRED, 1.5),
            _req("fastapi", "FastAPI", SkillCategory.FRAMEWORK, SkillImportance.PREFERRED, 1.2),
            _req("postgresql", "PostgreSQL", SkillCategory.DATABASE, SkillImportance.PREFERRED, 1.0),
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.0),
            _req("nlp", "NLP", SkillCategory.DOMAIN, SkillImportance.PREFERRED, 1.2),
        ),
    ),
    CareerRoleSpec(
        slug="machine-learning-engineer",
        title="Machine Learning Engineer",
        career_category="Machine Learning",
        seniority_level="mid",
        onet_code="15-2051.01",
        esco_uri="http://data.europa.eu/esco/occupation/machine-learning-engineer",
        description="Trains, optimizes, and operationalizes predictive ML and deep learning models at production scale.",
        preferred_education_fields=("computer science", "machine learning", "statistics", "mathematics"),
        min_experience_months=24,
        typical_responsibilities=(
            "Build end-to-end feature engineering, training, and evaluation pipelines",
            "Deploy and monitor ML models in containerized cloud environments",
            "Optimize inference latency, throughput, and model drift detection",
        ),
        skills=(
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 2.0),
            _req("ml", "ML", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 2.0),
            _req("pytorch", "PyTorch", SkillCategory.FRAMEWORK, SkillImportance.REQUIRED, 1.6),
            _req("deep-learning", "Deep Learning", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 1.5),
            _req("sql", "SQL", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.PREFERRED, 1.2),
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.1),
            _req("aws", "AWS", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.0),
            _req("ci-cd", "CI/CD", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.BONUS, 0.8),
        ),
    ),
    CareerRoleSpec(
        slug="data-scientist",
        title="Data Scientist",
        career_category="Data Science",
        seniority_level="mid",
        onet_code="15-2051.00",
        esco_uri="http://data.europa.eu/esco/occupation/data-scientist",
        description="Applies statistical modeling, experimentation, and machine learning to extract actionable business insights.",
        preferred_education_fields=("data science", "statistics", "mathematics", "computer science", "economics"),
        min_experience_months=18,
        typical_responsibilities=(
            "Formulate hypotheses, run A/B experiments, and build predictive models",
            "Query large analytical datasets and communicate findings to stakeholders",
        ),
        skills=(
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 2.0),
            _req("sql", "SQL", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 1.8),
            _req("ml", "ML", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 1.8),
            _req("postgresql", "PostgreSQL", SkillCategory.DATABASE, SkillImportance.PREFERRED, 1.0),
            _req("communication", "Communication", SkillCategory.SOFT_SKILL, SkillImportance.REQUIRED, 1.2),
            _req("nlp", "NLP", SkillCategory.DOMAIN, SkillImportance.BONUS, 0.9),
        ),
    ),
    CareerRoleSpec(
        slug="data-analyst",
        title="Data Analyst",
        career_category="Data Analytics",
        seniority_level="junior",
        onet_code="15-2041.00",
        esco_uri="http://data.europa.eu/esco/occupation/data-analyst",
        description="Transforms raw operational data into clean reports, KPI dashboards, and business recommendations.",
        preferred_education_fields=("data analytics", "statistics", "business", "economics", "computer science"),
        min_experience_months=6,
        typical_responsibilities=(
            "Write complex SQL queries to aggregate and validate business metrics",
            "Build interactive dashboards and present insights to product and leadership teams",
        ),
        skills=(
            _req("sql", "SQL", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 2.0),
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.PREFERRED, 1.4),
            _req("postgresql", "PostgreSQL", SkillCategory.DATABASE, SkillImportance.PREFERRED, 1.2),
            _req("communication", "Communication", SkillCategory.SOFT_SKILL, SkillImportance.REQUIRED, 1.4),
            _req("problem-solving", "Problem Solving", SkillCategory.SOFT_SKILL, SkillImportance.REQUIRED, 1.2),
        ),
    ),
    CareerRoleSpec(
        slug="backend-developer",
        title="Backend Developer",
        career_category="Software Engineering",
        seniority_level="mid",
        onet_code="15-1252.00",
        esco_uri="http://data.europa.eu/esco/occupation/backend-developer",
        description="Architects and maintains scalable server-side APIs, databases, background workers, and distributed services.",
        preferred_education_fields=("computer science", "software engineering", "information technology"),
        min_experience_months=18,
        typical_responsibilities=(
            "Design REST/GraphQL APIs with clean architecture and automated testing",
            "Optimize relational database schemas, caching layers, and async job queues",
        ),
        skills=(
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 1.8),
            _req("fastapi", "FastAPI", SkillCategory.FRAMEWORK, SkillImportance.REQUIRED, 1.6),
            _req("postgresql", "PostgreSQL", SkillCategory.DATABASE, SkillImportance.REQUIRED, 1.8),
            _req("sql", "SQL", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 1.5),
            _req("redis", "Redis", SkillCategory.DATABASE, SkillImportance.PREFERRED, 1.2),
            _req("celery", "Celery", SkillCategory.TOOL, SkillImportance.PREFERRED, 1.0),
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 1.4),
            _req("rest-api-design", "REST API Design", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 1.5),
        ),
    ),
    CareerRoleSpec(
        slug="full-stack-developer",
        title="Full Stack Developer",
        career_category="Software Engineering",
        seniority_level="mid",
        onet_code="15-1254.00",
        esco_uri="http://data.europa.eu/esco/occupation/web-developer",
        description="Builds end-to-end web applications spanning responsive TypeScript/React UIs and scalable backend APIs.",
        preferred_education_fields=("computer science", "software engineering", "web development"),
        min_experience_months=12,
        typical_responsibilities=(
            "Implement interactive frontend interfaces in React and TypeScript",
            "Develop backend REST APIs, authentication, and database integrations",
        ),
        skills=(
            _req("typescript", "TypeScript", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 1.8),
            _req("javascript", "JavaScript", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 1.5),
            _req("react", "React", SkillCategory.FRAMEWORK, SkillImportance.REQUIRED, 1.8),
            _req("nextjs", "Next.js", SkillCategory.FRAMEWORK, SkillImportance.PREFERRED, 1.2),
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.PREFERRED, 1.3),
            _req("postgresql", "PostgreSQL", SkillCategory.DATABASE, SkillImportance.REQUIRED, 1.4),
            _req("rest-api-design", "REST API Design", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 1.4),
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.0),
        ),
    ),
    CareerRoleSpec(
        slug="cybersecurity-analyst",
        title="Cybersecurity Analyst",
        career_category="Cybersecurity",
        seniority_level="mid",
        onet_code="15-1212.00",
        esco_uri="http://data.europa.eu/esco/occupation/cyber-security-analyst",
        description="Monitors, detects, and mitigates security threats across networks, cloud infrastructure, and applications.",
        preferred_education_fields=("cybersecurity", "information security", "computer science", "network engineering"),
        min_experience_months=12,
        typical_responsibilities=(
            "Conduct vulnerability assessments, SIEM log analysis, and incident response",
            "Harden cloud IAM policies, network perimeters, and application security controls",
        ),
        skills=(
            _req("network-security", "Network Security", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 2.0),
            _req("linux", "Linux", SkillCategory.TOOL, SkillImportance.REQUIRED, 1.8),
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.PREFERRED, 1.4),
            _req("aws", "AWS", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.3),
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.0),
            _req("problem-solving", "Problem Solving", SkillCategory.SOFT_SKILL, SkillImportance.REQUIRED, 1.3),
        ),
    ),
    CareerRoleSpec(
        slug="cloud-engineer",
        title="Cloud Engineer",
        career_category="Cloud & Infrastructure",
        seniority_level="mid",
        onet_code="15-1244.00",
        esco_uri="http://data.europa.eu/esco/occupation/cloud-engineer",
        description="Designs, provisions, and secures scalable cloud infrastructure across AWS, GCP, or Azure.",
        preferred_education_fields=("computer science", "cloud computing", "information technology"),
        min_experience_months=18,
        typical_responsibilities=(
            "Architect highly available VPCs, managed databases, and Kubernetes clusters",
            "Implement Infrastructure-as-Code, observability, and cloud cost governance",
        ),
        skills=(
            _req("aws", "AWS", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 2.0),
            _req("gcp", "Google Cloud Platform", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.4),
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 1.6),
            _req("kubernetes", "Kubernetes", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 1.8),
            _req("ci-cd", "CI/CD", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 1.4),
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.PREFERRED, 1.2),
        ),
    ),
    CareerRoleSpec(
        slug="devops-engineer",
        title="DevOps Engineer",
        career_category="Cloud & Infrastructure",
        seniority_level="mid",
        onet_code="15-1299.08",
        esco_uri="http://data.europa.eu/esco/occupation/devops-engineer",
        description="Automates CI/CD delivery pipelines, container orchestration, reliability engineering, and observability.",
        preferred_education_fields=("computer science", "software engineering", "information technology"),
        min_experience_months=18,
        typical_responsibilities=(
            "Build zero-downtime CI/CD pipelines and automated rollback workflows",
            "Manage Docker/Kubernetes production clusters, secrets, and monitoring",
        ),
        skills=(
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 2.0),
            _req("kubernetes", "Kubernetes", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 1.8),
            _req("ci-cd", "CI/CD", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 2.0),
            _req("aws", "AWS", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.REQUIRED, 1.5),
            _req("git", "Git", SkillCategory.TOOL, SkillImportance.REQUIRED, 1.2),
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.PREFERRED, 1.2),
        ),
    ),
    CareerRoleSpec(
        slug="software-engineer",
        title="Software Engineer",
        career_category="Software Engineering",
        seniority_level="mid",
        onet_code="15-1252.00",
        esco_uri="http://data.europa.eu/esco/occupation/software-developer",
        description="Designs, implements, tests, and maintains reliable software systems across full SDLC.",
        preferred_education_fields=("computer science", "software engineering", "electrical engineering"),
        min_experience_months=12,
        typical_responsibilities=(
            "Write clean, well-tested, maintainable code with peer code reviews",
            "Collaborate across product and engineering to ship reliable features",
        ),
        skills=(
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 1.6),
            _req("sql", "SQL", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 1.4),
            _req("git", "Git", SkillCategory.TOOL, SkillImportance.REQUIRED, 1.3),
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.2),
            _req("rest-api-design", "REST API Design", SkillCategory.DOMAIN, SkillImportance.PREFERRED, 1.2),
            _req("agile", "Agile", SkillCategory.SOFT_SKILL, SkillImportance.PREFERRED, 1.0),
            _req("problem-solving", "Problem Solving", SkillCategory.SOFT_SKILL, SkillImportance.REQUIRED, 1.3),
        ),
    ),
    CareerRoleSpec(
        slug="nlp-engineer",
        title="NLP Engineer",
        career_category="Artificial Intelligence",
        seniority_level="mid",
        onet_code="15-2051.01",
        esco_uri="http://data.europa.eu/esco/occupation/nlp-engineer",
        description="Specializes in language models, named entity recognition, semantic search, and text understanding pipelines.",
        preferred_education_fields=("computational linguistics", "computer science", "artificial intelligence", "data science"),
        min_experience_months=18,
        typical_responsibilities=(
            "Fine-tune transformer models for NER, classification, and cross-encoder reranking",
            "Build spaCy, Hugging Face, and embedding retrieval pipelines",
        ),
        skills=(
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 2.0),
            _req("nlp", "NLP", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 2.0),
            _req("huggingface-transformers", "Hugging Face Transformers", SkillCategory.FRAMEWORK, SkillImportance.REQUIRED, 1.8),
            _req("spacy", "spaCy", SkillCategory.TOOL, SkillImportance.REQUIRED, 1.5),
            _req("pytorch", "PyTorch", SkillCategory.FRAMEWORK, SkillImportance.REQUIRED, 1.5),
            _req("deep-learning", "Deep Learning", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 1.4),
            _req("llm-engineering", "LLM Engineering", SkillCategory.DOMAIN, SkillImportance.PREFERRED, 1.3),
        ),
    ),
    CareerRoleSpec(
        slug="computer-vision-engineer",
        title="Computer Vision Engineer",
        career_category="Artificial Intelligence",
        seniority_level="mid",
        onet_code="15-2051.01",
        esco_uri="http://data.europa.eu/esco/occupation/computer-vision-engineer",
        description="Develops deep learning models for image/video understanding, OCR, object detection, and visual inspection.",
        preferred_education_fields=("computer vision", "computer science", "electrical engineering", "robotics"),
        min_experience_months=18,
        typical_responsibilities=(
            "Train and optimize object detection, segmentation, and OCR vision models",
            "Accelerate inference with ONNX/TensorRT and deploy containerized vision APIs",
        ),
        skills=(
            _req("python", "Python", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.REQUIRED, 2.0),
            _req("pytorch", "PyTorch", SkillCategory.FRAMEWORK, SkillImportance.REQUIRED, 1.8),
            _req("deep-learning", "Deep Learning", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 1.8),
            _req("ml", "ML", SkillCategory.DOMAIN, SkillImportance.REQUIRED, 1.5),
            _req("cpp", "C++", SkillCategory.PROGRAMMING_LANGUAGE, SkillImportance.PREFERRED, 1.2),
            _req("docker", "Docker", SkillCategory.CLOUD_AND_DEVOPS, SkillImportance.PREFERRED, 1.0),
        ),
    ),
)


async def seed_career_knowledge_base(
    session: AsyncSession,
    *,
    embedding_provider: EmbeddingProvider | None = None,
) -> dict[str, int]:
    """Idempotently seed canonical skills, career roles, role-skill weights, and pgvector embeddings."""
    taxonomy = SkillTaxonomy()
    skills_created = 0
    roles_created = 0
    embeddings_upserted = 0
    emb_repo = EmbeddingRepository(session)

    # Ensure every skill in the taxonomy + career KB exists
    skill_cache: dict[str, Skill] = {}
    for entry in taxonomy.all_entries():
        existing = (
            await session.execute(select(Skill).where(Skill.slug == entry.slug))
        ).scalar_one_or_none()
        if existing is None:
            existing = Skill(
                skill_name=entry.canonical_name,
                slug=entry.slug,
                category=entry.category.value,
                description=entry.description,
                aliases=list(entry.aliases),
            )
            session.add(existing)
            await session.flush()
            skills_created += 1
        skill_cache[entry.slug] = existing

    for role_spec in CAREER_KNOWLEDGE_BASE:
        for req in role_spec.skills:
            if req.skill_slug not in skill_cache:
                existing = (
                    await session.execute(select(Skill).where(Skill.slug == req.skill_slug))
                ).scalar_one_or_none()
                if existing is None:
                    existing = Skill(
                        skill_name=req.skill_name,
                        slug=req.skill_slug,
                        category=req.category.value,
                        aliases=[req.skill_name.lower()],
                    )
                    session.add(existing)
                    await session.flush()
                    skills_created += 1
                skill_cache[req.skill_slug] = existing

        role = (
            await session.execute(select(CareerRole).where(CareerRole.slug == role_spec.slug))
        ).scalar_one_or_none()
        if role is None:
            role = CareerRole(
                slug=role_spec.slug,
                title=role_spec.title,
                description=role_spec.description,
                career_category=role_spec.career_category,
                seniority_level=role_spec.seniority_level,
                typical_responsibilities=list(role_spec.typical_responsibilities),
            )
            session.add(role)
            await session.flush()
            roles_created += 1

        for req in role_spec.skills:
            skill_obj = skill_cache[req.skill_slug]
            link = (
                await session.execute(
                    select(CareerSkill).where(
                        CareerSkill.career_role_id == role.id,
                        CareerSkill.skill_id == skill_obj.id,
                    )
                )
            ).scalar_one_or_none()
            if link is None:
                session.add(
                    CareerSkill(
                        career_role_id=role.id,
                        skill_id=skill_obj.id,
                        importance_level=req.importance.value,
                        weight=req.weight,
                        target_proficiency=req.target_proficiency,
                    )
                )

        if embedding_provider is not None:
            role_text = (
                f"{role_spec.title} ({role_spec.career_category}): {role_spec.description} "
                f"Skills: {', '.join(s.skill_name for s in role_spec.skills)}. "
                f"Responsibilities: {' '.join(role_spec.typical_responsibilities)}"
            )
            vector = embedding_provider.embed_query(role_text)
            await emb_repo.upsert(
                entity_type=EmbeddingEntityType.CAREER_ROLE,
                entity_id=role.id,
                chunk_index=0,
                content_text=role_text,
                embedding=vector,
                model_name=embedding_provider.model_name,
                metadata_json={
                    "title": role_spec.title,
                    "slug": role_spec.slug,
                    "onet_code": role_spec.onet_code,
                    "esco_uri": role_spec.esco_uri,
                },
            )
            embeddings_upserted += 1

    await session.commit()
    return {
        "skills_created": skills_created,
        "roles_created": roles_created,
        "embeddings_upserted": embeddings_upserted,
    }
