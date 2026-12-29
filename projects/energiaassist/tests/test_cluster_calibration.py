import pytest

from projects.energiaassist.app.cluster_calibration import (
    cluster_bootstrap_calibration_report,
)


def _cases():
    return [
        {"document_id": "doc-a", "confidence": 0.9, "success": True},
        {"document_id": "doc-a", "confidence": 0.8, "success": False},
        {"document_id": "doc-b", "confidence": 0.2, "success": False},
        {"document_id": "doc-b", "confidence": 0.3, "success": False},
        {"document_id": "doc-c", "confidence": 0.7, "success": True},
        {"document_id": "doc-c", "confidence": 0.6, "success": True},
    ]


def test_cluster_calibration_bootstrap_is_reproducible():
    first = cluster_bootstrap_calibration_report(
        _cases(), n_resamples=500, seed=23
    )
    second = cluster_bootstrap_calibration_report(
        _cases(), n_resamples=500, seed=23
    )
    assert first == second
    assert first["document_count"] == 3
    assert first["case_count"] == 6
    assert first["percentile_intervals"]["brier_score"]["valid_resamples"] == 500
    interval = first["percentile_intervals"]["expected_calibration_error"]
    assert interval["lower"] <= first["point_estimates"]["expected_calibration_error"]
    assert interval["upper"] >= interval["lower"]


def test_cluster_bootstrap_preserves_document_case_counts():
    result = cluster_bootstrap_calibration_report(
        _cases(), n_resamples=500
    )
    assert result["cases_per_document"] == {
        "doc-a": 2, "doc-b": 2, "doc-c": 2
    }


def test_cluster_calibration_rejects_single_document_and_invalid_settings():
    with pytest.raises(ValueError, match="two independent documents"):
        cluster_bootstrap_calibration_report(
            [{"document_id": "only", "confidence": 0.5, "success": True}] * 2,
            n_resamples=500,
        )
    with pytest.raises(ValueError, match="at least 500"):
        cluster_bootstrap_calibration_report(_cases(), n_resamples=100)
    with pytest.raises(ValueError):
        cluster_bootstrap_calibration_report(
            _cases(), n_resamples=500, confidence_level=1.0
        )


def test_cluster_calibration_validates_case_types():
    with pytest.raises(TypeError):
        cluster_bootstrap_calibration_report(
            [{"document_id": "a", "confidence": 0.5, "success": True},
             {"document_id": "b", "confidence": "high", "success": True}],
            n_resamples=500,
        )
