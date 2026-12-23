"""Canonical skill taxonomy and synonym normalization across 7 skill categories."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.constants import SkillCategory

_NON_ALNUM_RE = re.compile(r"[^a-z0-9+#./]+")


def _normalize_key(text: str) -> str:
    return _NON_ALNUM_RE.sub(" ", text.strip().lower()).strip()


@dataclass(frozen=True)
class SkillTaxonomyEntry:
    slug: str
    canonical_name: str
    category: SkillCategory
    description: str
    aliases: tuple[str, ...]


DEFAULT_SKILL_TAXONOMY: tuple[SkillTaxonomyEntry, ...] = (
    # Programming Languages
    SkillTaxonomyEntry(
        slug="python",
        canonical_name="Python",
        category=SkillCategory.PROGRAMMING_LANGUAGE,
        description="General-purpose programming language for backend APIs, data engineering, and AI/ML.",
        aliases=("python", "python3", "py"),
    ),
    SkillTaxonomyEntry(
        slug="typescript",
        canonical_name="TypeScript",
        category=SkillCategory.PROGRAMMING_LANGUAGE,
        description="Typed superset of JavaScript for scalable frontend and Node.js applications.",
        aliases=("typescript", "ts"),
    ),
    SkillTaxonomyEntry(
        slug="javascript",
        canonical_name="JavaScript",
        category=SkillCategory.PROGRAMMING_LANGUAGE,
        description="Dynamic scripting language for web browsers and server-side runtimes.",
        aliases=("javascript", "js", "ecmascript", "es6"),
    ),
    SkillTaxonomyEntry(
        slug="sql",
        canonical_name="SQL",
        category=SkillCategory.PROGRAMMING_LANGUAGE,
        description="Structured Query Language for relational database querying and schema design.",
        aliases=("sql", "structured query language", "tsql", "pl/sql"),
    ),
    SkillTaxonomyEntry(
        slug="java",
        canonical_name="Java",
        category=SkillCategory.PROGRAMMING_LANGUAGE,
        description="Object-oriented programming language for enterprise backend systems.",
        aliases=("java", "jdk", "java 17", "java 21"),
    ),
    SkillTaxonomyEntry(
        slug="go",
        canonical_name="Go",
        category=SkillCategory.PROGRAMMING_LANGUAGE,
        description="Compiled systems and cloud-native backend programming language.",
        aliases=("go", "golang"),
    ),
    SkillTaxonomyEntry(
        slug="cpp",
        canonical_name="C++",
        category=SkillCategory.PROGRAMMING_LANGUAGE,
        description="High-performance systems and numerical computing programming language.",
        aliases=("c++", "cpp"),
    ),
    # Frameworks
    SkillTaxonomyEntry(
        slug="fastapi",
        canonical_name="FastAPI",
        category=SkillCategory.FRAMEWORK,
        description="Modern async Python web framework built on Starlette and Pydantic.",
        aliases=("fastapi", "fast api"),
    ),
    SkillTaxonomyEntry(
        slug="django",
        canonical_name="Django",
        category=SkillCategory.FRAMEWORK,
        description="Batteries-included Python web framework with ORM and admin.",
        aliases=("django", "django rest framework", "drf"),
    ),
    SkillTaxonomyEntry(
        slug="react",
        canonical_name="React",
        category=SkillCategory.FRAMEWORK,
        description="Component-based UI library for building interactive web frontends.",
        aliases=("react", "reactjs", "react.js"),
    ),
    SkillTaxonomyEntry(
        slug="nextjs",
        canonical_name="Next.js",
        category=SkillCategory.FRAMEWORK,
        description="Full-stack React framework with SSR, routing, and API routes.",
        aliases=("next.js", "nextjs", "next"),
    ),
    SkillTaxonomyEntry(
        slug="sqlalchemy",
        canonical_name="SQLAlchemy",
        category=SkillCategory.FRAMEWORK,
        description="Python SQL toolkit and Object Relational Mapper.",
        aliases=("sqlalchemy", "sql alchemy"),
    ),
    SkillTaxonomyEntry(
        slug="pytorch",
        canonical_name="PyTorch",
        category=SkillCategory.FRAMEWORK,
        description="Deep learning framework for tensor computation and neural networks.",
        aliases=("pytorch", "torch"),
    ),
    SkillTaxonomyEntry(
        slug="huggingface-transformers",
        canonical_name="Hugging Face Transformers",
        category=SkillCategory.FRAMEWORK,
        description="Pretrained transformer library for NLP, vision, and multimodal models.",
        aliases=("huggingface", "hugging face", "transformers", "hf transformers"),
    ),
    SkillTaxonomyEntry(
        slug="langgraph",
        canonical_name="LangGraph",
        category=SkillCategory.FRAMEWORK,
        description="Stateful multi-actor agent orchestration framework for LLM workflows.",
        aliases=("langgraph", "lang graph", "langchain"),
    ),
    # Databases
    SkillTaxonomyEntry(
        slug="postgresql",
        canonical_name="PostgreSQL",
        category=SkillCategory.DATABASE,
        description="Advanced open-source relational database with JSONB and pgvector support.",
        aliases=("postgresql", "postgres", "psql", "pg", "pgvector"),
    ),
    SkillTaxonomyEntry(
        slug="redis",
        canonical_name="Redis",
        category=SkillCategory.DATABASE,
        description="In-memory key-value store used for caching, queues, and pub/sub.",
        aliases=("redis", "redis cache"),
    ),
    SkillTaxonomyEntry(
        slug="mongodb",
        canonical_name="MongoDB",
        category=SkillCategory.DATABASE,
        description="Document-oriented NoSQL database.",
        aliases=("mongodb", "mongo"),
    ),
    SkillTaxonomyEntry(
        slug="elasticsearch",
        canonical_name="Elasticsearch",
        category=SkillCategory.DATABASE,
        description="Distributed full-text search and analytics engine.",
        aliases=("elasticsearch", "elastic search", "opensearch"),
    ),
    # Cloud Technologies
    SkillTaxonomyEntry(
        slug="aws",
        canonical_name="AWS",
        category=SkillCategory.CLOUD_AND_DEVOPS,
        description="Amazon Web Services cloud infrastructure and managed services.",
        aliases=("aws", "amazon web services", "ec2", "s3", "eks", "aws lambda"),
    ),
    SkillTaxonomyEntry(
        slug="gcp",
        canonical_name="Google Cloud Platform",
        category=SkillCategory.CLOUD_AND_DEVOPS,
        description="Google Cloud compute, Kubernetes, data, and AI services.",
        aliases=("gcp", "google cloud", "google cloud platform"),
    ),
    SkillTaxonomyEntry(
        slug="azure",
        canonical_name="Microsoft Azure",
        category=SkillCategory.CLOUD_AND_DEVOPS,
        description="Microsoft cloud platform for compute, storage, and enterprise AI.",
        aliases=("azure", "microsoft azure"),
    ),
    SkillTaxonomyEntry(
        slug="docker",
        canonical_name="Docker",
        category=SkillCategory.CLOUD_AND_DEVOPS,
        description="Containerization platform for packaging and deploying applications.",
        aliases=("docker", "dockerfile", "docker compose", "docker-compose", "containers"),
    ),
    SkillTaxonomyEntry(
        slug="kubernetes",
        canonical_name="Kubernetes",
        category=SkillCategory.CLOUD_AND_DEVOPS,
        description="Container orchestration system for automated deployment and scaling.",
        aliases=("kubernetes", "k8s", "helm"),
    ),
    SkillTaxonomyEntry(
        slug="ci-cd",
        canonical_name="CI/CD",
        category=SkillCategory.CLOUD_AND_DEVOPS,
        description="Continuous integration and continuous delivery automation pipelines.",
        aliases=("ci/cd", "cicd", "github actions", "gitlab ci", "jenkins"),
    ),
    # Tools and Platforms
    SkillTaxonomyEntry(
        slug="celery",
        canonical_name="Celery",
        category=SkillCategory.TOOL,
        description="Distributed task queue for asynchronous background job processing.",
        aliases=("celery", "celery worker"),
    ),
    SkillTaxonomyEntry(
        slug="git",
        canonical_name="Git",
        category=SkillCategory.TOOL,
        description="Distributed version control system for collaborative software development.",
        aliases=("git", "github", "gitlab"),
    ),
    SkillTaxonomyEntry(
        slug="alembic",
        canonical_name="Alembic",
        category=SkillCategory.TOOL,
        description="Database migration tool for SQLAlchemy.",
        aliases=("alembic",),
    ),
    SkillTaxonomyEntry(
        slug="spacy",
        canonical_name="spaCy",
        category=SkillCategory.TOOL,
        description="Industrial-strength natural language processing library in Python.",
        aliases=("spacy", "spacy nlp"),
    ),
    # Domain-Specific Skills (AI / Data / Architecture)
    SkillTaxonomyEntry(
        slug="ml",
        canonical_name="ML",
        category=SkillCategory.DOMAIN,
        description="Machine Learning model training, evaluation, and predictive analytics.",
        aliases=("ml", "machine learning", "statistical learning", "scikit-learn", "sklearn"),
    ),
    SkillTaxonomyEntry(
        slug="nlp",
        canonical_name="NLP",
        category=SkillCategory.DOMAIN,
        description="Natural Language Processing including NER, text classification, and embeddings.",
        aliases=("nlp", "natural language processing", "named entity recognition", "ner"),
    ),
    SkillTaxonomyEntry(
        slug="deep-learning",
        canonical_name="Deep Learning",
        category=SkillCategory.DOMAIN,
        description="Neural network architectures for representation learning and sequence modeling.",
        aliases=("deep learning", "dl", "neural networks"),
    ),
    SkillTaxonomyEntry(
        slug="llm-engineering",
        canonical_name="LLM Engineering",
        category=SkillCategory.DOMAIN,
        description="Building RAG, prompt pipelines, and agentic workflows with large language models.",
        aliases=("llm", "llms", "large language models", "rag", "retrieval augmented generation", "agentic ai"),
    ),
    SkillTaxonomyEntry(
        slug="rest-api-design",
        canonical_name="REST API Design",
        category=SkillCategory.DOMAIN,
        description="Designing scalable, versioned HTTP APIs with schema validation.",
        aliases=("rest api", "restful apis", "api design", "microservices"),
    ),
    # Soft Skills
    SkillTaxonomyEntry(
        slug="leadership",
        canonical_name="Leadership",
        category=SkillCategory.SOFT_SKILL,
        description="Technical mentorship, team guidance, and cross-functional ownership.",
        aliases=("leadership", "tech lead", "mentoring", "mentorship", "team leadership"),
    ),
    SkillTaxonomyEntry(
        slug="communication",
        canonical_name="Communication",
        category=SkillCategory.SOFT_SKILL,
        description="Clear written and verbal collaboration with engineering and product stakeholders.",
        aliases=("communication", "stakeholder management", "cross-functional collaboration"),
    ),
    SkillTaxonomyEntry(
        slug="problem-solving",
        canonical_name="Problem Solving",
        category=SkillCategory.SOFT_SKILL,
        description="Analytical debugging, root-cause investigation, and systems thinking.",
        aliases=("problem solving", "problem-solving", "analytical thinking", "debugging"),
    ),
    SkillTaxonomyEntry(
        slug="agile",
        canonical_name="Agile",
        category=SkillCategory.SOFT_SKILL,
        description="Iterative software delivery using Scrum or Kanban workflows.",
        aliases=("agile", "scrum", "kanban"),
    ),
)


class SkillTaxonomy:
    """Normalizes skill synonyms and aliases into canonical skill entries."""

    def __init__(self, entries: tuple[SkillTaxonomyEntry, ...] = DEFAULT_SKILL_TAXONOMY) -> None:
        self._entries = list(entries)
        self._by_slug: dict[str, SkillTaxonomyEntry] = {e.slug: e for e in entries}
        self._alias_map: dict[str, SkillTaxonomyEntry] = {}
        for entry in entries:
            self._alias_map[_normalize_key(entry.canonical_name)] = entry
            self._alias_map[_normalize_key(entry.slug)] = entry
            for alias in entry.aliases:
                self._alias_map[_normalize_key(alias)] = entry

    def all_entries(self) -> list[SkillTaxonomyEntry]:
        return list(self._entries)

    def get_by_slug(self, slug: str) -> SkillTaxonomyEntry | None:
        return self._by_slug.get(slug.lower())

    def resolve(self, raw_mention: str) -> SkillTaxonomyEntry | None:
        key = _normalize_key(raw_mention)
        if not key:
            return None
        return self._alias_map.get(key)
