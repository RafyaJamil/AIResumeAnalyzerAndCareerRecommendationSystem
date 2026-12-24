"""Gold-labeled evaluation dataset covering resumes, skills, careers, audits, and agent queries."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class LabeledResumeSample:
    sample_id: str
    title: str
    text: str
    expected_sections: tuple[str, ...]
    gold_skills: tuple[str, ...]  # canonical slugs
    gold_entities: tuple[str, ...]  # lowercase surface strings
    gold_career_relevance: dict[str, float]  # career_slug -> graded relevance (0..3)
    expected_audit_categories: tuple[str, ...] = field(default_factory=tuple)
    expected_no_false_positive_categories: tuple[str, ...] = field(default_factory=tuple)


LABELED_RESUMES: tuple[LabeledResumeSample, ...] = (
    LabeledResumeSample(
        sample_id="res_ai_backend_strong",
        title="Strong AI & Backend Engineer",
        text="""
Jane Doe
jane.doe@example.com | +1 415 555 0199 | https://linkedin.com/in/janedoe | https://github.com/janedoe

Professional Summary
Senior AI Backend Engineer with 5 years building FastAPI microservices, Postgres vector databases,
and LangGraph agentic pipelines in production.

Work Experience
Senior AI Engineer | Acme AI Labs | Jan 2023 - Present
- Architected LangGraph multi-agent workflows and Hugging Face Transformers NER services serving 40k daily users.
- Optimized Postgres pgvector HNSW retrieval latency by 45% using Python and FastAPI.

Backend Engineer | DataCore | Jun 2020 - Dec 2022
- Engineered REST APIs with Python, SQLAlchemy, Redis, and Celery processing 12M events/day.
- Containerized services using Docker and automated CI/CD via GitHub Actions on AWS.

Education
M.S. in Computer Science | Stanford University | 2018 - 2020

Projects
Agentic Resume Auditor | Python, FastAPI, LangGraph
- Built an automated resume auditor using BGE embeddings, reducing manual review time by 60%.

Skills
Python, FastAPI, Postgres, Redis, Docker, AWS, LangGraph, Hugging Face Transformers, NLP, Git
""",
        expected_sections=("summary", "experience", "education", "projects", "skills"),
        gold_skills=(
            "python", "fastapi", "postgresql", "redis", "docker", "aws",
            "langgraph", "huggingface-transformers", "nlp", "git", "sqlalchemy", "celery", "ci-cd", "rest-api-design",
        ),
        gold_entities=("python", "fastapi", "postgres", "redis", "docker", "aws", "langgraph", "stanford university"),
        gold_career_relevance={"ai-engineer": 3.0, "backend-developer": 2.5, "nlp-engineer": 2.0, "software-engineer": 1.5},
        expected_audit_categories=(),
        expected_no_false_positive_categories=("irrelevant_info", "missing_info", "section_completeness"),
    ),
    LabeledResumeSample(
        sample_id="res_ml_research",
        title="Applied ML & NLP Scientist",
        text="""
Priya Nair
priya.nair@example.com | https://github.com/pnair

Summary
Machine Learning and NLP Scientist specializing in PyTorch, Deep Learning, spaCy, and LLMs.

Experience
ML Engineer | DeepText Corp | Feb 2021 - Jan 2025
- Trained PyTorch and Hugging Face Transformers models for NER, improving F1 by 14%.
- Deployed containerized ML inference APIs with Docker on AWS.

Education
M.S. in Machine Learning | Carnegie Mellon University | 2019 - 2021

Projects
Cross-Encoder Reranker | PyTorch, spaCy
- Evaluated semantic search pipelines using ms-marco cross-encoders achieving 0.89 NDCG@10.

Skills
Python, PyTorch, Deep Learning, Machine Learning, NLP, spaCy, Hugging Face, Docker, AWS, SQL
""",
        expected_sections=("summary", "experience", "education", "projects", "skills"),
        gold_skills=(
            "python", "pytorch", "deep-learning", "ml", "nlp", "spacy",
            "huggingface-transformers", "docker", "aws", "sql",
        ),
        gold_entities=("python", "pytorch", "spacy", "docker", "aws", "carnegie mellon university"),
        gold_career_relevance={"machine-learning-engineer": 3.0, "nlp-engineer": 3.0, "data-scientist": 2.0, "ai-engineer": 2.0},
        expected_audit_categories=(),
        expected_no_false_positive_categories=("irrelevant_info", "missing_info"),
    ),
    LabeledResumeSample(
        sample_id="res_flawed_junior",
        title="Flawed Junior Developer Resume",
        text="""
