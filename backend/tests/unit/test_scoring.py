"""T044 [US3] Unit tests for the deterministic scoring function."""

from app.services.scoring import compute_score

KW = dict(
    keywords_wk=["alpha", "beta"],
    keywords_wd=["gamma", "delta"],
    keywords_c=["epsilon", "zeta"],
)


def test_perfect_match_scores_100():
    text = "alpha beta gamma delta epsilon zeta"
    r = compute_score(text, w1=1, w2=1, w3=1, **KW)
    assert r.score == 100.0
    assert r.wk == 100.0 and r.wd == 100.0 and r.c == 100.0


def test_no_match_baseline_zero():
    r = compute_score("nothing relevant here", w1=1, w2=1, w3=1, **KW)
    assert r.score == 0.0


def test_partial_and_weighted():
    # Only the Wk vector fully matches; equal weights => 100/3.
    r = compute_score("alpha beta", w1=1, w2=1, w3=1, **KW)
    assert round(r.score, 2) == round(100 / 3, 2)


def test_weights_change_result():
    text = "alpha beta"  # only Wk matches
    heavy_wk = compute_score(text, w1=10, w2=1, w3=1, **KW)
    light_wk = compute_score(text, w1=1, w2=10, w3=10, **KW)
    assert heavy_wk.score > light_wk.score


def test_reproducible():
    text = "alpha gamma"
    a = compute_score(text, w1=2, w2=3, w3=5, **KW)
    b = compute_score(text, w1=2, w2=3, w3=5, **KW)
    assert a == b


def test_stays_within_bounds():
    r = compute_score("alpha beta gamma delta epsilon zeta", w1=100, w2=100, w3=100, **KW)
    assert 0.0 <= r.score <= 100.0


def test_zero_weights_returns_zero():
    r = compute_score("alpha beta", w1=0, w2=0, w3=0, **KW)
    assert r.score == 0.0
