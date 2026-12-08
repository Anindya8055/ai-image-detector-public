"""Label-mapping regression tests.

Different detector models name their classes differently. A previous bug mapped the label
"hum" (used by Ateeqq/ai-vs-human-image-detector) to AI, because the hint "human" is not a
substring of "hum" and the fallback branch assumed an unknown top label meant AI. That
silently inverted the model's verdict, so these cases are locked in.
"""
import pytest

from backend.detectors.models.hf_detector import classify_label


@pytest.mark.parametrize(
    "label",
    ["ai", "AI", "artificial", "fake", "generated", "synthetic", "ai_generated", "deepfake"],
)
def test_ai_labels_map_to_ai(label: str) -> None:
    assert classify_label(label) == "ai"


@pytest.mark.parametrize(
    "label",
    ["hum", "human", "Human", "real", "REAL", "authentic", "photo", "not_ai"],
)
def test_human_labels_map_to_human(label: str) -> None:
    assert classify_label(label) == "human"


def test_unknown_label_is_not_guessed_as_ai() -> None:
    """An unrecognized label must return 'unknown' rather than defaulting to AI."""
    assert classify_label("label_0") == "unknown"
    assert classify_label("class_b") == "unknown"


def test_ai_substring_does_not_false_positive() -> None:
    """The bare substring 'ai' must not make unrelated words classify as AI."""
    assert classify_label("painting") != "ai"
