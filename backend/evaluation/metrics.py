"""Standard IR, NLP, and latency evaluation metrics (no fabricated values)."""

from __future__ import annotations

import math
from typing import Iterable


def precision_recall_f1(predicted: Iterable[str], gold: Iterable[str]) -> dict[str, float]:
    pred_set = {p.strip().lower() for p in predicted if p.strip()}
    gold_set = {g.strip().lower() for g in gold if g.strip()}
    if not pred_set and not gold_set:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    if not pred_set or not gold_set:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    tp = len(pred_set & gold_set)
    precision = tp / len(pred_set)
    recall = tp / len(gold_set)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def precision_at_k(ranked_ids: list[str], relevant_ids: set[str], k: int) -> float:
    if k <= 0:
        return 0.0
    top_k = ranked_ids[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for item in top_k if item in relevant_ids)
    return round(hits / k, 4)


def recall_at_k(ranked_ids: list[str], relevant_ids: set[str], k: int) -> float:
    if not relevant_ids or k <= 0:
        return 0.0
    top_k = ranked_ids[:k]
    hits = sum(1 for item in top_k if item in relevant_ids)
    return round(hits / len(relevant_ids), 4)


def ndcg_at_k(ranked_ids: list[str], relevance_grades: dict[str, float], k: int) -> float:
    if k <= 0 or not relevance_grades:
        return 0.0
    dcg = 0.0
    for idx, item in enumerate(ranked_ids[:k], start=1):
        rel = relevance_grades.get(item, 0.0)
        if rel > 0:
            dcg += (2**rel - 1.0) / math.log2(idx + 1)

    ideal_rels = sorted(relevance_grades.values(), reverse=True)[:k]
    idcg = sum((2**rel - 1.0) / math.log2(idx + 1) for idx, rel in enumerate(ideal_rels, start=1) if rel > 0)
    if idcg == 0.0:
        return 0.0
    return round(dcg / idcg, 4)


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    idx = (len(sorted_vals) - 1) * (p / 100.0)
    low = int(math.floor(idx))
    high = int(math.ceil(idx))
    if low == high:
        return round(sorted_vals[low], 3)
    frac = idx - low
    return round(sorted_vals[low] * (1.0 - frac) + sorted_vals[high] * frac, 3)
