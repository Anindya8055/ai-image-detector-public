"""Classifies an image as photograph / graphic / illustration, so the detector pipeline
can route to the right discriminator.

Photo-oriented detectors (camera-noise / frequency heuristics, and HF models trained on
photos) are unreliable on logos, posters, and flat graphics. This module computes a few
cheap structural features that separate a camera photograph from a designed/rendered image:

  - unique exact-color count (photos have tens of thousands; logos have a handful)
  - top-color coverage (what fraction of the image the few most common exact colors cover)
  - flat-region fraction (proportion of near-zero-gradient pixels)
  - edge crispness (share of edges that are hard vector-like steps vs soft transitions)
  - Shannon entropy

These same features also help the graphic detector decide human-designed vs AI-generated,
because AI generators rarely produce the bit-exact flat fills and razor edges of vector design.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image


@dataclass
class ImageTypeInfo:
    kind: str  # "photograph" | "illustration" | "graphic"
    is_photographic: bool
    unique_colors: int
    top_color_coverage: float  # 0..1, fraction covered by the 8 most common exact colors
    flat_fraction: float  # 0..1, fraction of near-zero-gradient pixels
    edge_crispness: float  # 0..1, share of edges that are hard vector-like steps
    entropy: float
    # Mean residual after blurring, measured only AWAY from edges. A vector gradient is
    # mathematical interpolation, so it is essentially noiseless (~0); generative output
    # carries micro-texture even where it looks smooth. Lower = smoother/more synthetic-clean.
    smoothness_residual: float = 0.0


def analyze_image_type(image: Image.Image, sample_dim: int = 384) -> ImageTypeInfo:
    rgb = image.convert("RGB")
    # Downscale (in place, aspect-preserving) so the color/gradient stats are cheap.
    rgb.thumbnail((sample_dim, sample_dim))
    arr = np.asarray(rgb)
    if arr.ndim != 3 or arr.shape[0] < 4 or arr.shape[1] < 4:
        # Degenerate/tiny image: treat as photograph so the normal pipeline handles it.
        return ImageTypeInfo("photograph", True, 0, 0.0, 0.0, 0.0, 0.0, 0.0)

    total = arr.shape[0] * arr.shape[1]
    pixels = arr.reshape(-1, 3)

    colors, counts = np.unique(pixels, axis=0, return_counts=True)
    unique_colors = int(len(colors))
    top_sorted = np.sort(counts)[::-1]
    top_color_coverage = float(top_sorted[:8].sum()) / total

    gray = np.asarray(rgb.convert("L")).astype(np.int16)
    hist, _ = np.histogram(gray, bins=256, range=(0, 255))
    prob = hist / hist.sum()
    prob = prob[prob > 0]
    entropy = float(-(prob * np.log2(prob)).sum())

    gx = np.abs(np.diff(gray, axis=1))
    gy = np.abs(np.diff(gray, axis=0))
    grad_count = gx.size + gy.size
    flat_fraction = float(((gx < 4).sum() + (gy < 4).sum()) / grad_count)

    strong_edges = int((gx > 10).sum())
    hard_edges = int((gx > 60).sum())
    edge_crispness = float(hard_edges / strong_edges) if strong_edges > 0 else 0.0

    # Off-edge residual: blur the image and measure what is left over, ignoring edge pixels
    # (where a residual is expected). Vector gradients leave ~0; generative texture does not.
    gray_f = gray.astype(np.float32)
    blurred = cv2.GaussianBlur(gray_f, (5, 5), 0)
    residual = np.abs(gray_f - blurred)
    edge_mask = cv2.dilate(
        (np.abs(cv2.Laplacian(gray_f, cv2.CV_32F)) > 18).astype(np.uint8),
        np.ones((5, 5), np.uint8),
    )
    off_edge = residual[edge_mask == 0]
    smoothness_residual = float(off_edge.mean()) if off_edge.size else 0.0

    # A camera photograph: huge color diversity, no single color dominating, rich entropy,
    # and relatively few perfectly-flat regions.
    rich_detail = unique_colors > 20000 and top_color_coverage < 0.25 and entropy > 4.5

    # Second route in, for photographs of intrinsically SMOOTH subjects - sky, clouds, fog,
    # bokeh backgrounds. Those have too few colours to pass `rich_detail`, so a photo of
    # clouds was being classified as an illustration and handed to the graphic detector.
    # Sensor noise is the distinguishing evidence: a camera always leaves some off-edge
    # residual, while vector/graphic art is mathematically clean (measured: logos 0.00-0.07,
    # photographs 0.20-1.63).
    smooth_subject_photo = (
        smoothness_residual > 0.25 and unique_colors > 8000 and top_color_coverage < 0.35
    )

    # Third route in, for photographs with a large PLAIN background (studio portraits on
    # white/grey backdrops are the classic case). A plain backdrop can push top_color_coverage
    # above the rich_detail cutoff (0.25) even though the subject itself has huge color
    # diversity, which was misclassifying studio portraits as "graphic" - firing the
    # graphic-forensics detector on a real photo and down-weighting the photo detectors.
    # Real logos/graphics never reach this much color diversity: measured across 108 real
    # logos, the max was 18,370 unique colors (one outlier gradient logo); 30,000 is a safe
    # margin above that, so this cannot re-open the logo-misclassification problem.
    plain_background_photo = unique_colors > 30000 and entropy > 4.5

    is_photographic = rich_detail or smooth_subject_photo or plain_background_photo

    if is_photographic:
        kind = "photograph"
    elif unique_colors < 4000 or top_color_coverage > 0.4:
        kind = "graphic"  # logo, icon, flat poster, screenshot, diagram
    else:
        kind = "illustration"  # digital painting / rendered art / complex poster

    return ImageTypeInfo(
        kind=kind,
        is_photographic=is_photographic,
        unique_colors=unique_colors,
        top_color_coverage=round(top_color_coverage, 4),
        flat_fraction=round(flat_fraction, 4),
        edge_crispness=round(edge_crispness, 4),
        entropy=round(entropy, 3),
        smoothness_residual=round(smoothness_residual, 4),
    )
