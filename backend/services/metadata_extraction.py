"""EXIF/camera/software/compression/entropy metadata extraction. Runs BEFORE any EXIF stripping.

Also scans EXIF fields and PNG text chunks (image.info) for known AI-generator and
editing-software signatures - many generators (Stable Diffusion WebUI/ComfyUI, Midjourney,
DALL-E, Adobe Firefly, ...) leave an identifiable trace either in the EXIF Software tag or
in PNG metadata chunks (e.g. Automatic1111's "parameters" text chunk with prompt/steps/sampler).
"""
from __future__ import annotations

import io
import math
import re

import numpy as np
from PIL import Image
from PIL.ExifTags import TAGS

from backend.schemas.detection import ImageMetadata

# (signature label, list of case-insensitive substrings that indicate it)
_AI_GENERATOR_SIGNATURES: list[tuple[str, list[str]]] = [
    ("Midjourney", ["midjourney"]),
    ("DALL-E / OpenAI", ["dall-e", "dall·e", "dalle", "openai"]),
    ("Adobe Firefly", ["firefly"]),
    ("Stable Diffusion (WebUI)", ["automatic1111", "stable-diffusion-webui"]),
    ("ComfyUI (Stable Diffusion)", ["comfyui"]),
    ("Stable Diffusion", ["stable diffusion", "stability ai", "dreamstudio", "invokeai"]),
    ("NightCafe", ["nightcafe"]),
    ("Leonardo.Ai", ["leonardo.ai", "leonardo ai"]),
    ("NovelAI", ["novelai"]),
    ("Playground AI", ["playground.ai", "playground ai"]),
    ("Bing Image Creator / Designer", ["bing image creator", "designer.microsoft"]),
    ("RunwayML", ["runwayml", "runway ml"]),
    ("Ideogram", ["ideogram"]),
    ("Flux", ["black-forest-labs", "flux.1", "flux-dev", "flux-schnell"]),
    ("Craiyon", ["craiyon"]),
    ("Canva Magic Media", ["magic media"]),
    ("Google ImageFX / Imagen", ["imagefx", "imagen"]),
]

_EDITING_SOFTWARE_SIGNATURES: list[tuple[str, list[str]]] = [
    ("Adobe Photoshop", ["photoshop"]),
    ("Adobe Lightroom", ["lightroom"]),
    ("GIMP", ["gimp"]),
    ("Affinity Photo", ["affinity"]),
    ("Snapseed", ["snapseed"]),
    ("VSCO", ["vsco"]),
    ("Canva", ["canva"]),
]

# Automatic1111-style PNG "parameters" chunk: "<prompt>\nNegative prompt: ...\nSteps: 20, Sampler: ..."
_SD_PARAMETERS_PATTERN = re.compile(r"steps:\s*\d+.*sampler:", re.IGNORECASE | re.DOTALL)


def _exif_dict(image: Image.Image) -> dict:
    raw: dict = {}
    try:
        exif = image.getexif()
        if not exif:
            return raw
        for tag_id, value in exif.items():
            tag = TAGS.get(tag_id, str(tag_id))
            if isinstance(value, bytes):
                try:
                    value = value.decode(errors="replace")
                except Exception:
                    value = str(value)
            raw[str(tag)] = value if isinstance(value, (str, int, float)) else str(value)
    except Exception:
        return {}
    return raw


def _png_text_chunks(image: Image.Image) -> dict[str, str]:
    """PNG tEXt/iTXt/zTXt chunks land in `image.info`. Many AI tools embed generation
    parameters or workflow JSON here (Automatic1111 "parameters", ComfyUI "workflow"/"prompt")."""
    chunks: dict[str, str] = {}
    for key, value in (image.info or {}).items():
        if isinstance(value, (str, bytes)):
            try:
                chunks[key] = value.decode(errors="replace") if isinstance(value, bytes) else value
            except Exception:
                continue
    return chunks


def _match_signature(text: str, signatures: list[tuple[str, list[str]]]) -> str | None:
    lowered = text.lower()
    for label, needles in signatures:
        if any(needle in lowered for needle in needles):
            return label
    return None


def _detect_ai_generator_signature(exif_raw: dict, png_chunks: dict[str, str]) -> str | None:
    combined = " ".join(str(v) for v in exif_raw.values()) + " " + " ".join(png_chunks.values())
    combined += " " + " ".join(png_chunks.keys())

    matched = _match_signature(combined, _AI_GENERATOR_SIGNATURES)
    if matched:
        return matched

    # ComfyUI embeds a full node-graph JSON under a "workflow" or "prompt" PNG chunk even
    # without the literal string "comfyui" appearing.
    if "workflow" in png_chunks or ("prompt" in png_chunks and png_chunks["prompt"].strip().startswith("{")):
        return "ComfyUI (Stable Diffusion)"

    # Automatic1111 WebUI's "parameters" chunk has a distinctive "Steps: N, Sampler: X" pattern.
    parameters = png_chunks.get("parameters", "")
    if parameters and _SD_PARAMETERS_PATTERN.search(parameters):
        return "Stable Diffusion (WebUI)"

    return None


def _detect_editing_software_signature(exif_raw: dict) -> str | None:
    software = str(exif_raw.get("Software", ""))
    return _match_signature(software, _EDITING_SOFTWARE_SIGNATURES)


def _shannon_entropy(image: Image.Image) -> float:
    gray = np.array(image.convert("L"))
    hist, _ = np.histogram(gray, bins=256, range=(0, 255))
    prob = hist / hist.sum()
    prob = prob[prob > 0]
    return float(-(prob * np.log2(prob)).sum())


def _estimate_jpeg_quality(content: bytes, fmt: str | None) -> float | None:
    """Rough JPEG quality estimate via re-encoding at various qualities and comparing size, only for JPEGs."""
    if not fmt or fmt.upper() not in ("JPEG", "JPG"):
        return None
    try:
        img = Image.open(io.BytesIO(content)).convert("RGB")
        original_size = len(content)
        best_q, best_diff = 75, float("inf")
        for q in (95, 85, 75, 65, 50, 35):
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=q)
            diff = abs(len(buf.getvalue()) - original_size)
            if diff < best_diff:
                best_diff, best_q = diff, q
        return float(best_q)
    except Exception:
        return None


def extract_metadata(image: Image.Image, content: bytes, file_size_bytes: int) -> ImageMetadata:
    exif_raw = _exif_dict(image)
    png_chunks = _png_text_chunks(image)
    make = exif_raw.get("Make")
    model = exif_raw.get("Model")
    software = exif_raw.get("Software")

    ai_generator_signature = _detect_ai_generator_signature(exif_raw, png_chunks)
    editing_software_signature = _detect_editing_software_signature(exif_raw)

    return ImageMetadata(
        width=image.width,
        height=image.height,
        format=image.format,
        file_size_bytes=file_size_bytes,
        camera_make=str(make).strip() if make else None,
        camera_model=str(model).strip() if model else None,
        software=str(software).strip() if software else None,
        has_exif=bool(exif_raw),
        compression_quality_estimate=_estimate_jpeg_quality(content, image.format),
        entropy=round(_shannon_entropy(image), 3),
        exif_raw=exif_raw,
        ai_generator_signature=ai_generator_signature,
        editing_software_signature=editing_software_signature,
    )
