"""T064 Performance smoke checks: combined-filter query < 1s on 500+ ideas; recompute < 2s."""

import time

from app.db import SessionLocal
from app.models.idea import Idea
from app.services.search import index_idea, search_ideas
from app.services.scoring_config import get_active_config, recompute_all


def _seed_many(n: int) -> None:
    with SessionLocal() as s:
        for i in range(n):
            idea = Idea(title=f"Idea {i} market", problem_statement="engagement model data")
            s.add(idea)
            s.flush()
            index_idea(s, idea, [])
        s.commit()


def test_combined_filter_query_under_1s():
    _seed_many(550)
    with SessionLocal() as s:
        start = time.perf_counter()
        results = search_ideas(s, q="market", min_score=0)
        elapsed = time.perf_counter() - start
    assert len(results) >= 500
    assert elapsed < 1.0, f"search took {elapsed:.3f}s"


def test_recompute_all_under_2s():
    _seed_many(550)
    with SessionLocal() as s:
        config = get_active_config(s)
        start = time.perf_counter()
        count = recompute_all(s, config)
        elapsed = time.perf_counter() - start
    assert count >= 500
    assert elapsed < 2.0, f"recompute took {elapsed:.3f}s"
