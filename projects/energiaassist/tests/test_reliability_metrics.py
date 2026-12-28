import pytest

from projects.energiaassist.app.reliability_metrics import reliability_report


def test_wilson_intervals_are_bounded_and_category_specific():
    rows = [
        {"category": "retrieval", "success": True},
        {"category": "retrieval", "success": True},
        {"category": "retrieval", "success": False},
        {"category": "safety", "success": True},
    ]
    result = reliability_report(rows, minimum_cases=3)
    retrieval = result["by_category"]["retrieval"]
    assert retrieval["success_rate"] == pytest.approx(2 / 3)
    assert 0 <= retrieval["wilson_interval"]["lower"] <= retrieval["success_rate"]
    assert retrieval["success_rate"] <= retrieval["wilson_interval"]["upper"] <= 1
    assert result["by_category"]["safety"]["sample_status"] == "insufficient_sample"


def test_perfect_small_sample_is_not_mislabeled_sufficient():
    result = reliability_report(
        [{"category": "agent", "success": True}] * 5, minimum_cases=30
    )
    assert result["by_category"]["agent"]["success_rate"] == 1.0
    assert result["by_category"]["agent"]["wilson_interval"]["lower"] < 1.0
    assert result["by_category"]["agent"]["sample_status"] == "insufficient_sample"


@pytest.mark.parametrize("rows", [[], [{"category": "x", "success": 1}], [{"category": "", "success": True}]])
def test_invalid_reliability_cases_fail_closed(rows):
    with pytest.raises((ValueError, TypeError)):
        reliability_report(rows)
