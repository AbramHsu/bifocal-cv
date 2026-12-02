from app.services.scoring import *

ALL_100 = [{"id": k, "score": 100} for k in SCREENING_WEIGHTS]


def test_weights_sum_to_100():
    assert sum(SCREENING_WEIGHTS.values()) == 100
    assert sum(COMPETITIVENESS_WEIGHTS.values()) == 100


def test_weighted_score_all_100():
    assert weighted_score(ALL_100, SCREENING_WEIGHTS) == 100


def test_blocker_caps_at_40():
    assert compute_screening(ALL_100, [{"requirement_id": "h1"}]) == 40


def test_missing_subscore_counts_as_zero():
    assert weighted_score([{"id": "hard_constraints", "score": 100}], SCREENING_WEIGHTS) == 30
