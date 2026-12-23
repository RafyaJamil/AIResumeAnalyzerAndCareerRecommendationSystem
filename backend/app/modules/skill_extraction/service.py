"""Hybrid semantic + NER + taxonomy skill extraction service."""

from __future__ import annotations

import math
import re

from app.core.constants import SkillCategory
from app.core.logging import get_logger
from app.modules.ner.interfaces import NERExtractor
from app.modules.ner.schemas import RecognizedEntity
from app.modules.skill_extraction.schemas import ExtractedSkillCandidate
from app.modules.skill_extraction.taxonomy import SkillTaxonomy, SkillTaxonomyEntry
from app.modules.vector_search.interfaces import EmbeddingProvider
from app.modules.vector_search.reranker import Reranker

logger = get_logger(__name__)

_SKILL_NER_LABELS = {
    "skill",
    "technology",
    "programming language",
    "framework",
    "database",
    "cloud platform",
    "tool",
    "misc",
    "org",
}
_SENIOR_CONTEXT_RE = re.compile(
    r"\b(architected|led|designed|production|scaled|optimized|years|senior|expert|built)\b",
    re.IGNORECASE,
)
_FAMILIAR_CONTEXT_RE = re.compile(
    r"\b(familiar|exposure|coursework|learning|assisted|basic)\b",
    re.IGNORECASE,
)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


def _sigmoid(score: float) -> float:
    if score >= 0:
        z = math.exp(-score)
        return 1.0 / (1.0 + z)
    z = math.exp(score)
    return z / (1.0 + z)


def _estimate_proficiency(evidence: str | None) -> float:
    if not evidence:
        return 0.55
    score = 0.6
    if _SENIOR_CONTEXT_RE.search(evidence):
        score += 0.22
    if _FAMILIAR_CONTEXT_RE.search(evidence):
        score -= 0.18
    return round(max(0.25, min(0.95, score)), 2)


def _find_evidence_sentence(mention: str, sentences: list[str], fallback_text: str) -> str:
    lower_mention = mention.lower()
    for sentence in sentences:
        if lower_mention in sentence.lower():
            return sentence[:400]
    idx = fallback_text.lower().find(lower_mention)
    if idx != -1:
        start = max(0, idx - 60)
        end = min(len(fallback_text), idx + len(mention) + 120)
        return fallback_text[start:end].strip()
    return sentences[0][:400] if sentences else fallback_text[:300]