John Smith
Marital Status: Single | Age: 25 | 456 Oak Avenue
References available upon request.

Professional Summary
I am a hardworking team player seeking a challenging opportunity.

Work Experience
Junior Developer | Beta Corp | 2022 - 2024
- Responsible for building the the backend endpoints and various scripts.
- Worked on database queries and helped with testing.
- Worked on internal tools.
- Worked on bug fixes.

Projects
ShopApp | React, Postgres
- Used React and Postgres for this web application.

Education
B.S. in Computer Science | State University
High School Diploma | Central High | 2014 - 2018

Skills
React, TypeScript, Postgres, Docker, Kubernetes
""",
        expected_sections=("summary", "experience", "projects", "education", "skills"),
        gold_skills=("react", "typescript", "postgresql", "docker", "kubernetes"),
        gold_entities=("react", "typescript", "postgres", "docker", "kubernetes", "state university"),
        gold_career_relevance={"full-stack-developer": 3.0, "software-engineer": 2.0, "backend-developer": 1.5},
        expected_audit_categories=(
            "grammar_and_spelling",
            "professional_summary",
            "project_description",
            "education",
            "redundancy",
            "irrelevant_info",
            "missing_info",
            "weak_verbs_and_vagueness",
            "achievement_and_impact",
        ),
        expected_no_false_positive_categories=("section_completeness",),
    ),
    LabeledResumeSample(
        sample_id="res_cloud_devops",
        title="Cloud & DevOps Engineer",
        text="""
Marcus Vance
marcus.vance@example.com | https://linkedin.com/in/mvance

Professional Summary
Cloud and DevOps Engineer with 4 years automating Kubernetes, Docker, CI/CD, and AWS infrastructure.

Work Experience
DevOps Engineer | CloudForge | Mar 2022 - Present
- Managed multi-region Kubernetes clusters on AWS EKS with 99.98% uptime.
- Built GitHub Actions CI/CD pipelines reducing deployment lead time by 55%.

Education
B.S. in Information Technology | Georgia Tech | 2017 - 2021

Skills
AWS, GCP, Docker, Kubernetes, CI/CD, Python, Git, Linux
""",
        expected_sections=("summary", "experience", "education", "skills"),
        gold_skills=("aws", "gcp", "docker", "kubernetes", "ci-cd", "python", "git", "linux"),
        gold_entities=("aws", "gcp", "docker", "kubernetes", "python", "git", "linux", "georgia tech"),
        gold_career_relevance={"devops-engineer": 3.0, "cloud-engineer": 3.0, "cybersecurity-analyst": 1.0},
        expected_audit_categories=(),
        expected_no_false_positive_categories=("irrelevant_info", "missing_info"),
    ),
)


@dataclass(frozen=True)
class LabeledAgentQuery:
    query: str
    expected_intent: str
    expected_agents: tuple[str, ...]
    expected_careers: tuple[str, ...]


LABELED_AGENT_QUERIES: tuple[LabeledAgentQuery, ...] = (
    LabeledAgentQuery(
        query="Analyze my latest resume.",
        expected_intent="resume_audit",
        expected_agents=("resume_audit",),
        expected_careers=(),
    ),
    LabeledAgentQuery(
        query="Which career should I choose?",
        expected_intent="career_discovery",
        expected_agents=("career_discovery",),
        expected_careers=(),
    ),
    LabeledAgentQuery(
        query="Why is cybersecurity a good match?",
        expected_intent="career_discovery",
        expected_agents=("career_discovery",),
        expected_careers=("Cybersecurity Analyst",),
    ),
    LabeledAgentQuery(
        query="What skills am I missing for AI engineering?",
        expected_intent="skill_gap",
        expected_agents=("skill_gap",),
        expected_careers=("AI Engineer",),
    ),
    LabeledAgentQuery(
        query="Create a six-month learning roadmap.",
        expected_intent="multi_agent",
        expected_agents=("career_discovery", "skill_gap", "learning_plan"),
        expected_careers=(),
    ),
    LabeledAgentQuery(
        query="Can you improve my project description?",
        expected_intent="resume_audit",
        expected_agents=("resume_audit",),
        expected_careers=(),
    ),
    LabeledAgentQuery(
        query="Compare AI Engineering and Data Science for me.",
        expected_intent="compare_careers",
        expected_agents=("career_discovery", "skill_gap"),
        expected_careers=("AI Engineer", "Data Scientist"),
    ),
)
