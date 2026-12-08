from backend.detectors.models.heuristic_detector import HeuristicDetector


def test_heuristic_detector_always_available():
    detector = HeuristicDetector()
    assert detector.is_available() is True


def test_heuristic_detector_predicts_probability_in_range(sample_image):
    detector = HeuristicDetector()
    pred = detector.predict(sample_image)
    assert 0.0 <= pred.ai_probability <= 1.0
    assert 0.0 <= pred.confidence <= 1.0
    assert pred.model_name == "heuristic-v1"
    assert len(pred.reasons) == 4