class HybridSkillExtractor:
    """Combines NER entity confidence, taxonomy normalization, and semantic embedding/reranking."""

    def __init__(
        self,
        *,
        ner_extractor: NERExtractor | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        reranker: Reranker | None = None,
        taxonomy: SkillTaxonomy | None = None,
        semantic_threshold: float = 0.58,
    ) -> None:
        self._ner_extractor = ner_extractor
        self._embedding_provider = embedding_provider
        self._reranker = reranker
        self._taxonomy = taxonomy or SkillTaxonomy()
        self._semantic_threshold = semantic_threshold
        self._taxonomy_vectors: dict[str, list[float]] | None = None

    def _get_taxonomy_vectors(self) -> dict[str, list[float]]:
        if self._taxonomy_vectors is not None:
            return self._taxonomy_vectors
        if self._embedding_provider is None:
            return {}
        entries = self._taxonomy.all_entries()
        texts = [
            f"{e.canonical_name} ({e.category.value}): {e.description}. Aliases: {', '.join(e.aliases)}"
            for e in entries
        ]
        try:
            vectors = self._embedding_provider.embed_texts(texts)
        except Exception as exc:
            logger.warning("skill_taxonomy_embedding_skipped", error=str(exc))
            return {}
        self._taxonomy_vectors = {
            entry.slug: vec for entry, vec in zip(entries, vectors, strict=False)
        }
        return self._taxonomy_vectors

    async def extract_skills(
        self,
        text: str,
        *,
        sentences: list[str] | None = None,
        entities: list[RecognizedEntity] | None = None,
    ) -> list[ExtractedSkillCandidate]:
        if not text.strip():
            return []

        sentence_list = sentences or [ln.strip() for ln in text.splitlines() if ln.strip()]
        ner_entities = entities
        if ner_entities is None and self._ner_extractor is not None:
            try:
                ner_entities = self._ner_extractor.extract_entities(text)
            except Exception as exc:
                logger.warning("skill_ner_extraction_failed", error=str(exc))
                ner_entities = []
        ner_entities = ner_entities or []

        candidates_by_slug: dict[str, ExtractedSkillCandidate] = {}

        def _register(candidate: ExtractedSkillCandidate) -> None:
            existing = candidates_by_slug.get(candidate.slug)
            if existing is None or candidate.confidence_score > existing.confidence_score:
                candidates_by_slug[candidate.slug] = candidate

        # 1. NER-driven skill extraction + taxonomy synonym normalization
        for entity in ner_entities:
            if entity.label.lower() not in _SKILL_NER_LABELS:
                continue
            resolved = self._taxonomy.resolve(entity.text)
            evidence = _find_evidence_sentence(entity.text, sentence_list, text)
            if resolved is not None:
                confidence = round(min(0.99, 0.25 + 0.75 * entity.confidence), 4)
                _register(
                    ExtractedSkillCandidate(
                        raw_mention=entity.text,
                        slug=resolved.slug,
                        canonical_name=resolved.canonical_name,
                        category=resolved.category,
                        confidence_score=confidence,
                        proficiency_estimate=_estimate_proficiency(evidence),
                        extraction_source=f"ner:{entity.source_model}",
                        evidence_snippet=evidence,
                    )
                )
            elif entity.confidence >= 0.65 and len(entity.text) >= 2:
                slug = re.sub(r"[^a-z0-9]+", "-", entity.text.lower()).strip("-")
                if slug:
                    _register(
                        ExtractedSkillCandidate(
                            raw_mention=entity.text,
                            slug=slug,
                            canonical_name=entity.text,
                            category=_infer_category_from_label(entity.label),
                            confidence_score=round(entity.confidence, 4),
                            proficiency_estimate=_estimate_proficiency(evidence),
                            extraction_source=f"ner:{entity.source_model}",
                            evidence_snippet=evidence,
                        )
                    )

        # 2. Semantic sentence-level matching via embeddings (+ optional cross-encoder reranking)
        tax_vectors = self._get_taxonomy_vectors()
        if tax_vectors and self._embedding_provider is not None and sentence_list:
            try:
                sentence_vectors = self._embedding_provider.embed_texts(sentence_list)
            except Exception as exc:
                logger.warning("sentence_embedding_skipped", error=str(exc))
                sentence_vectors = []

            semantic_pairs: list[tuple[str, SkillTaxonomyEntry, float]] = []
            entries_by_slug = {e.slug: e for e in self._taxonomy.all_entries()}

            for sentence, sent_vec in zip(sentence_list, sentence_vectors, strict=False):
                for slug, tax_vec in tax_vectors.items():
                    sim = _cosine_similarity(sent_vec, tax_vec)
                    if sim >= self._semantic_threshold:
                        semantic_pairs.append((sentence, entries_by_slug[slug], sim))

            # Optional cross-encoder reranking for high-precision semantic verification
            rerank_scores: list[float] | None = None
            if semantic_pairs and self._reranker is not None:
                try:
                    pairs = [
                        (f"{entry.canonical_name}: {entry.description}", sent)
                        for sent, entry, _ in semantic_pairs
                    ]
                    rerank_scores = [_sigmoid(s) for s in self._reranker.score_pairs(pairs)]
                except Exception as exc:
                    logger.warning("cross_encoder_rerank_skipped", error=str(exc))

            for idx, (sentence, entry, sim) in enumerate(semantic_pairs):
                final_conf = sim
                source = f"semantic:{self._embedding_provider.model_name}"
                if rerank_scores is not None:
                    final_conf = 0.45 * sim + 0.55 * rerank_scores[idx]
                    source = f"semantic+rerank:{self._reranker.model_name}"  # type: ignore[union-attr]
                final_conf = round(min(0.99, max(0.0, final_conf)), 4)
                if final_conf < self._semantic_threshold:
                    continue
                _register(
                    ExtractedSkillCandidate(
                        raw_mention=entry.canonical_name,
                        slug=entry.slug,
                        canonical_name=entry.canonical_name,
                        category=entry.category,
                        confidence_score=final_conf,
                        proficiency_estimate=_estimate_proficiency(sentence),
                        extraction_source=source,
                        evidence_snippet=sentence[:400],
                    )
                )

        # 3. Context-verified taxonomy alias fallback for mentions missed by NER/embeddings
        lower_text = text.lower()
        for entry in self._taxonomy.all_entries():
            if entry.slug in candidates_by_slug:
                continue
            for alias in entry.aliases:
                pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])", re.IGNORECASE)
                match = pattern.search(lower_text)
                if match:
                    matched_raw = text[match.start() : match.end()]
                    evidence = _find_evidence_sentence(matched_raw, sentence_list, text)
                    # Contextual boost when surrounded by skill/engineering prose
                    base_conf = 0.72 if len(alias) > 2 else 0.62
                    if _SENIOR_CONTEXT_RE.search(evidence):
                        base_conf += 0.1
                    _register(
                        ExtractedSkillCandidate(
                            raw_mention=matched_raw,
                            slug=entry.slug,
                            canonical_name=entry.canonical_name,
                            category=entry.category,
                            confidence_score=round(min(0.95, base_conf), 4),
                            proficiency_estimate=_estimate_proficiency(evidence),
                            extraction_source="taxonomy_context",
                            evidence_snippet=evidence,
                        )
                    )
                    break

        results = list(candidates_by_slug.values())
        results.sort(key=lambda item: (-item.confidence_score, item.canonical_name))
        return results


def _infer_category_from_label(label: str) -> SkillCategory:
    low = label.lower()
    if "language" in low:
        return SkillCategory.PROGRAMMING_LANGUAGE
    if "framework" in low:
        return SkillCategory.FRAMEWORK
    if "database" in low:
        return SkillCategory.DATABASE
    if "cloud" in low:
        return SkillCategory.CLOUD_AND_DEVOPS
    if "tool" in low:
        return SkillCategory.TOOL
    return SkillCategory.OTHER
