"""Deterministic, reproducible keyword-based relevancy scoring (constitution V).

Pure function — no LLM, no I/O. The same (text, config) always yields the same score.

    Relevancy = w1*Wk + w2*Wd + w3*C   (scaled to 0.0-100.0)

Each vector sub-score is the fraction of that vector's keywords present in the idea text,
times 100. Weights are normalized so the weighted sum stays within 0-100. If a vector has
no configured keywords, its sub-score is 0.0; an idea matching nothing scores 0.0 (baseline)
rather than erroring.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreResult:
    score: float
    wk: float
    wd: float
    c: float


def _vector_subscore(text_lower: str, keywords: list[str]) -> float:
    if not keywords:
        return 0.0
    matched = sum(1 for kw in keywords if kw.strip() and kw.strip().lower() in text_lower)
    return round(100.0 * matched / len(keywords), 4)


def compute_score(
    text: str,
    *,
    w1: float,
    w2: float,
    w3: float,
    keywords_wk: list[str],
    keywords_wd: list[str],
    keywords_c: list[str],
) -> ScoreResult:
    text_lower = (text or "").lower()
    wk = _vector_subscore(text_lower, keywords_wk)
    wd = _vector_subscore(text_lower, keywords_wd)
    c = _vector_subscore(text_lower, keywords_c)

    weight_total = w1 + w2 + w3
    if weight_total <= 0:
        return ScoreResult(score=0.0, wk=wk, wd=wd, c=c)

    # Normalize weights so a perfect match (all sub-scores == 100) yields exactly 100.
    n1, n2, n3 = w1 / weight_total, w2 / weight_total, w3 / weight_total
    score = round(n1 * wk + n2 * wd + n3 * c, 4)
    score = max(0.0, min(100.0, score))
    return ScoreResult(score=score, wk=wk, wd=wd, c=c)
