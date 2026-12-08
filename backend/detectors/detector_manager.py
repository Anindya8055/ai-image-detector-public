"""Registry that runs all applicable detectors and produces a confidence-weighted
combined verdict.

Extension point: to add a new detector, implement BaseDetector in
backend/detectors/models/, then add `(instance, base_weight)` to `_REGISTRY` below.
A detector only contributes to the final result when both `is_available()` and
`applies(image)` return True - `applies()` lets a detector opt out of images it isn't
relevant for (e.g. FaceConsistencyDetector opts out when no face is detected).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from backend.core.logging import get_logger
from backend.detectors.detector_base import BaseDetector, DetectorPrediction
from backend.detectors.models.face_consistency_detector import FaceConsistencyDetector
from backend.detectors.models.graphic_detector import GraphicDetector
from backend.detectors.models.heuristic_detector import HeuristicDetector
from backend.detectors.models.hf_detector import HFDetector
from backend.core.config import settings
from backend.services.image_type import analyze_image_type

logger = get_logger(__name__)

AI_THRESHOLD = 0.6
HUMAN_THRESHOLD = 0.4
LOW_CONFIDENCE_THRESHOLD = 0.45


@dataclass
class CombinedResult:
    ai_probability: float
    human_probability: float
    confidence: float
    verdict: str
    model_used: str
    explanation: list[str] = field(default_factory=list)


@dataclass
class _Contribution:
    detector: BaseDetector
    base_weight: float
    prediction: DetectorPrediction


class DetectorManager:
    def __init__(self) -> None:
        self.hf_primary = HFDetector(settings.HF_MODEL_NAME)
        self.hf_secondary = HFDetector(settings.HF_MODEL_NAME_SECONDARY)
        self.heuristic = HeuristicDetector()
        self.face = FaceConsistencyDetector()
        self.graphic = GraphicDetector()

        # (detector, base_weight). Base weights are re-normalized at combine time over
        # whichever detectors actually contribute for a given image, and further scaled
        # by each detector's own reported confidence (confidence-weighted voting).
        self._registry: list[tuple[BaseDetector, float]] = []

        # A locally fine-tuned checkpoint (trained on your own data, e.g. SwinV2 on OpenFake)
        # is trusted most when present - it is tuned for the exact distribution you care about.
        self.hf_custom: HFDetector | None = None
        if settings.HF_MODEL_NAME_CUSTOM.strip():
            custom_name = settings.HF_MODEL_NAME_CUSTOM.strip()
            # Allow a bare directory name under backend/weights/ as well as a full path/repo id.
            local_dir = settings.resolve(settings.MODEL_CACHE_DIR) / custom_name
            resolved = str(local_dir) if local_dir.is_dir() else custom_name
            self.hf_custom = HFDetector(resolved)
            self._registry.append((self.hf_custom, 0.45))

        # These weights were tuned on a TWO-SIDED benchmark (40 real professional portraits +
        # 35 in-distribution real photos + 45 AI images), optimizing to cut false positives on
        # real photos WITHOUT losing AI detection. Key findings from the per-detector breakdown:
        #   - hf_primary (Ateeqq) was confidently wrong on real portraits (34/40 false-AI), so
        #     its weight is cut 0.40 -> 0.15. It still catches AI well, so it is kept, not dropped.
        #   - hf_secondary (Organika) was NET-HARMFUL on every slice (dropping it improved real
        #     portraits 32% -> 45% AND AI recall 78% -> 82%), so it is removed from the ensemble.
        #   - heuristic is the only detector that reads camera-provenance correctly (0/40 false
        #     positives on real portraits), so its weight is raised 0.20 -> 0.60 to let physical
        #     evidence outweigh the confidently-wrong neural nets.
        # Net effect vs the old weights on the same set: real-portrait false-AI 45% -> 18%,
        # in-distribution photos still 69% correct / 3% false-AI, AI recall held at 82% (missed
        # 4% -> 2%). Organika is intentionally left out of the registry (see above).
        self._registry += [
            (self.hf_primary, 0.15),
            (self.heuristic, 0.60),
        ]
        if settings.FACE_CONSISTENCY_ENABLED:
            self._registry.append((self.face, 0.15))
        # Graphic forensics only *applies* to non-photographic images; high weight there
        # because it is the right tool for that job (the photo detectors are not).
        self._registry.append((self.graphic, 0.55))

        # Detectors that were built/trained for photographs. On non-photographic images
        # (logos/posters/graphics) their signals are unreliable, so we down-weight them and
        # let the graphic-forensics detector lead.
        self._photo_oriented = {self.hf_primary, self.hf_secondary, self.heuristic}
        if self.hf_custom is not None:
            self._photo_oriented.add(self.hf_custom)

    def hf_status(self) -> tuple[bool, str]:
        """Back-compat summary: True/name of the primary HF model."""
        available = self.hf_primary.is_available()
        return available, self.hf_primary.name

    def active_models(self) -> list[str]:
        """Names of all currently-available (loaded) detectors, for /health reporting."""
        return [d.name for d, _ in self._registry if d.is_available()]

    def run(
        self,
        image: Image.Image,
        ai_generator_signature: str | None = None,
        editing_software_signature: str | None = None,
    ) -> CombinedResult:
        contributions: list[_Contribution] = []

        # Classify the image once up front so we can route weighting correctly. Photo-oriented
        # detectors are unreliable on non-photographic images (logos, posters, flat graphics).
        try:
            type_info = analyze_image_type(image)
        except Exception as exc:  # noqa: BLE001
            logger.error("Image-type analysis failed: %s", exc)
            type_info = None

        # Down-weight photo-trained detectors on non-photographic images. The penalty scales
        # with how clearly non-photographic the image is: a 250-colour vector logo is a case
        # where those models are near-useless (they are confidently wrong), whereas a complex
        # illustration is closer to their training distribution and still worth hearing.
        photo_penalty = 1.0
        if type_info is not None and not type_info.is_photographic:
            photo_penalty = 0.10 if type_info.kind == "graphic" else 0.35

        for detector, base_weight in self._registry:
            try:
                if not detector.is_available():
                    continue
                if not detector.applies(image):
                    continue
                prediction = detector.predict(image)
            except Exception as exc:  # noqa: BLE001 - one detector failing must not sink the request
                logger.error("Detector '%s' failed at runtime: %s", getattr(detector, "name", detector), exc)
                continue
            # Defensive: a detector must never emit NaN/inf (e.g. corrcoef on a flat image).
            # Sanitize to a safe range so a single bad value can't poison the ensemble or
            # break persistence (SQLite rejects NaN on a NOT NULL column).
            if not np.isfinite(prediction.ai_probability) or not np.isfinite(prediction.confidence):
                logger.warning(
                    "Detector '%s' produced a non-finite value (ai=%s, conf=%s); sanitizing.",
                    detector.name, prediction.ai_probability, prediction.confidence,
                )
                prediction.ai_probability = float(np.nan_to_num(prediction.ai_probability, nan=0.5))
                prediction.confidence = float(np.nan_to_num(prediction.confidence, nan=0.3))
            prediction.ai_probability = float(np.clip(prediction.ai_probability, 0.0, 1.0))
            prediction.confidence = float(np.clip(prediction.confidence, 0.0, 1.0))

            weight = base_weight
            if detector in self._photo_oriented:
                weight *= photo_penalty
            contributions.append(_Contribution(detector=detector, base_weight=weight, prediction=prediction))

        explanation: list[str] = []
        if type_info is not None:
            if type_info.is_photographic:
                explanation.append(f"Image type: {type_info.kind}")
            elif type_info.kind == "graphic":
                explanation.append(f"Image type: {type_info.kind} (flat graphic - verdict withheld, see below)")
            else:
                explanation.append(
                    f"Image type: {type_info.kind} (photo-trained detectors down-weighted; "
                    "graphic-forensics detector leads)."
                )

        if not contributions:
            # Should be unreachable (heuristic always applies), but stay safe.
            explanation.append("No detectors were available; unable to produce a reliable result.")
            return CombinedResult(0.5, 0.5, 0.0, "Unknown", "none", explanation)

        if self.hf_primary not in [c.detector for c in contributions]:
            explanation.append(
                "Primary HuggingFace model unavailable (no internet or model not cached); "
                "combining remaining available detectors."
            )

        # Confidence-weighted voting: each detector's influence = its base_weight (importance
        # in the ensemble) x its own reported confidence (how sure *it* is), then normalized.
        effective_weights = [c.base_weight * max(c.prediction.confidence, 0.05) for c in contributions]
        total_weight = sum(effective_weights)

        ai_probability = sum(
            w * c.prediction.ai_probability for w, c in zip(effective_weights, contributions)
        ) / total_weight

        # Overall confidence blends how strong each detector's own confidence was with how
        # much the detectors agree with each other (agreement across signals is itself a
        # confidence signal).
        mean_confidence = sum(c.prediction.confidence for c in contributions) / len(contributions)
        probs = [c.prediction.ai_probability for c in contributions]
        agreement = 1.0 - float(np.std(probs)) if len(probs) > 1 else 1.0
        confidence = float(np.clip(0.5 * mean_confidence + 0.5 * agreement, 0.0, 1.0))

        model_used = "+".join(c.detector.name for c in contributions)
        for c in contributions:
            explanation.extend(c.prediction.reasons)

        human_probability = 1.0 - ai_probability

        # Explicit AI-generator metadata (Stable Diffusion params, Midjourney/DALL-E tags, ...)
        # is a near-certain signal - it overrides the ensemble's statistical guess rather than
        # just nudging it, since this is direct evidence rather than an inference.
        if ai_generator_signature:
            ai_probability = max(ai_probability, 0.97)
            confidence = max(confidence, 0.95)
            human_probability = 1.0 - ai_probability
            explanation.insert(
                0,
                f"Metadata contains an explicit AI-generation signature: '{ai_generator_signature}'. "
                "This is direct evidence, not a statistical inference, and dominates the verdict.",
            )

        is_flat_graphic = type_info is not None and type_info.kind == "graphic"

        if ai_generator_signature:
            # Direct metadata evidence outranks everything, including the graphic override below.
            verdict = "AI Generated"
        elif is_flat_graphic:
            # AI-generated and human-designed flat graphics (logos/icons/posters) are
            # statistically near-identical: the physical cues that separate real photos from
            # generations - sensor noise, JPEG history, optical artifacts - simply do not exist
            # in vector-style art. Measured on 108 human logos vs sample AI logos, no feature
            # cleanly separates them. So we withhold a verdict rather than guess, and neutralize
            # the probability split so the UI does not imply a lean we cannot support.
            verdict = "Unknown"
            ai_probability = 0.5
            human_probability = 0.5
            explanation.append(
                "Flat graphic detected (logo / icon / poster). AI-generated and human-made "
                "graphics share the same statistical fingerprint, so no reliable AI-vs-human "
                "verdict can be given - marked Unknown rather than guessed."
            )
        elif confidence < LOW_CONFIDENCE_THRESHOLD:
            verdict = "Unknown"
            explanation.append("Overall detector confidence is low; verdict marked as Unknown.")
        elif editing_software_signature and HUMAN_THRESHOLD <= ai_probability <= AI_THRESHOLD:
            verdict = "AI Edited"
            explanation.append(
                f"Editing software detected in metadata ('{editing_software_signature}') combined with "
                "ambiguous AI-probability suggests the image was edited/enhanced rather than fully generated."
            )
        elif ai_probability >= AI_THRESHOLD:
            verdict = "AI Generated"
        elif ai_probability <= HUMAN_THRESHOLD:
            verdict = "Human"
        else:
            verdict = "Unknown"
            explanation.append("AI probability falls in an ambiguous range; verdict marked as Unknown.")

        return CombinedResult(
            ai_probability=round(float(ai_probability), 4),
            human_probability=round(float(human_probability), 4),
            confidence=round(float(confidence), 4),
            verdict=verdict,
            model_used=model_used,
            explanation=explanation,
        )


# Module-level singleton so the (potentially slow-loading) HF pipelines are cached across requests.
detector_manager = DetectorManager()
