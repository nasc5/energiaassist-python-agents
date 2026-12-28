import pytest

from projects.energiaassist.app.confidence_calibration import (\n    confidence_calibration_report,\n)


def test_perfectly_calibrated_balanced_examples_have_zero_brier_and_ece():
    cases = [
        {"confidence": 0.5, "success": True},
        {"confidence": 0.5, "success": False},
    ]
    report = confidence_calibration_report(cases, n_bins=2)
    assert report["brier_score"] == pytest.approx(0.25)
    assert report["expected_calibration_error"] == pytest.approx(0.0)
    assert report["maximum_calibration_error"] == pytest.approx(0.0)


def test_overconfidence_is_detected():
    cases = [{"confidence": 0.9, "success": False}] * 8
    report = confidence_calibration_report(cases, n_bins=10)
    assert report["expected_calibration_error"] == pytest.approx(0.9)
    assert report["brier_score"] == pytest.approx(0.81)


def test_probability_one_is_included_in_last_bin():
    report = confidence_calibration_report(
        [{"confidence": 1.0, "success": True}], n_bins=5
    )
    assert report["bins"][-1]["count"] == 1


@pytest.mark.parametrize("cases", [
    [], [{"confidence": 1.2, "success": True}],
    [{"confidence": 0.5, "success": 1}],
])
def test_invalid_calibration_cases_are_rejected(cases):
    with pytest.raises((ValueError, TypeError)):
        confidence_calibration_report(cases)
