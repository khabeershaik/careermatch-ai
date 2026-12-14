"""Unit tests for backend Python compatibility score calculation."""

from app.services.scoring_service import calculate_compatibility_score


def test_weighted_score_70_30():
    # Required: 2/4 = 50% -> 35; Preferred: 1/2 = 50% -> 15; Total = 50
    result = calculate_compatibility_score(
        required_matched=["Python", "FastAPI"],
        required_missing=["PostgreSQL", "Docker"],
        preferred_matched=["React"],
        preferred_missing=["Kubernetes"],
    )
    assert isinstance(result.score, int)
    assert result.score == 50
    assert result.label == "Estimated Resume–Job Compatibility"
    assert result.required_weight_applied == 70
    assert result.preferred_weight_applied == 30


def test_redistributes_weight_when_preferred_absent():
    # Only required skills exist -> weight becomes 100%
    # 3/4 = 75%
    result = calculate_compatibility_score(
        required_matched=["Python", "FastAPI", "SQL"],
        required_missing=["Docker"],
        preferred_matched=[],
        preferred_missing=[],
    )
    assert result.score == 75
    assert result.required_weight_applied == 100
    assert result.preferred_weight_applied == 0


def test_redistributes_weight_when_required_absent():
    # Only preferred skills exist -> weight becomes 100%
    # 1/2 = 50%
    result = calculate_compatibility_score(
        required_matched=[],
        required_missing=[],
        preferred_matched=["GraphQL"],
        preferred_missing=["Redis"],
    )
    assert result.score == 50
    assert result.required_weight_applied == 0
    assert result.preferred_weight_applied == 100


def test_empty_categories_safe():
    result = calculate_compatibility_score([], [], [], [])
    assert result.score == 0
    assert result.required_total_count == 0
    assert result.preferred_total_count == 0


def test_clamped_and_deduplicated():
    result = calculate_compatibility_score(
        required_matched=["Python", "python", "FastAPI"],
        required_missing=["Python"],  # overlap should be ignored in missing
        preferred_matched=["React"],
        preferred_missing=[],
    )
    assert 0 <= result.score <= 100
    assert result.score == 100
    assert result.required_matched_count == 2
    assert result.required_total_count == 2
